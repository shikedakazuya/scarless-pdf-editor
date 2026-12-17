# SPDX-License-Identifier: AGPL-3.0-only
import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch,Mock
import io,hashlib
from license_catalog import platforms_for, catalog, merge_catalog, inventory, build_catalog, backup, dump, qt_spec, public_lock
from source_cache import fetch
from release_info import VERSION
class LicenseCatalogTests(unittest.TestCase):
    def test_platforms(self):
        self.assertEqual(platforms_for('windows','AMD64'),('x64',['windows-installer-x64','windows-portable-x64']))
        self.assertEqual(platforms_for('macos','arm64'),('arm64',['macos-arm64']))
    def test_merge(self):
        old=catalog({'version':'0.4.54','platforms':['macos-arm64'],'dependencies':[]})
        merged=merge_catalog(old,catalog({'version':VERSION,'platforms':['windows-installer-x64','windows-portable-x64'],'dependencies':[]}))
        self.assertEqual(len(merged['releases']),2)
        self.assertEqual(len(merge_catalog(merged,catalog({'version':VERSION,'platforms':['windows-portable-x64'],'dependencies':[]}))['releases']),3)
    def test_inventory_actual_toc_not_freeze(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/'PIL'/'test.py';src.parent.mkdir();src.touch();native=root/'avcodec.dll';native.touch()
            d=Mock();d.metadata={'Name':'Pillow'};d.version='12.3.0';d.files=[Path('PIL/test.py')];d.locate_file.side_effect=lambda p:root/p
            unused=Mock();unused.metadata={'Name':'boto3'};unused.version='1';unused.files=[]
            toc=root/'Analysis-00.toc';toc.write_text(repr(([('PIL.test',str(src),'PYMODULE'),('avcodec.dll',str(native),'BINARY')],)))
            pkgs,ev,inv=inventory([toc],root,[d,unused]);self.assertIn('pillow',ev);self.assertNotIn('boto3',ev);self.assertIn('avcodec.dll',inv['native_payload']);self.assertEqual(inv['not_detected'][0]['name'],'boto3')
    def test_catalog_pending_and_actual_lock(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);source=root/'app.zip';source.write_bytes(b'fixture')
            fake=Mock();fake.metadata={'Name':'fake'};fake.version='1'
            record={'name':'fake','version':'1','license':None,'source_url':None,'unverified_reason':'unknown'}
            with patch('license_catalog.inventory',return_value=({'fake':fake},{'fake':{'test'}},{'warnings':[],'native_payload':['avcodec.dll'],'native_toc':[],'not_detected':[]})),patch('license_catalog.wheel_record',return_value=record),patch('license_catalog.native_records',return_value=[]):
                p,j=build_catalog(root,root,[],'windows','amd64',source,'fake==1\n')
            e=j['releases'][0];self.assertEqual(p.name,f'Scarless_PDF_Editor_{VERSION}-windows-x64_Licenses.json');self.assertFalse(e['dependencies_complete']);self.assertIsNone(e['source_url']);self.assertEqual(e['build_dependencies'],['fake==1']);self.assertEqual([x['name'] for x in e['unverified_dependencies']],['fake','FFmpeg']);self.assertEqual(e['dependencies'],[])
    def test_backup_dedup(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);p=root/'catalog.json';r={'name':'Qt','version':'6.12.1','source_url':'https://example.org/qt.tar.xz','source_sha256':'a'*64};dump(p,catalog({'version':VERSION,'platforms':['macos-arm64'],'dependencies':[r,dict(r,name='duplicate')]}))
            with patch('license_catalog.fetch',return_value=(root/'qt.tar.xz',{'sha256':'a'*64})) as f: self.assertEqual(len(backup(p,root)),1);f.assert_called_once()
    def test_cache_integrity_and_reuse(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);data=b'\x1f\x8bfixture';url='https://example.org/source.tar.gz';h=hashlib.sha256(data).hexdigest()
            with patch('source_cache.open_url',side_effect=lambda u:io.BytesIO(data)) as op:
                path,info=fetch(root,'old-key',url,'source.tar.gz',h)
                path2,_=fetch(root,'new-key',url,'source.tar.gz',h)
                self.assertEqual(path,path2);op.assert_called_once()
                with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'):fetch(root,'wrong-key',url,'source.tar.gz','b'*64)
                self.assertFalse((root/'archives'/'wrong-key'/'source.tar.gz').exists())
    def test_public_lock_excludes_nonstandard_install_lines(self):
        self.assertEqual(public_lock('pypdf==5.9.0\nlocal @ file:///private/home\n-e git+https://example.org/repo\n'),['pypdf==5.9.0'])
    def test_qt_verified_hash(self):
        self.assertEqual(qt_spec('6.12.1')['source_sha256'],'cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f')
if __name__=='__main__':unittest.main()
