# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile, unittest
from pathlib import Path
import pymupdf as f
from engine import PDF
from inline_text import add_inline_text
from added_text import groups,move,delete
from save_safety import save_signature
class AddedTextTests(unittest.TestCase):
    def setUp(self):
        self.p=PDF();page=self.p.doc[0];page.draw_rect(f.Rect(0,0,350,350),color=None,fill=(0,0,1));page.insert_text((20,20),'Original')
    def tearDown(self):self.p.doc.close()
    def add(self,text='Added text\nSecond line'):
        add_inline_text(self.p,0,(40,40),text,12,(0,0,0),background=(1,1,1),background_min_size=(120,50));return groups(self.p.doc[0])[-1][0]
    def test_move_background_and_text(self):
        key=self.add();page=self.p.doc[0];self.assertEqual(page.get_pixmap().pixel(41,41),(255,255,255));move(self.p,0,key,(120,100));page=self.p.doc[0];self.assertEqual(page.get_pixmap().pixel(41,41),(0,0,255));self.assertEqual(page.get_pixmap().pixel(161,141),(255,255,255));self.assertIn('Original',page.get_text());self.assertIn('Second line',page.get_text());self.assertAlmostEqual(groups(page)[0][1].x0,160)
    def test_undo_and_roundtrip(self):
        key=self.add('日本語');before=save_signature(self.p.doc);move(self.p,0,key,(100,80));self.assertTrue(self.p.history());self.assertEqual(save_signature(self.p.doc),before);self.assertTrue(self.p.history(True))
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'test.pdf';self.p.save(path);other=PDF(path)
            try:self.assertEqual(groups(other.doc[0])[0][0],key);delete(other,0,key);self.assertEqual(other.doc[0].get_text().strip(),'Original')
            finally:other.doc.close()
    def test_out_of_bounds_rollback(self):
        key=self.add();before=save_signature(self.p.doc)
        with self.assertRaises(ValueError):move(self.p,0,key,(-500,0))
        self.assertEqual(save_signature(self.p.doc),before)
    def test_modified_stream_not_movable(self):
        key=self.add();page=self.p.doc[0];x=page.get_contents()[-1];self.p.doc.update_stream(x,self.p.doc.xref_stream(x).replace(b'\nQ\n',b'\nQ \n',1));self.assertFalse(groups(page))
        with self.assertRaises(ValueError):delete(self.p,0,key)
    def test_separate_groups(self):
        one=self.add('One');add_inline_text(self.p,0,(100,220),'Two',14,(0,0,0));two=groups(self.p.doc[0])[-1][0];delete(self.p,0,one);self.assertEqual([k for k,r in groups(self.p.doc[0])],[two]);self.assertIn('Two',self.p.doc[0].get_text());self.assertNotIn('One',self.p.doc[0].get_text())
