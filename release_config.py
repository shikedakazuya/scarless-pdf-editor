# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Non-secret INI settings plus native OS credential storage (developer only)."""
import configparser
import json
import os
import sys
import tempfile
import uuid
from pathlib import Path

DEFAULT_CONFIG = Path.home() / 'ScarlessSigning' / 'Config.ini'
SERVICE = 'Scarless Release Manager'

class ReleaseConfig:
    def __init__(self, path=DEFAULT_CONFIG):
        self.path = Path(path).expanduser().resolve()
        self.account = ''
        self.private_key = str(Path.home() / 'ScarlessSigning' / 'update-private.pem')
        self.profile = uuid.uuid4().hex
        if self.path.exists():
            cfg = configparser.ConfigParser(interpolation=None)
            with self.path.open(encoding='utf-8-sig') as f: cfg.read_file(f)
            self.account = cfg.get('cloudflare', 'account_id', fallback='').strip()
            self.private_key = cfg.get('signing', 'private_key', fallback=self.private_key).strip() or self.private_key
            self.profile = cfg.get('credentials', 'profile', fallback=self.profile)
            if not self.profile or len(self.profile)>100 or not self.profile.isalnum():
                raise ValueError('Invalid credential profile in Config.ini')
    def save(self):
        cfg = configparser.ConfigParser(interpolation=None)
        cfg['cloudflare'] = {'account_id':self.account}
        cfg['signing'] = {'private_key':self.private_key}
        cfg['credentials'] = {'profile':self.profile}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix='.scarless-config-', dir=self.path.parent)
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f: cfg.write(f)
            os.replace(tmp,self.path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    def vault(self):
        # Never use a fallback plaintext keyring or store credentials in INI.
        if sys.platform == 'win32':
            from keyring.backends.Windows import WinVaultKeyring
            return WinVaultKeyring()
        if sys.platform == 'darwin':
            from keyring.backends.macOS import Keyring
            return Keyring()
        raise RuntimeError('Native credential storage is available on Windows and macOS only.')
    def _slot(self, purpose): return self.profile + ':' + purpose
    def get_r2(self):
        raw = self.vault().get_password(SERVICE,self._slot('r2'))
        if not raw: return None
        data = json.loads(raw)
        if data.get('account') != self.account: return None
        return data['access'],data['secret']
    def save_r2(self, access, secret):
        self.vault().set_password(SERVICE,self._slot('r2'),json.dumps({'account':self.account,'access':access,'secret':secret}))
    def get_passphrase(self):
        raw = self.vault().get_password(SERVICE,self._slot('signing'))
        if not raw:return None
        data = json.loads(raw)
        return data['password'] if data.get('key') == str(Path(self.private_key).expanduser().resolve()) else None
    def save_passphrase(self,password):
        self.vault().set_password(SERVICE,self._slot('signing'),json.dumps({'key':str(Path(self.private_key).expanduser().resolve()),'password':password}))
    def forget(self, *purposes):
        vault=self.vault()
        for purpose in purposes or ('r2','signing'):
            if vault.get_password(SERVICE,self._slot(purpose)) is not None:
                vault.delete_password(SERVICE,self._slot(purpose))
