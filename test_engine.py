# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile, unittest
from pathlib import Path
import pymupdf as f
from engine import PDF, compare_text

class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name); self.source=self.root/'sample.pdf'
        with f.open() as d:
            for i in range(3):
                p=d.new_page(width=595,height=842); p.insert_text((50,70),f'Page {i+1} ORIGINAL'); p.insert_text((50,120),'SECRET-XYZ'); p.insert_text((50,180),'Public data'); p.draw_rect(f.Rect(40,240,210,300),color=(0,0,0));
            d.save(self.source)
        self.pdf=PDF(self.source)
    def tearDown(self):self.pdf.doc.close(); self.tmp.cleanup()
    def test_page_ops(self):
        p=self.pdf; p.reorder([2,0,1]); self.assertIn('Page 3',p.doc[0].get_text()); p.rotate([0],90); self.assertEqual(p.doc[0].rotation,90); p.remove([1]); self.assertEqual(len(p.doc),2); p.blank(1); self.assertEqual(len(p.doc),3); p.insert([self.source],1); self.assertEqual(len(p.doc),6); out=self.root/'extract.pdf'; p.extract([0,3],out)
        with f.open(out) as d:self.assertEqual(len(d),2)
    def test_text_redact_save(self):
        p=self.pdf; p.text(0,f.Rect(50,200,400,240),'New entry'); p.text(0,f.Rect(50,320,400,380),'日本語テスト'); p.redact(0,f.Rect(45,103,180,125)); p.text(0,f.Rect(45,50,220,78),'REPLACED',replace=True); p.save(self.root/'edited.pdf')
        with f.open(self.root/'edited.pdf') as d:
            t=d[0].get_text(); self.assertIn('New entry',t); self.assertIn('日本語テスト',t); self.assertIn('REPLACED',t); self.assertNotIn('ORIGINAL',t); self.assertNotIn('SECRET-XYZ',t); self.assertIn('Public data',t); self.assertIn('SECRET-XYZ',d[1].get_text())
        self.assertIn('REPLACED',compare_text(self.source,self.root/'edited.pdf'))
    def test_undo_and_rollback(self):
        p=self.pdf; p.remove([1]); self.assertEqual(len(p.doc),2); self.assertTrue(p.history()); self.assertEqual(len(p.doc),3); self.assertTrue(p.history(True)); self.assertEqual(len(p.doc),2)
        with self.assertRaises(ValueError):p.text(0,f.Rect(45,50,46,51),'Too long',replace=True)
        self.assertIn('ORIGINAL',p.doc[0].get_text())
    def test_crop_annotations_image(self):
        p=self.pdf; p.crop(0,f.Rect(20,20,500,800)); self.assertEqual(p.doc[0].rect.width,480); p.annotate(0,f.Rect(30,35,120,50),'highlight'); p.annotate(0,f.Rect(30,80,120,120),'rectangle'); p.annotate(0,f.Rect(30,130,50,150),'note','hello'); self.assertEqual(len(list(p.doc[0].annots())),3)
        png=self.root/'img.png'; p.doc[1].get_pixmap(matrix=f.Matrix(.2,.2)).save(png); p.image(0,f.Rect(200,200,300,300),png); self.assertTrue(p.doc[0].get_images()); p.page_numbers(); p.save(self.source)
        with f.open(self.source) as d:self.assertEqual(len(d),3)
    def test_form(self):
        p=self.pdf
        def add(d):
            w=f.Widget(); w.field_name='Name'; w.field_type=f.PDF_WIDGET_TYPE_TEXT; w.rect=f.Rect(50,400,200,430); d[0].add_widget(w)
        p.change(add); w=next(p.doc[0].widgets()); p.form(0,w.xref,'Test user'); self.assertEqual(next(p.doc[0].widgets()).field_value,'Test user')
    def test_save_preserves_appearance_and_text(self):
        from save_safety import save_signature
        p=self.pdf;p.text(0,f.Rect(50,320,400,380),'日本語テスト')
        p.annotate(1,f.Rect(45,50,200,80),'highlight')
        expected=save_signature(p.doc);out=self.root/'safe.pdf';p.save(out)
        with f.open(out) as d:self.assertEqual(save_signature(d),expected)
        self.assertFalse(p.dirty)
    def test_save_after_stamp_move_with_warm_render_cache(self):
        from image_objects import add_object, get_object, preview
        from save_safety import page_signature, save_signature
        p=self.pdf
        p.doc[0].set_mediabox(f.Rect(0,0,612,792))
        image=self.root/'transparent-signature.png'
        svg=b'<svg xmlns="http://www.w3.org/2000/svg" width="930" height="510"><polyline points="13,200 440,30 110,499 840,200 500,450" stroke="black" stroke-opacity=".7" stroke-width="11" fill="none"/></svg>'
        with f.open(stream=svg,filetype='svg') as d:d[0].get_pixmap(alpha=True).save(str(image))
        def warm(page):
            page.get_pixmap(matrix=f.Matrix(.18,.18))
            page.get_pixmap(matrix=f.Matrix(3.48,3.48))
        warm(p.doc[0])
        x,y,w,h=110.12993268776697,597.5574490708245,73.53247609361435,50.02886974329437
        key=add_object(p,0,f.Rect(x,y,x+w,y+h),image)
        pg=p.doc[0];warm(pg);preview(pg,key)
        # Exercise the legacy raw rectangle edit without the new cache invalidation.
        # Depending on MuPDF/platform, the warm cache can render different pixels
        # than a freshly opened document; do not require that bug on every OS.
        dest=f.Rect(x+.1234,y+.5678,x+w+.1234,y+h+.5678)
        def raw_move(d):
            page=d[0];get_object(page,key).set_rect(dest)
        p.change(raw_move)
        warm(p.doc[0]);before=p.doc[0].get_text()
        out=self.root/'moved-stamp.pdf';p.save(out)
        with f.open(out) as d:
            self.assertEqual(d[0].get_text(),before)
            self.assertEqual(save_signature(d),save_signature(p.doc,fresh=True))
            page=d[0]
            for a,b in zip(get_object(page,key).rect,dest):self.assertAlmostEqual(a,b,places=3)
        self.assertFalse(p.dirty)
        self.assertTrue(p.history());self.assertTrue(p.history(True))

    def test_save_failure_preserves_existing_destination(self):
        from unittest.mock import patch
        from save_safety import UnsafeSave
        p=self.pdf;p.text(0,f.Rect(50,320,400,380),'日本語テスト')
        original=self.source.read_bytes()
        actual_save=f.Document.save
        def corrupt_save(doc,path,**kwargs):
            actual_save(doc,path,**kwargs)
            with f.open(path) as altered:
                altered[0].insert_text((20,400),'Unexpected change')
                actual_save(altered,path,incremental=True,encryption=f.PDF_ENCRYPT_KEEP)
        with patch.object(f.Document,'save',corrupt_save):
            with self.assertRaises(UnsafeSave):p.save(self.source)
        self.assertEqual(self.source.read_bytes(),original);self.assertTrue(p.dirty)
        self.assertEqual(list(self.root.glob('*.pdf')),[self.source])
if __name__=='__main__':unittest.main(verbosity=2)
