# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Developer-only R2 publishing. Credentials never enter the editor or manifest."""
import base64
import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path
from urllib.parse import unquote, urlsplit

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from update_core import FEED, PUBLIC_KEY, MAX_FEED, MAX_PACKAGE, canonical, verify_manifest, version_tuple, open_url

BUCKET = 'scarless-updates'
HISTORY = Path.home() / 'ScarlessSigning' / 'release-history'
FEED_KEY = 'manifest.json'
HOST = urlsplit(FEED).hostname


def make_client(account, access, secret):
    import boto3
    from botocore.config import Config
    account = account.strip()
    if not re.fullmatch(r'[0-9a-fA-F]{32}', account):
        raise ValueError('Enter the 32-character Cloudflare Account ID, not an API URL.')
    if not access.strip() or not secret.strip():
        raise ValueError('Both R2 S3 credentials are required.')
    return boto3.client('s3', endpoint_url=f'https://{account.lower()}.r2.cloudflarestorage.com',
                        region_name='auto', aws_access_key_id=access.strip(), aws_secret_access_key=secret.strip(),
                        config=Config(signature_version='s3v4', s3={'addressing_style':'path'},
                                      connect_timeout=15, read_timeout=120,
                                      retries={'mode':'standard','max_attempts':3},
                                      request_checksum_calculation='when_required', response_checksum_validation='when_required'))


def is_missing(exc):
    return getattr(exc, 'response', {}).get('Error', {}).get('Code') in ('NoSuchKey','NotFound','404')


def read_signed(raw, public_key=PUBLIC_KEY):
    """Verify an archived/expired feed without accepting it as a live update."""
    if len(raw)>MAX_FEED:
        raise ValueError('Manifest too large')
    issued=json.loads(raw)['payload']['issued']
    if type(issued) is not int or issued>time.time()+300:
        raise ValueError('Invalid manifest issue time')
    return verify_manifest(raw, public_key, now=issued)


def sign_feed(key_path, password, releases, enabled, public_key=PUBLIC_KEY, days=30):
    if not 1 <= days <= 30:
        raise ValueError('Validity must be 1-30 days')
    if enabled and not releases:
        raise ValueError('No packages available to enable')
    key=serialization.load_pem_private_key(Path(key_path).read_bytes(), password=password)
    if not isinstance(key, Ed25519PrivateKey) or key.public_key().public_bytes_raw().hex()!=public_key:
        raise ValueError('Private key does not match the embedded public key')
    now=int(time.time())
    payload=dict(schema=1,enabled=bool(enabled),issued=now,expires=now+days*86400,releases=releases)
    raw=json.dumps(dict(payload=payload,signature=base64.b64encode(key.sign(canonical(payload))).decode('ascii')),indent=2).encode('utf-8')
    verify_manifest(raw,public_key)
    return raw


def object_key(release):
    url=urlsplit(release['url']); name=unquote(url.path.lstrip('/'))
    if url.scheme!='https' or url.netloc!=HOST or url.query or url.fragment or not re.fullmatch(r'[A-Za-z0-9_.-]+',name) or name in ('.','..',FEED_KEY):
        raise ValueError('Unexpected package URL: only root objects on the update domain are supported')
    version_tuple(release['version'])
    if type(release['size']) is not int or not 0<release['size']<=MAX_PACKAGE or not re.fullmatch(r'[a-f0-9]{64}',release['sha256']):
        raise ValueError('Invalid package metadata')
    return name


def check_stream(stream, release):
    digest=hashlib.sha256(); size=0
    while True:
        data=stream.read(1024*1024)
        if not data: break
        size+=len(data)
        if size>release['size']: raise ValueError('Remote package exceeds expected size')
        digest.update(data)
    if size!=release['size'] or digest.hexdigest()!=release['sha256']:
        raise ValueError('Remote package does not match signed SHA-256/size')


