# SPDX-License-Identifier: AGPL-3.0-only
import tempfile, unittest
from pathlib import Path
import pymupdf as f
from PIL import Image, ImageDraw
from engine import PDF
from image_objects import add_object, get_object, template_vector, move_object
from save_safety import save_signature, signed_pdf_policy

class SaveAndSVGTests(unittest.TestCase):
    def test_external_svg_stays_vector_and_reusable(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); svg=p/'signature.svg'; data='''<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50" viewBox="0 0 100 50"><title>署名</title><path d="M 5 25 C 30 0 50 50 95 25" stroke="black" stroke-width="3" fill="none"/></svg>'''.encode('utf-8');svg.write_bytes(data)
            pdf=PDF(); key=add_object(pdf,0,(50,50,150,100),svg);move_object(pdf,0,key,(100,100,300,200));out=p/'out.pdf';pdf.save(out);pdf.doc.close();svg.unlink()
            with f.open(out) as doc:
                self.assertEqual(template_vector(doc[0],key),data)
                # Inspect all xrefs, not merely get_page_images (which misses annotation images).
                self.assertFalse(any(doc.xref_get_key(x,'Subtype')[1]=='/Image' for x in range(1,doc.xref_length())))
                self.assertLess(out.stat().st_size,20000)
                pg=doc[0];a=get_object(pg,key);self.assertGreater(max(a.get_pixmap(alpha=True).samples[3::4]),200)
    def test_rgba_lossless_and_small(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);im=Image.new('RGBA',(1689,1800),(0,0,0,0));draw=ImageDraw.Draw(im);draw.line([(20,150),(500,1000),(1100,350),(1600,1200)],fill=(10,20,30,255),width=20);src=p/'sign.png';im.save(src)
            pdf=PDF();add_object(pdf,0,(50,50,100,100),src);expected=save_signature(pdf.doc,fresh=True);out=p/'out.pdf';pdf.save(out);pdf.doc.close()
            self.assertLess(out.stat().st_size,150000)
            with f.open(out) as doc:self.assertEqual(save_signature(doc,fresh=True),expected)
    def test_signed_fixture_is_read_only_and_copies_exact_bytes(self):
        # Synthetic signature dictionary for protection logic, not a valid crypto signature.
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);src=p/'signed.pdf';out=p/'copy.pdf'
            with f.open() as doc:
                doc.new_page();x=doc.get_new_xref();doc.update_object(x,'<< /Type /Sig /ByteRange [0 1 2 3] /Contents <ABCD> >>');doc.xref_set_key(doc.pdf_catalog(),'Perms',f'<< /DocMDP {x} 0 R >>');doc.save(src)
            original=src.read_bytes();pdf=PDF(src)
            self.assertTrue(pdf.signed_policy)
            with self.assertRaisesRegex(ValueError,'signature protected'):pdf.blank(0)
            pdf.save(src);pdf.save(out);self.assertEqual(src.read_bytes(),original);self.assertEqual(out.read_bytes(),original)
            pdf.doc[0].insert_text((20,20),'direct mutation')
            with self.assertRaises(ValueError):pdf.save(p/'unsafe.pdf')
            pdf.doc.close()
    def test_empty_signature_widget_not_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'unsigned.pdf'
            with f.open() as doc:
                pg=doc.new_page();w=f.Widget();w.field_type=f.PDF_WIDGET_TYPE_SIGNATURE;w.field_name='Sign here';w.rect=f.Rect(20,20,150,60);pg.add_widget(w);doc.save(src)
            pdf=PDF(src);self.assertFalse(pdf.signed_policy);pdf.blank(1);pdf.doc.close()

if __name__=='__main__':unittest.main()
