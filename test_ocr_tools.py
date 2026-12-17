# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import pymupdf as f
from engine import PDF
from ocr_tools import *
from text_layer import runs

class Packs(unittest.TestCase):
    def test_import_and_find(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); src=root/'eng.traineddata';src.write_bytes(b'x'*100001)
            dest=install_model('eng',root/'pack',src)
            self.assertEqual(dest.read_bytes(),src.read_bytes());self.assertEqual(find_data('eng',root/'pack'),str(root/'pack'))
            self.assertTrue((root/'pack'/'LICENSE.txt').exists())
    def test_bad_hash_and_cancel(self):
        import io
        with tempfile.TemporaryDirectory() as t:
            with patch('urllib.request.urlopen',return_value=io.BytesIO(b'x'*200000)):
                with self.assertRaisesRegex(ValueError,'checksum'):install_model('eng',t)
            self.assertFalse(list(Path(t).glob('*.traineddata')))
            with patch('urllib.request.urlopen',return_value=io.BytesIO(b'x'*200000)):
                with self.assertRaises(Cancelled):install_model('eng',t,progress=lambda n:False)
            self.assertEqual(list(Path(t).iterdir()),[])
    @unittest.skipUnless(find_data('eng'),'OCR language data unavailable')
    def test_verified_download(self):
        src=Path(find_data('eng'))/'eng.traineddata'
        if hashlib.sha256(src.read_bytes()).hexdigest()!=MODELS['eng'][1]:self.skipTest('System model differs from pinned release')
        with tempfile.TemporaryDirectory() as t, patch('urllib.request.urlopen',side_effect=lambda *a,**kw:src.open('rb')):
            dest=install_model('eng',t);self.assertEqual(hashlib.sha256(dest.read_bytes()).hexdigest(),MODELS['eng'][1])
    def test_language_whitelist(self):
        with self.assertRaises(ValueError):languages('../bad')

@unittest.skipUnless(find_data('eng'),'OCR language data unavailable')
class Searchable(unittest.TestCase):
    def make(self,rotation=0,crop=False):
        p=PDF();page=p.doc[0];page.set_mediabox(f.Rect(0,0,340,180))
        with f.open() as text:
            q=text.new_page(width=340,height=180);q.insert_text((40,80),'OCR TEST 123',fontsize=24);pix=q.get_pixmap(dpi=250)
            page.insert_image(page.rect,pixmap=pix)
        if crop:page.set_cropbox(f.Rect(10,10,330,170))
        page.set_rotation(rotation);return p
    def test_preserve_and_save(self):
        for rot,crop in [(0,False),(90,False),(270,True)]:
            p=self.make(rot,crop);q=p.doc[0];before=q.get_pixmap().samples;images=len(q.get_images());page_rect=q.rect
            done,skip,empty=batch_searchable(p,[0],'eng',find_data('eng'))
            self.assertEqual(done,[0]);q=p.doc[0];self.assertEqual(q.rotation,rot);self.assertEqual(q.rect,page_rect);self.assertEqual(before,q.get_pixmap().samples);self.assertEqual(len(q.get_images()),images)
            self.assertIn('OCR TEST 123',q.get_text());self.assertTrue(is_ocr_layer(runs(q)));self.assertTrue(all(t['type']==3 for t in q.get_texttrace()))
            with tempfile.TemporaryDirectory() as t:
                path=Path(t)/'out.pdf';p.save(path)
                with f.open(path) as d:self.assertIn('OCR TEST 123',d[0].get_text());self.assertEqual(before,d[0].get_pixmap().samples)
            self.assertTrue(p.history());self.assertFalse(has_text(p.doc[0]));p.doc.close()
    def test_skip_and_cancel(self):
        p=self.make();q=p.doc.new_page();q.insert_text((40,80),'Native')
        with self.assertRaises(Cancelled):batch_searchable(p,[0,1],'eng',find_data('eng'),progress=lambda n,total,i:n==0)
        self.assertFalse(has_text(p.doc[0]));self.assertFalse(p.dirty)
        self.assertEqual(batch_searchable(p,[0,1],'eng',find_data('eng'))[:2],([0],[1]));self.assertEqual(batch_searchable(p,[0,1],'eng',find_data('eng'))[:2],([],[0,1]));p.doc.close()
    def test_blank_and_mask(self):
        p=PDF();self.assertEqual(batch_searchable(p,[0],'eng',find_data('eng')),([],[],[0]));self.assertFalse(p.dirty);p.doc.close()
        p=self.make();from secure_export import add_mask
        add_mask(p,0,f.Rect(30,30,160,90));before=len(p.undo_stack)
        with self.assertRaisesRegex(ValueError,'black masks'):batch_searchable(p,[0],'eng',find_data('eng'))
        self.assertEqual(len(p.undo_stack),before);self.assertFalse(has_text(p.doc[0]));p.doc.close()
    @unittest.skipUnless(find_data('jpn'),'Japanese data unavailable')
    def test_japanese(self):
        p=PDF();q=p.doc[0]
        with f.open() as d:
            a=d.new_page(width=340,height=150);a.insert_text((20,65),'日本語の文字認識',fontname='japan',fontsize=24);pix=a.get_pixmap(dpi=300);q.set_mediabox(a.rect);q.insert_image(q.rect,pixmap=pix)
        before=q.get_pixmap().samples;done,_,_=batch_searchable(p,[0],'jpn',find_data('jpn'),300);self.assertEqual(done,[0]);self.assertIn('日本語',''.join(p.doc[0].get_text().split()));self.assertEqual(before,p.doc[0].get_pixmap().samples);p.doc.close()
