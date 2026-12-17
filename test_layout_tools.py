# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest,tempfile,io
from pathlib import Path
import pymupdf as f
from engine import PDF
from layout_tools import aligned_rect,move_text
from text_layer import runs
from font_resolver import editable_embedding,buffer_embedding,face_bytes,faces,local_faces,subset_buffer,preview_print_fonts
from fontTools.ttLib import TTFont

class LayoutTests(unittest.TestCase):
    def setUp(self):
        self.p=PDF();self.p.doc[0].insert_text((60,100),'Move this text',fontsize=12);self.p.doc[0].draw_line((20,115),(400,115))
    def tearDown(self):self.p.doc.close()
    def run_text(self):return next(r for r in runs(self.p.doc[0]) if ''.join(c['c'] for c in r['chars'])=='Move this text')
    def test_drag_move(self):
        r=self.run_text();move_text(self.p,0,r,dx=35,dy=80);q=self.run_text();self.assertAlmostEqual(q['origin'].x,95);self.assertAlmostEqual(q['origin'].y,180);self.assertEqual(len(self.p.doc[0].get_drawings()),1);self.assertEqual(self.p.doc[0].get_text().count('Move this text'),1);self.assertTrue(self.p.history());self.assertAlmostEqual(self.run_text()['origin'].x,60)
    def test_center_and_right(self):
        move_text(self.p,0,self.run_text(),align='center');r=self.run_text();self.assertAlmostEqual((r['box'].x0+r['box'].x1)/2,self.p.doc[0].rect.width/2,places=2);move_text(self.p,0,r,align='right',margin=30);r=self.run_text();self.assertAlmostEqual(r['box'].x1,self.p.doc[0].rect.width-30,places=2);move_text(self.p,0,r,align='left',margin=20);self.assertAlmostEqual(self.run_text()['box'].x0,20,places=2)
    def test_image_alignment_geometry(self):
        r=f.Rect(20,30,120,80);b=f.Rect(0,0,600,800);self.assertEqual(aligned_rect(r,b,'center'),f.Rect(250,30,350,80));self.assertEqual(aligned_rect(r,b,'right',margin=10),f.Rect(490,30,590,80));self.assertEqual(aligned_rect(r,b,'left',margin=20),f.Rect(20,30,120,80))
    def test_outside_page_rollback(self):
        before=self.p.doc[0].get_text();self.assertRaises(ValueError,move_text,self.p,0,self.run_text(),dy=-300);self.assertEqual(self.p.doc[0].get_text(),before);self.assertFalse(self.p.dirty)
    def test_save_reopen(self):
        move_text(self.p,0,self.run_text(),align='center');
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'aligned.pdf';self.p.save(out)
            with f.open(out) as doc:self.assertEqual(doc[0].get_text().strip(),'Move this text');self.assertAlmostEqual((runs(doc[0])[0]['box'].x0+runs(doc[0])[0]['box'].x1)/2,doc[0].rect.width/2,places=2)
    def test_move_uses_document_snapshot_not_page_import(self):
        from unittest.mock import patch
        with patch.object(f.Document,'insert_pdf',side_effect=AssertionError('Page import must not be used for native movement')):
            move_text(self.p,0,self.run_text(),dx=7.181,dy=5.432)
        self.assertAlmostEqual(self.run_text()['origin'].x,67.181,places=3)
        self.assertAlmostEqual(self.run_text()['origin'].y,105.432,places=3)
    def test_same_x_glyphs_with_small_coordinate_jitter(self):
        from collections import Counter
        from native_move import _same_moved_glyphs
        style=('A','Test',4,0,255,12.)
        a=Counter([style+(10.0001,30.,6.,12.),style+(10.0002,50.,6.,12.)])
        b=Counter([style+(10.0002,30.,6.,12.),style+(10.0001,50.,6.,12.)])
        self.assertTrue(_same_moved_glyphs(a,b))
        c=Counter([style+(10.0002,30.,6.,12.),style+(10.0001,50.1,6.,12.)])
        self.assertFalse(_same_moved_glyphs(a,c))
    def test_glyph_style_ignores_inferred_superscript_only(self):
        from native_move import _glyphs,_same_moved_glyphs
        r=self.run_text();r2=dict(r,flags=r['flags']^1)
        self.assertTrue(_same_moved_glyphs(_glyphs([r],raw_geometry=True),_glyphs([r2],raw_geometry=True)))
        r3=dict(r,flags=r['flags']^16)
        self.assertFalse(_same_moved_glyphs(_glyphs([r],raw_geometry=True),_glyphs([r3],raw_geometry=True)))
    def test_invisible_rejected(self):
        self.p.doc[0].insert_text((60,200),'Invisible',render_mode=3);r=next(r for r in runs(self.p.doc[0]) if r['alpha']==0);self.assertRaises(ValueError,move_text,self.p,0,r,20,10)

class FontPolicyTests(unittest.TestCase):
    def test_flags(self):
        for v in [0,8,0x100,0x108]:self.assertTrue(editable_embedding(v),v)
        for v in [None,2,4,0x200,0x208,0xC,1,0x10]:self.assertFalse(editable_embedding(v),v)
    def test_real_font_flags_and_no_subset(self):
        face=next((v for v in local_faces() if v.path.suffix=='.ttf' and editable_embedding(v.fs_type)),None)
        if not face:self.skipTest('No local editable TrueType font')
        original=face_bytes(face)
        with tempfile.TemporaryDirectory() as tmp:
            for bits in [2,4,8,0x100,0x200]:
                path=Path(tmp)/f'test{bits}.ttf'
                with TTFont(io.BytesIO(original)) as ft:ft['OS/2'].fsType=bits;ft.save(path)
                v=faces(path)[0];self.assertEqual(v.fs_type,bits)
                if bits in [2,4,0x200]:self.assertRaises(ValueError,face_bytes,v)
                else:
                    data=face_bytes(v);self.assertEqual(buffer_embedding(data),bits)
                    if bits==0x100:self.assertEqual(subset_buffer(data,'ABC'),data)
                if bits==4:
                    # Simulated document originally created for viewing/printing.
                    out=Path(tmp)/'readonly.pdf'
                    with f.open() as d:
                        page=d.new_page();page.insert_font(fontname='FP',fontbuffer=path.read_bytes());page.insert_text((40,60),'ABC',fontname='FP');d.save(out)
                    pdf=PDF(out)
                    try:
                        self.assertTrue(pdf.read_only_fonts);self.assertRaises(ValueError,pdf.blank,0);self.assertRaises(ValueError,pdf.save,Path(tmp)/'other.pdf')
                    finally:pdf.doc.close()
