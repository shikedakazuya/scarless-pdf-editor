# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Optional Authenticode hook. Secrets are not stored in the source tree."""
import json, os, subprocess, sys
from pathlib import Path

ENV = 'BAYSPAIR_SIGN_CONFIG'

def signing_commands():
    if os.environ.get("SCARLESS_BUILD_SIGNING") == "0":
        return None
    path = os.environ.get(ENV)
    if not path:
        default = Path.home() / 'ScarlessSigning' / 'windows-sign.json'
        if not default.is_file():
            return None
        path = str(default)
    config = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(config, dict):
        raise ValueError('Signing config must be a JSON object.')
    for name in ('sign', 'verify'):
        args = config.get(name)
        if not isinstance(args, list) or not args or any(not isinstance(a, str) or not a for a in args):
            raise ValueError(f'Signing config requires a nonempty {name} command array.')
    return config

def require_release_signing():
    config = signing_commands()
    if config is None:
        raise RuntimeError('Release signing is required. Configure BAYSPAIR_SIGN_CONFIG or ~/ScarlessSigning/windows-sign.json. Use Build_Windows_Dev.bat for unsigned testing.')
    for name in ('sign', 'verify'):
        import shutil
        if not shutil.which(config[name][0]):
            raise RuntimeError('Signing executable not found: ' + config[name][0])
    return config

def sign_file(path):
    config = signing_commands()
    if config is None:
        raise RuntimeError(f'{ENV} is not set.')
    path = Path(path).resolve(strict=True)
    for name in ('sign', 'verify'):
        subprocess.run([*config[name], str(path)], check=True)

if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: sign_windows.py FILE')
    sign_file(sys.argv[1])
