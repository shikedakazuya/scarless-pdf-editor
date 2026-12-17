# SPDX-License-Identifier: AGPL-3.0-only
import base64, hashlib, json, tempfile, time, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from update_core import canonical, verify_manifest, select_release, verify_package, version_tuple, channel, fetch
from update_apply import validate_zip,replace_portable,EXE,APP

class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.key=Ed25519PrivateKey.generate();self.pub=self.key.public_key().public_bytes_raw().hex();self.now=int(time.time());self.release={'version':'0.4.39','url':'https://example.com/pkg.zip','sha256':hashlib.sha256(b'abc').hexdigest(),'size':3};self.payload={'schema':1,'enabled':True,'issued':self.now,'expires':self.now+60,'releases':{'windows-portable-x64':self.release}}
    def signed(self):return json.dumps({'payload':self.payload,'signature':base64.b64encode(self.key.sign(canonical(self.payload))).decode()}).encode()
    def test_feed(self):
        payload=verify_manifest(self.signed(),self.pub,self.now);self.assertEqual(select_release(payload,'windows-portable','x64','0.4.38'),self.release);self.assertIsNone(select_release(payload,'macos','x64'));self.assertIsNone(select_release(payload,'windows-portable','x64','0.4.39'));self.payload['enabled']=False;self.assertIsNone(select_release(verify_manifest(self.signed(),self.pub,self.now),'windows-portable','x64'))
    def test_tampered_and_expired(self):
        raw=self.signed().replace(b'0.4.39',b'0.4.99');
        with self.assertRaises(Exception):verify_manifest(raw,self.pub,self.now)
        with self.assertRaises(ValueError):verify_manifest(self.signed(),self.pub,self.now+61)
    def test_unsigned(self):
        with self.assertRaises(ValueError):verify_manifest(self.signed(),'')
        with patch('update_core.PUBLIC_KEY',''):self.assertEqual(fetch('windows-portable','x64'),(None,None))
    def test_version_and_https(self):
        self.assertGreater(version_tuple('0.10.0'),version_tuple('0.9.9'))
        self.release['url']='http://example.com/pkg.zip'
        with self.assertRaises(ValueError):select_release(self.payload,'windows-portable','x64','0.4.38')
    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'pkg';path.write_bytes(b'abc');verify_package(path,self.release);path.write_bytes(b'abd')
            with self.assertRaises(ValueError):verify_package(path,self.release)
    def test_zip_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('../outside','bad')
            with zipfile.ZipFile(p) as z:
                with self.assertRaises(ValueError):validate_zip(z)
    def test_portable_preserves_userdata(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'app';root.mkdir();(root/'portable.flag').touch();(root/EXE).write_text('old');(root/'_internal').mkdir();(root/'_internal'/'old').touch();(root/'UserData').mkdir();(root/'UserData'/'settings.ini').write_text('user');(root/'my.pdf').write_text('document');p=Path(d)/'release.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr(APP+'/'+EXE,'new');z.writestr(APP+'/_internal/new','new');z.writestr(APP+'/portable.flag','')
            replace_portable(root,p);self.assertEqual((root/EXE).read_text(),'new');self.assertEqual((root/'UserData'/'settings.ini').read_text(),'user');self.assertEqual((root/'my.pdf').read_text(),'document');self.assertFalse((root/'_internal'/'old').exists())
    def test_portable_rolls_back_failed_startup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'app';root.mkdir();(root/'portable.flag').touch();(root/EXE).write_text('old');(root/'_internal').mkdir();(root/'_internal'/'old').touch();(root/'UserData').mkdir();(root/'UserData'/'settings.ini').write_text('user');p=Path(d)/'release.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr(APP+'/'+EXE,'new');z.writestr(APP+'/_internal/new','new');z.writestr(APP+'/portable.flag','')
            def fail():
                self.assertEqual((root/EXE).read_text(),'new')
                self.assertTrue(any(root.glob('.scarless-update-*/backup/'+EXE)))
                raise RuntimeError('startup failed')
            with self.assertRaisesRegex(RuntimeError,'startup failed'):replace_portable(root,p,fail)
            self.assertEqual((root/EXE).read_text(),'old');self.assertTrue((root/'_internal'/'old').exists());self.assertFalse((root/'_internal'/'new').exists());self.assertEqual((root/'UserData'/'settings.ini').read_text(),'user')
    def test_portable_rejects_userdata(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'app';root.mkdir();(root/'portable.flag').touch();(root/EXE).write_text('old');(root/'_internal').mkdir();p=Path(d)/'release.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr(APP+'/'+EXE,'new');z.writestr(APP+'/_internal/new','new');z.writestr(APP+'/portable.flag','');z.writestr(APP+'/UserData/settings.ini','bad')
            with self.assertRaises(ValueError):replace_portable(root,p)
            self.assertEqual((root/EXE).read_text(),'old')
    def test_source_mode(self):self.assertEqual(channel(),'source')
if __name__=='__main__':unittest.main()
