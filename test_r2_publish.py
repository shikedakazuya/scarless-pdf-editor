import hashlib, io, json, tempfile, unittest
from pathlib import Path
from urllib.parse import urlsplit
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from r2_publish import Publisher, FEED_KEY, BUCKET, read_signed, sign_feed
from update_core import FEED

class Missing(Exception):
    response={'Error':{'Code':'NoSuchKey'}}

class FakeR2:
    def __init__(self): self.objects={}; self.writes=[]; self.fail_manifest=False; self.bad_public=False
    def get_object(self,Bucket,Key):
        if Key not in self.objects: raise Missing()
        raw=self.objects[Key];return {'Body':io.BytesIO(raw),'ETag':'"'+hashlib.md5(raw).hexdigest()+'"'}
    def put_object(self,Bucket,Key,Body,**kw):
        if kw.get('IfNoneMatch')=='*' and Key in self.objects: raise RuntimeError('precondition')
        if 'IfMatch' in kw and (Key not in self.objects or self.get_object(Bucket,Key)['ETag']!=kw['IfMatch']):raise RuntimeError('precondition')
        if self.fail_manifest and Key==FEED_KEY: raise RuntimeError('precondition')
        self.objects[Key]=Body.read() if hasattr(Body,'read') else Body;self.writes.append((Key,kw))
    def public(self,url):
        name=urlsplit(url).path.lstrip('/')
        return io.BytesIO(b'corrupt' if self.bad_public and name!=FEED_KEY else self.objects[name])

class R2PublisherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.key=Ed25519PrivateKey.generate();self.pub=self.key.public_key().public_bytes_raw().hex();self.pwd=b'test-passphrase';self.pem=self.root/'key.pem'
        self.pem.write_bytes(self.key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(self.pwd)))
        self.r2=FakeR2();self.history=self.root/'history';self.p=Publisher(self.r2,self.pub,self.history,self.r2.public,lambda _:None)
    def package(self,version='0.4.40',name='Windows',data=b'package'):
        path=self.root/f'{name}_{version}_Portable.zip';path.write_bytes(data);return path
    def publish(self,version='0.4.40',target='windows-portable-x64',path=None):
        return self.p.publish(self.pem,self.pwd,version,{target:path or self.package(version)},'test')
    def test_publish_last_and_no_overwrite(self):
        path=self.package();p=self.publish(path=path);self.assertEqual([k for k,_ in self.r2.writes],[path.name,FEED_KEY]);self.assertTrue(p['enabled']);self.assertEqual(self.r2.writes[-1][1]['CacheControl'],'no-store, max-age=0')
        self.publish(path=path);self.assertEqual([k for k,_ in self.r2.writes].count(path.name),1);self.assertIn('IfMatch',self.r2.writes[-1][1]);self.assertTrue(list(self.history.glob('*.json')))
        path.write_bytes(b'changed');before=self.r2.objects[FEED_KEY];self.assertRaises(ValueError,self.publish,path=path);self.assertEqual(before,self.r2.objects[FEED_KEY])
    def test_merge_and_disable_enable(self):
        self.publish();self.publish(target='macos-arm64',path=self.package(name='Mac'))
        old=self.p.current()[2];self.assertEqual(len(old['releases']),2)
        off=self.p.toggle(self.pem,self.pwd,False);self.assertFalse(off['enabled']);self.assertEqual(off['releases'],old['releases'])
        on=self.p.toggle(self.pem,self.pwd,True);self.assertTrue(on['enabled']);self.assertEqual(on['releases'],old['releases'])
    def test_corrupt_public_package_never_switches_feed(self):
        self.publish();before=self.r2.objects[FEED_KEY];self.r2.bad_public=True
        self.assertRaises(ValueError,self.publish,'0.4.41');self.assertEqual(before,self.r2.objects[FEED_KEY])
    def test_bad_existing_signature_fails_closed(self):
        self.publish();self.r2.objects[FEED_KEY]=b'{}';count=len(self.r2.writes)
        with self.assertRaises(Exception):self.publish('0.4.41')
        self.assertEqual(count,len(self.r2.writes))
    def test_failed_conditional_manifest_write_keeps_old(self):
        self.publish();before=self.r2.objects[FEED_KEY];self.r2.fail_manifest=True
        with self.assertRaises(RuntimeError):self.publish('0.4.41')
        self.assertEqual(before,self.r2.objects[FEED_KEY])
    def test_restore_prior_feed(self):
        self.publish();old=self.r2.objects[FEED_KEY];self.publish('0.4.41');hist=next(p for p in self.history.glob('*.json') if p.read_bytes()==old)
        restored=self.p.restore(self.pem,self.pwd,hist);self.assertEqual(restored['releases']['windows-portable-x64']['version'],'0.4.40')
    def test_wrong_password_and_rollback_version(self):
        self.publish();before=self.r2.objects[FEED_KEY]
        with self.assertRaises(Exception):self.p.toggle(self.pem,b'wrong',False)
        self.assertRaises(ValueError,self.publish,'0.4.39');self.assertEqual(before,self.r2.objects[FEED_KEY])
    def test_disable_missing_feed(self):
        off=self.p.toggle(self.pem,self.pwd,False);self.assertFalse(off['enabled'])
        self.assertRaises(ValueError,self.p.toggle,self.pem,self.pwd,True)
