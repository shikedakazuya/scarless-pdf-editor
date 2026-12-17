# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Offline release publisher. Keep the private key outside the source tree."""
import argparse, base64, getpass, hashlib, json, os, time
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from update_core import canonical, https_url, version_tuple

def keygen(path):
    path=Path(path).expanduser().resolve()
    root=Path(__file__).resolve().parent
    if root==path or root in path.parents:raise SystemExit("Private signing key must be outside the project.")
    password=getpass.getpass('New key passphrase: ').encode()
    if len(password)<12 or password!=getpass.getpass('Repeat passphrase: ').encode(): raise SystemExit('Passphrases must match and contain at least 12 characters.')
    key=Ed25519PrivateKey.generate()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f: f.write(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password)))
    print('PUBLIC KEY:',key.public_key().public_bytes_raw().hex())

def publish(args):
    key=serialization.load_pem_private_key(Path(args.key).read_bytes(),password=getpass.getpass('Key passphrase: ').encode())
    entries={}
    for target,version,file,url in args.release or []:
        if target not in ('windows-portable-x64','windows-portable-arm64','macos-x64','macos-arm64','windows-installer-x64','windows-installer-arm64'): raise ValueError('Unknown target: '+target)
        version_tuple(version);https_url(url);p=Path(file)
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        entries[target]={'version':version,'url':url,'sha256':digest,'size':p.stat().st_size,'notes':args.notes}
    now=int(time.time());payload={'schema':1,'enabled':not args.disabled,'issued':now,'expires':now+args.days*86400,'releases':entries}
    result={'payload':payload,'signature':base64.b64encode(key.sign(canonical(payload))).decode('ascii')}
    Path(args.output).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('Publish only this manifest to https://update.scarlessediting.com/manifest.json')

def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='cmd',required=True)
    k=sub.add_parser('keygen');k.add_argument('path')
    p=sub.add_parser('publish');p.add_argument('--key',required=True);p.add_argument('--output',required=True);p.add_argument('--disabled',action='store_true');p.add_argument('--days',type=int,choices=range(1,32),default=30);p.add_argument('--notes',default='');p.add_argument('--release',action='append',nargs=4,metavar=('TARGET','VERSION','FILE','HTTPS_URL'))
    a=parser.parse_args();keygen(a.path) if a.cmd=='keygen' else publish(a)
if __name__=='__main__':main()
