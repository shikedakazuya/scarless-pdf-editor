# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest, tempfile
from pathlib import Path
import pymupdf as f
from engine import PDF
from inline_text import add_inline_text
from text_layer import runs
class InlineTextTests(unittest.TestCase):
    def setUp(self): self.p=PDF()
    def tearDown(self):self.p.doc.close()
    def test_text_size_color_and_linebreak(self):
        add_inline_text(self.p,0,(40,60),'Line one\nLine two',18,(.2,.4,.6))
        rr=runs(self.p.doc[0]);self.assertEqual(len(rr),2);self.assertEqual(rr[0]['size'],18);self.assertAlmostEqual(rr[0]['origin'].x,40);self.assertGreater(rr[1]['origin'].y,rr[0]['origin'].y);self.assertEqual(rr[0]['color'],0x336699)
    def test_japanese_multiline(self):
        add_inline_text(self.p,0,(20,40),'日本語\u3000編集\n二行目',12,(0,0,0));text=self.p.doc[0].get_text();self.assertIn('日本語\u3000編集',text);self.assertIn('二行目',text)
    def test_undo_and_save(self):
        add_inline_text(self.p,0,(50,70),'Added text',10,(0,0,0));self.assertTrue(self.p.history());self.assertNotIn('Added text',self.p.doc[0].get_text());self.assertTrue(self.p.history(True))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.pdf';self.p.save(path)
            with f.open(path) as d:self.assertIn('Added text',d[0].get_text())
    def test_overflow_rollback(self):
        with self.assertRaises(ValueError):add_inline_text(self.p,0,(590,40),'Too wide',15,(0,0,0))
        self.assertFalse(self.p.dirty);self.assertEqual(self.p.doc[0].get_text(),'')
    def test_empty(self):
        add_inline_text(self.p,0,(40,40),'   ',12,(0,0,0));self.assertFalse(self.p.dirty)

    def test_background_color_and_roundtrip(self):
        # Give the background a known empty band below the text. The old
        # (41,41) probe can fall on antialiased ink in local macOS fonts.
        probe=(150,85); outside=(39,39)
        page=self.p.doc[0];page.draw_rect(f.Rect(0,0,200,200),color=None,fill=(0,0,1));before=page.get_pixmap().pixel(*probe)
        add_inline_text(self.p,0,(40,40),'Visible text',16,(0,0,0),background=(1,1,1),background_opacity=1,background_min_size=(140,50))
        page=self.p.doc[0];self.assertIn('Visible text',page.get_text());pix=page.get_pixmap()
        self.assertEqual(pix.pixel(*probe),(255,255,255));self.assertEqual(pix.pixel(*outside),before)
        # Verify a region, not just a single pixel; also verify visible ink.
        self.assertTrue(all(pix.pixel(x,y)==(255,255,255) for x in range(45,175) for y in range(80,88)))
        self.assertTrue(any(max(pix.pixel(x,y))<128 for x in range(40,175) for y in range(40,75)))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'background.pdf';self.p.save(path)
            with f.open(path) as d:
                self.assertEqual(d[0].get_pixmap().samples,pix.samples);self.assertIn('Visible text',d[0].get_text())
        self.p.history();self.assertEqual(self.p.doc[0].get_pixmap().pixel(*probe),before);self.assertNotIn('Visible text',self.p.doc[0].get_text())

    def test_background_transparency(self):
        add_inline_text(self.p,0,(40,40),'Text',16,(0,0,0),background=(1,0,0),background_opacity=.5,background_min_size=(100,50))
        pix=self.p.doc[0].get_pixmap()
        for x in range(45,135):
            for y in range(80,88):
                rgb=pix.pixel(x,y);self.assertEqual(rgb[0],255);self.assertTrue(120<=rgb[1]<=135 and 120<=rgb[2]<=135,rgb)
        self.assertEqual(pix.pixel(39,39),(255,255,255))
        self.assertIn('Text',self.p.doc[0].get_text())

    def test_automatic_background_uses_glyph_free_pixels(self):
        # Build an independent reference with the same text and no background.
        # Compare the automatically sized opaque background with the reference
        # across its interior, including ink, regardless of the local font.
        import math
        from added_text import groups
        ref=PDF()
        try:
            add_inline_text(ref,0,(40,40),'Visible text',16,(0,0,0))
            expected=ref.doc[0].get_pixmap()
            page=self.p.doc[0];page.draw_rect(f.Rect(0,0,200,200),color=None,fill=(0,0,1))
            add_inline_text(self.p,0,(40,40),'Visible text',16,(0,0,0),background=(1,1,1))
            page=self.p.doc[0];actual=page.get_pixmap();rect=groups(page)[0][1]
            white=ink=0
            for y in range(math.ceil(rect.y0)+1,math.floor(rect.y1)-1):
                for x in range(math.ceil(rect.x0)+1,math.floor(rect.x1)-1):
                    rgb=expected.pixel(x,y)
                    self.assertEqual(actual.pixel(x,y),rgb,(x,y))
                    if rgb==(255,255,255):white+=1
                    elif max(rgb)<128:ink+=1
            self.assertGreater(white,0);self.assertGreater(ink,0)
            self.assertEqual(actual.pixel(39,39),(0,0,255))
        finally:ref.doc.close()

    def test_minimum_background_size_and_overflow(self):
        page=self.p.doc[0];page.draw_rect(f.Rect(0,0,200,200),color=None,fill=(0,0,1))
        add_inline_text(self.p,0,(40,40),'Short',12,(0,0,0),background=(1,1,1),background_min_size=(120,40))
        pix=self.p.doc[0].get_pixmap();self.assertEqual(pix.pixel(155,75),(255,255,255));self.assertEqual(pix.pixel(165,75),(0,0,255))
        from save_safety import save_signature
        before=save_signature(self.p.doc);undo_count=len(self.p.undo_stack)
        with self.assertRaises(ValueError):add_inline_text(self.p,0,(40,40),'X',12,(0,0,0),background=(1,1,1),background_min_size=(10000,40))
        self.assertEqual(save_signature(self.p.doc),before);self.assertEqual(len(self.p.undo_stack),undo_count)
