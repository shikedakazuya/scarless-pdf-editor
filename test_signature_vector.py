# SPDX-License-Identifier: AGPL-3.0-only
import unittest,tempfile
from pathlib import Path
from PIL import Image,ImageDraw
import pymupdf as f
from signature_vector import vectorize,ink_mask
from engine import PDF
from image_objects import add_object, template_vector, move_object,get_object
class SignatureTests(unittest.TestCase):
    def photo(self):
        im=Image.new('RGB',(300,160));im.putdata([(230+x//20,)*3 for y in range(160) for x in range(300)]);d=ImageDraw.Draw(im);d.ellipse((40,30,120,110),outline=(25,25,25),width=10);d.line([(120,80),(170,50),(240,100)],fill=(25,25,25),width=7);d.point((20,20),fill=(20,20,20));return im
    def test_trace_and_hole(self):
        svg=vectorize(self.photo());self.assertIn(b' Q ',svg);self.assertNotIn(b'<image',svg)
        with f.open(stream=svg,filetype='svg') as d:
            p=d[0].get_pixmap(alpha=True);self.assertEqual(p.pixel(42,42)[-1],0);self.assertGreater(p.pixel(42,7)[-1],200)
    def test_blank(self):
        with self.assertRaisesRegex(ValueError,'No ink'):vectorize(Image.new('RGB',(100,100),'white'))
    def test_vector_stamp(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'sig.svg';svg=vectorize(self.photo());path.write_bytes(svg);pdf=PDF();key=add_object(pdf,0,(50,50,250,150),path);page=pdf.doc[0];a=get_object(page,key);self.assertEqual(template_vector(pdf.doc[0],key),svg)
            pix=a.get_pixmap(alpha=True);self.assertTrue(any(pix.samples[3::4]));self.assertIn('/Form',pdf.doc.xref_object(int(pdf.doc.xref_get_key(a.xref,'AP/N')[1].split()[0])))
            move_object(pdf,0,key,(100,200,300,300));out=Path(td)/'out.pdf';pdf.save(out);pdf.doc.close()
            with f.open(out) as d:
                self.assertEqual(template_vector(d[0],key),svg);self.assertFalse(d.get_page_images(0));page=d[0];self.assertGreater(max(get_object(page,key).get_pixmap(alpha=True).samples[3::4]),200)
if __name__=='__main__':unittest.main()
