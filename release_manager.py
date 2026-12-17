# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Developer-only signed manifest preparation and optional R2 publishing."""
import base64
import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import quote
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from release_info import VERSION, ROOT
from update_core import PUBLIC_KEY, FEED, MAX_PACKAGE, canonical, verify_manifest, version_tuple, open_url, MAX_FEED

TARGETS = ('windows-portable-x64', 'windows-installer-x64', 'windows-portable-arm64',
           'windows-installer-arm64', 'macos-arm64', 'macos-x64')
BASE = FEED.rsplit('/', 1)[0] + '/'
DEFAULT_KEY = Path.home() / 'ScarlessSigning' / 'update-private.pem'


# Match the native build filenames, not merely a ZIP/EXE extension.
def artifact_identity(path):
    match=re.fullmatch(r'(?:Bayspair|Scarless)_PDF_Editor_(\d+\.\d+\.\d+)-(win32|darwin)-(amd64|x86_64|x64|arm64|aarch64)_(Portable\.zip|Setup\.exe|Update\.zip)',Path(path).name,re.I)
    if not match:raise ValueError('Select a native build artifact from release-candidate, with its original filename.')
    version,platform,arch,kind=match.groups();platform=platform.lower();arch=arch.lower();kind=kind.lower()
    arch='arm64' if arch in ('arm64','aarch64') else 'x64'
    channels={('win32','portable.zip'):'windows-portable',('win32','setup.exe'):'windows-installer',('darwin','update.zip'):'macos'}
    channel=channels.get((platform,kind))
    if channel is None:raise ValueError('Invalid OS and package type combination.')
    return channel+'-'+arch,version

def create_manifest(key_path, password, version, packages, notes='', enabled=True, days=30, public_key=PUBLIC_KEY):
    version_tuple(version)
    if not 1 <= days <= 30:
        raise ValueError('Validity must be 1-30 days.')
    key = serialization.load_pem_private_key(Path(key_path).read_bytes(), password=password)
    if not isinstance(key, Ed25519PrivateKey) or key.public_key().public_bytes_raw().hex() != public_key:
        raise ValueError('Private key does not match the embedded release public key.')
    releases = {}
    used = set()
    for target, source in packages.items() if enabled else ():
        if target not in TARGETS:
            raise ValueError('Unknown target: ' + target)
        path = Path(source)
        suffix = '.exe' if 'installer' in target else '.zip'
        if path.suffix.lower() != suffix or not path.is_file():
            raise ValueError(f'{target}: select a {suffix} build artifact.')
        if version not in path.name.split('_') and not any(part.startswith(version + '-') for part in path.name.split('_')):
            raise ValueError(f'{target}: filename does not match version {version}.')
        size = path.stat().st_size
        if not 0 < size <= MAX_PACKAGE:
            raise ValueError(f'{target}: invalid package size.')
        if path.name.casefold() in used:
            raise ValueError('Each target must have a unique filename.')
        used.add(path.name.casefold())
        with path.open('rb') as f:
            digest = hashlib.file_digest(f, 'sha256').hexdigest()
        releases[target] = {'version': version, 'url': BASE + quote(path.name, safe=''),
                            'sha256': digest, 'size': size, 'notes': notes[:4000]}
    if enabled and not releases:
        raise ValueError('Select at least one build artifact.')
    now = int(time.time())
    payload = {'schema': 1, 'enabled': bool(enabled), 'issued': now,
               'expires': now + days * 86400, 'releases': releases}
    raw = json.dumps({'payload': payload, 'signature': base64.b64encode(key.sign(canonical(payload))).decode('ascii')}, indent=2).encode('utf-8')
    verify_manifest(raw, public_key)
    return raw


def main():
    from release_manager_qt import main as gui_main
    gui_main()

if __name__=='__main__':main()