class Publisher:
    def __init__(self, client, public_key=PUBLIC_KEY, history=HISTORY, opener=open_url, progress=print):
        self.client=client; self.public_key=public_key; self.history=Path(history); self.opener=opener; self.progress=progress

    def current(self):
        try: response=self.client.get_object(Bucket=BUCKET,Key=FEED_KEY)
        except Exception as exc:
            if is_missing(exc): return None,None,None
            raise
        with response['Body'] as body: raw=body.read(MAX_FEED+1)
        payload=read_signed(raw,self.public_key)
        return raw,response['ETag'],payload

    def archive(self, raw):
        if raw is None: return
        read_signed(raw,self.public_key)
        self.history.mkdir(parents=True,exist_ok=True)
        digest=hashlib.sha256(raw).hexdigest()[:16]
        name=self.history/(str(json.loads(raw)['payload']['issued'])+'-'+digest+'.json')
        if not name.exists():
            temp=self.history/(uuid.uuid4().hex+'.tmp')
            temp.write_bytes(raw); os.replace(temp,name)

    def ensure_package(self, path, release):
        name=object_key(release); path=Path(path)
        if path.name!=name: raise ValueError('Package name mismatch')
        self.progress('Checking '+name)
        # A versioned object is immutable. Never replace a different package of the same name.
        try: response=self.client.get_object(Bucket=BUCKET,Key=name)
        except Exception as exc:
            if not is_missing(exc): raise
            self.progress('Uploading '+name)
            with path.open('rb') as f:
                check_stream(f,release); f.seek(0)
                self.client.put_object(Bucket=BUCKET,Key=name,Body=f,ContentLength=release['size'],
                                       ContentType='application/zip' if name.endswith('.zip') else 'application/octet-stream',
                                       CacheControl='public, max-age=86400',IfNoneMatch='*')
            response=self.client.get_object(Bucket=BUCKET,Key=name)
        with response['Body'] as body: check_stream(body,release)
        self.verify_public(release)

    def verify_public(self, release):
        self.progress('Verifying public download: '+object_key(release))
        with self.opener(release['url']) as response: check_stream(response,release)

    def commit(self, raw, before, etag):
        # Save history before the conditional write, including externally published feeds.
        self.archive(before)
        self.progress('Publishing manifest.json (last step)')
        cond={'IfMatch':etag} if etag is not None else {'IfNoneMatch':'*'}
        self.client.put_object(Bucket=BUCKET,Key=FEED_KEY,Body=raw,ContentType='application/json',CacheControl='no-store, max-age=0',**cond)
        # The write may already have committed if subsequent checks fail. Do not auto-rollback.
        try:
            self.archive(raw)
            with self.opener(FEED) as response: live=response.read(MAX_FEED+1)
            verify_manifest(live,self.public_key)
            if live!=raw: raise ValueError('Public feed differs from the uploaded manifest')
        except Exception as exc:
            raise RuntimeError('Manifest write succeeded, but follow-up verification/history failed. Check live feed before retrying: '+str(exc)) from exc
        return verify_manifest(raw,self.public_key)

    def publish(self, key_path, password, version, packages, notes, days=30):
        from release_manager import create_manifest
        new=read_signed(create_manifest(key_path,password,version,packages,notes,True,days,self.public_key),self.public_key)['releases']
        before,etag,old=self.current(); merged=dict(old.get('releases',{}) if old else {})
        for target,release in new.items():
            prior=merged.get(target)
            if prior and (version_tuple(release['version'])<version_tuple(prior['version']) or
                          (release['version']==prior['version'] and release['sha256']!=prior['sha256'])):
                raise ValueError('Use a new, higher version for '+target+' (same-version binaries cannot be replaced).')
            merged[target]=release
        raw=sign_feed(key_path,password,merged,True,self.public_key,days)
        for target,release in new.items(): self.ensure_package(packages[target],release)
        for target,release in merged.items():
            if target not in new: self.verify_public(release)
        return self.commit(raw,before,etag)

    def toggle(self, key_path, password, enabled, days=30):
        before,etag,old=self.current(); releases=dict(old.get('releases',{}) if old else {})
        raw=sign_feed(key_path,password,releases,enabled,self.public_key,days)
        if enabled:
            for release in releases.values(): self.verify_public(release)
        return self.commit(raw,before,etag)

    def restore(self, key_path, password, historical, days=30):
        old=read_signed(Path(historical).read_bytes(),self.public_key)
        if not old['enabled'] or not old.get('releases'): raise ValueError('Choose a historical enabled feed with packages')
        before,etag,_=self.current()
        raw=sign_feed(key_path,password,old['releases'],True,self.public_key,days)
        for release in old['releases'].values(): self.verify_public(release)
        return self.commit(raw,before,etag)


def status_text(payload):
    expires=time.strftime('%Y-%m-%d %H:%M UTC',time.gmtime(payload['expires']))
    remaining=(payload['expires']-time.time())/86400
    versions=', '.join(t+': '+r['version'] for t,r in payload.get('releases',{}).items()) or 'no packages'
    return ('ENABLED' if payload['enabled'] else 'DISABLED')+' | '+versions+' | expires '+expires+(' (renew soon)' if remaining<7 else '')
