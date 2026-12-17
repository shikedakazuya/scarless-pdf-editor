# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile, unittest
from pathlib import Path
import pymupdf as f
from engine import PDF
from secure_export import add_mask, pending_masks, mask_count, export_secure
from text_layer import erase_annotation, annotation_at

class SecureExportTests(unittest.TestCase):
    def test_mask_reversible_and_saved(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=PDF();p.doc[0].insert_text((50,80),'SECRET');add_mask(p,0,(40,60,150,90))
            self.assertEqual(mask_count(p.doc),1);self.assertIn('SECRET',p.doc[0].get_text());self.assertTrue(p.history());self.assertEqual(mask_count(p.doc),0);self.assertTrue(p.history(True))
            path=Path(tmp)/'working.pdf';p.save(path);q=PDF(path);self.assertEqual(mask_count(q.doc),1)
            page=q.doc[0];xref=annotation_at(page,(70,70));self.assertIsNotNone(xref);erase_annotation(q,0,xref);self.assertEqual(mask_count(q.doc),0);self.assertIn('SECRET',q.doc[0].get_text());p.doc.close();q.doc.close()
    def test_export_fresh_pixels_and_no_hidden_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=PDF();page=p.doc[0];page.insert_text((60,80),'SECRET-42');page.insert_text((60,150),'PUBLIC');page.insert_text((60,80),'HIDDEN-42',render_mode=3);p.doc.set_metadata({'title':'SECRET-METADATA'});p.doc.embfile_add('secret.txt',b'SECRET-ATTACHMENT');p.doc.new_page();p.doc[1].insert_text((60,100),'SECOND PAGE');add_mask(p,0,(45,60,170,90));before=p.doc.tobytes(no_new_id=True);history=len(p.undo_stack)
            dest=Path(tmp)/'out.pdf';export_secure(p,dest,150);self.assertEqual(p.doc.tobytes(no_new_id=True),before);self.assertEqual(len(p.undo_stack),history)
            with f.open(dest) as q:
                self.assertEqual(len(q),2);self.assertEqual(q.embfile_count(),0);self.assertFalse(q.metadata['title']);self.assertFalse(q.get_xml_metadata());self.assertEqual(q.get_toc(),[])
                for page in q:
                    self.assertFalse(page.get_text().strip());self.assertEqual(len(page.get_images()),1);self.assertFalse(list(page.annots() or []));self.assertFalse(list(page.widgets() or []));self.assertFalse(page.get_links())
                page=q[0];pm=page.get_pixmap();self.assertEqual(pm.pixel(80,75),(0,0,0));self.assertEqual(pm.pixel(30,75),(255,255,255))
                for xref in range(1,q.xref_length()):
                    self.assertNotIn('SECRET',q.xref_object(xref));self.assertNotIn('HIDDEN-42',q.xref_object(xref))
            p.doc.close()
    def test_rotation_crop_mask_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rotation in (0,90,180,270):
                p=PDF();page=p.doc[0];page.set_cropbox(f.Rect(30,40,400,500));page.set_rotation(rotation);r=f.Rect(40,60,140,90);page.draw_rect(r,fill=(1,0,0));add_mask(p,0,r);page=p.doc[0];center=(r.tl+r.br)/2*page.rotation_matrix;path=Path(tmp)/f'{rotation}.pdf';export_secure(p,path,150)
                with f.open(path) as q:
                    pm=q[0].get_pixmap();self.assertEqual(pm.pixel(round(center.x),round(center.y)),(0,0,0));self.assertAlmostEqual(q[0].rect.width,page.rect.width);self.assertAlmostEqual(q[0].rect.height,page.rect.height)
                p.doc.close()
    def test_cancel_keeps_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=PDF();path=Path(tmp)/'out.pdf';path.write_bytes(b'prior');add_mask(p,0,(40,60,150,90))
            def cancel(*args):raise ValueError('cancelled')
            with self.assertRaises(ValueError):export_secure(p,path,150,cancel)
            self.assertEqual(path.read_bytes(),b'prior');self.assertEqual(list(Path(tmp).iterdir()),[path]);p.doc.close()
    def test_no_mask_or_same_file_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=PDF();path=Path(tmp)/'source.pdf';p.save(path)
            with self.assertRaises(ValueError):export_secure(p,Path(tmp)/'out.pdf')
            add_mask(p,0,(40,60,150,90));before=path.read_bytes()
            with self.assertRaises(ValueError):export_secure(p,path)
            self.assertEqual(path.read_bytes(),before);p.doc.close()
