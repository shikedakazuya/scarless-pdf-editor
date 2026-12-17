# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Interactive one-time local signing key setup; never bundle the private key."""
from pathlib import Path
import getpass
from cryptography.hazmat.primitives import serialization
from update_release import keygen
ROOT=Path(__file__).resolve().parent

def main():
    public=ROOT/'update_public_key.py'
    from update_public_key import PUBLIC_KEY
    if PUBLIC_KEY:
        print('Already configured. Keep this public key on all build machines:',PUBLIC_KEY)
        return
    default=Path.home()/'ScarlessSigning'/'update-private.pem'
    raw=input(f'Private key path [{default}]: ').strip()
    path=(Path(raw).expanduser() if raw else default).resolve()
    if ROOT==path or ROOT in path.parents:raise SystemExit('Choose a path outside the project folder.')
    path.parent.mkdir(parents=True,exist_ok=True)
    if not path.exists():keygen(path)
    password=getpass.getpass('Unlock existing/new private key: ').encode()
    key=serialization.load_pem_private_key(path.read_bytes(),password=password)
    value=key.public_key().public_bytes_raw().hex()
    if len(value)!=64:raise ValueError('Expected Ed25519 public key')
    public.write_text('# SPDX-License-Identifier: AGPL-3.0-only\nPUBLIC_KEY = '+repr(value)+'\n',encoding='utf-8')
    print('Configured public key:',value,'\nPrivate key:',path,'\nBack up the key and passphrase securely. Copy only update_public_key.py to the other build machine.')
if __name__=='__main__':main()
