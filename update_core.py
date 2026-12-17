# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Signed update feed. No document data, identifiers or credentials are sent."""
import base64, ctypes, hashlib, json, os, platform, re, sys, time, urllib.request
from pathlib import Path
from urllib.parse import urlsplit
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from release_info import APP, VERSION

FEED = 'https://update.scarlessediting.com/manifest.json'
# Generated at build time from the developer's PUBLIC key only.
from update_public_key import PUBLIC_KEY
MAX_PACKAGE = 2 * 1024**3
MAX_FEED = 256 * 1024

def version_tuple(v):
    if not isinstance(v, str) or not re.fullmatch(r'\d{1,6}\.\d{1,6}\.\d{1,6}',v):
        raise ValueError('Invalid version')
    return tuple(map(int,v.split('.')))

def store_managed():
    if sys.platform != 'win32': return False
    try:
        n=ctypes.c_uint32(0)
        rc=ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(n),None)
        return rc != 15700 # APPMODEL_ERROR_NO_PACKAGE; fail closed
    except Exception: return True

def channel():
    if not getattr(sys,'frozen',False): return 'source'
    if sys.platform=='win32':
        if store_managed(): return 'store'
        if (Path(sys.executable).parent/'portable.flag').is_file(): return 'windows-portable'
        if (Path(sys.executable).parent/'.bayspair-installed').is_file(): return 'windows-installer'
        return 'unsupported'
    if sys.platform=='darwin': return 'macos'
    return 'unsupported'

def architecture():
    a=platform.machine().lower()
    return {'amd64':'x64','x86_64':'x64','aarch64':'arm64','arm64':'arm64'}.get(a,a)

def canonical(obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')

def https_url(url):
    p=urlsplit(url)
    if p.scheme!='https' or not p.hostname or p.username or p.password or p.fragment: raise ValueError('HTTPS URL required')
    return url

class HTTPSOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        https_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def open_url(url):
    handlers=[HTTPSOnly()]
    if sys.platform=='darwin':
        import ssl,certifi
        handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where())))
    return urllib.request.build_opener(*handlers).open(urllib.request.Request(https_url(url),headers={'User-Agent':'ScarlessEditor-Updater/1','Accept-Encoding':'identity','Cache-Control':'no-cache'}),timeout=12)

def verify_manifest(raw, key=None, now=None):
    key=PUBLIC_KEY if key is None else key
    if not key: raise ValueError('Update signing key not configured')
    if len(raw)>MAX_FEED: raise ValueError('Feed too large')
    env=json.loads(raw)
    payload=env['payload']
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(base64.b64decode(env['signature'],validate=True),canonical(payload))
    now=time.time() if now is None else now
    if payload['schema']!=1 or type(payload['enabled']) is not bool: raise ValueError('Unknown feed schema')
    issued,expires=payload['issued'],payload['expires']
    if type(issued) is not int or type(expires) is not int or issued>now+300 or expires<=now or not 0<expires-issued<=31*86400: raise ValueError('Expired or invalid feed')
    return payload

def select_release(payload,kind,arch,current=VERSION):
    if not payload['enabled']: return None
    release=payload.get('releases',{}).get(kind+'-'+arch)
    if not release or version_tuple(release['version'])<=version_tuple(current): return None
    https_url(release['url'])
    if not re.fullmatch('[0-9a-f]{64}',release['sha256']): raise ValueError('Invalid SHA256')
    if type(release['size']) is not int or not 0<release['size']<=MAX_PACKAGE: raise ValueError('Invalid size')
    return release

def fetch(kind,arch):
    if not PUBLIC_KEY: return None,None
    with open_url(FEED) as response: raw=response.read(MAX_FEED+1)
    payload=verify_manifest(raw)
    return raw,select_release(payload,kind,arch)

def verify_package(path,release):
    if path.stat().st_size!=release['size']: raise ValueError('Update size mismatch')
    with path.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!=release['sha256']: raise ValueError('Update hash mismatch')

def download(path,release,progress=lambda n,t:None,cancel=lambda:False):
    total=0
    try:
        with open_url(release['url']) as src,path.open('xb') as dst:
            while True:
                if cancel(): raise InterruptedError('Download cancelled')
                block=src.read(256*1024)
                if not block: break
                total+=len(block)
                if total>release['size']: raise ValueError('Download exceeds declared size')
                dst.write(block);progress(total,release['size'])
        verify_package(path,release)
    except BaseException:
        path.unlink(missing_ok=True);raise
