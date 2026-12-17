# SPDX-License-Identifier: AGPL-3.0-only
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from release_config import ReleaseConfig,SERVICE

class FakeVault:
    def __init__(self):self.values={}
    def get_password(self,service,user):return self.values.get((service,user))
    def set_password(self,service,user,value):self.values[service,user]=value
    def delete_password(self,service,user):del self.values[service,user]

class ConfigTests(unittest.TestCase):
    def test_config_no_secrets_and_profile_reload(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'chosen'/'Config.ini';cfg=ReleaseConfig(path);cfg.account='a'*32;cfg.private_key=str(Path(d)/'key.pem');cfg.save()
            vault=FakeVault()
            with patch.object(ReleaseConfig,'vault',return_value=vault):
                cfg.save_r2('access-secret-test','r2-secret-test');cfg.save_passphrase('private-passphrase-test')
                raw=path.read_text();self.assertNotIn('access-secret-test',raw);self.assertNotIn('r2-secret-test',raw);self.assertNotIn('private-passphrase-test',raw)
                fresh=ReleaseConfig(path);self.assertEqual(fresh.profile,cfg.profile);self.assertEqual(fresh.get_r2(),('access-secret-test','r2-secret-test'));self.assertEqual(fresh.get_passphrase(),'private-passphrase-test')
                fresh.account='b'*32;self.assertIsNone(fresh.get_r2());fresh.private_key='other.pem';self.assertIsNone(fresh.get_passphrase());fresh.forget();self.assertFalse(vault.values)
    def test_profiles_independent(self):
        with tempfile.TemporaryDirectory() as d:
            a=ReleaseConfig(Path(d)/'a.ini');b=ReleaseConfig(Path(d)/'b.ini');self.assertNotEqual(a.profile,b.profile)
    def test_no_plaintext_backend_on_linux(self):
        with patch('release_config.sys.platform','linux'),self.assertRaises(RuntimeError):ReleaseConfig().vault()
    def test_blank_key_uses_default(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'Config.ini';p.write_text('[signing]\nprivate_key =\n');self.assertTrue(ReleaseConfig(p).private_key.endswith('update-private.pem'))
