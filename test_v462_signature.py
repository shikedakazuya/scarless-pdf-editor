# SPDX-License-Identifier: AGPL-3.0-only
import unittest, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from signature_vector import (trace_elements,elements_svg,vectorize,is_vector_signature,orient_photo)
from image_objects import add_object,template_vector,list_objects
from engine import PDF
import pymupdf as f

class SignatureEditingTests(unittest.TestCase):
    def photo(self):
        im=Image.new('RGB',(220,120),'white');d=ImageDraw.Draw(im)
        d.ellipse((15,15,85,85),outline='black',width=10)
        d.line((165,12,165,94),fill='black',width=5)
        return im
    def test_independent_path_and_hole(self):
        items=trace_elements(self.photo());self.assertEqual(len(items),2)
        ring=next(e for e in items if len(e.contours)==2);mark=next(e for e in items if len(e.contours)==1)
        combined=elements_svg(items);self.assertEqual(combined.count(b'<path '),2)
        svg=elements_svg([ring]);self.assertEqual(svg.count(b'<path '),1);self.assertTrue(is_vector_signature(svg));self.assertTrue(is_vector_signature(combined))
        with f.open(stream=svg,filetype='svg') as doc:
            p=doc[0].get_pixmap(alpha=True);self.assertLess(p.width,90);self.assertEqual(p.pixel(p.width//2,p.height//2)[-1],0)
        with f.open(stream=elements_svg([mark]),filetype='svg') as doc:self.assertLess(doc[0].rect.width,20)
    def test_orientation_clockwise(self):
        im=Image.new('RGB',(30,20),'white');im.putpixel((0,0),(0,0,0))
        cw=orient_photo(im,90);self.assertEqual(cw.size,(20,30));self.assertEqual(cw.getpixel((19,0)),(0,0,0))
        self.assertEqual(orient_photo(im,-90).getpixel((0,29)),(0,0,0))
        self.assertEqual(orient_photo(im,90,True).getpixel((0,0)),(0,0,0))
        self.assertGreater(orient_photo(im,17).width,30);self.assertEqual(im.getpixel((0,0)),(0,0,0))
    def test_one_time_bytes_no_template(self):
        svg=vectorize(self.photo());pdf=PDF()
        key=add_object(pdf,0,(40,40,200,150),source_svg=svg)
        self.assertEqual(template_vector(pdf.doc[0],key),svg);self.assertEqual(len(list_objects(pdf.doc[0])),1)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'document.pdf';pdf.save(path)
            with f.open(path) as d:self.assertEqual(template_vector(d[0],key),svg);self.assertFalse(d.get_page_images(0))
        pdf.doc.close()
    def test_empty_selection(self):
        with self.assertRaisesRegex(ValueError,'No vector'):elements_svg([])
    def test_nested_island_separate(self):
        im=Image.new('RGB',(200,200),'white');d=ImageDraw.Draw(im);d.rectangle((10,10,190,190),outline='black',width=8);d.rectangle((80,80,120,120),fill='black')
        items=trace_elements(im,threshold=20);self.assertEqual(len(items),2);self.assertEqual(sorted(len(e.contours) for e in items),[1,2])
    def test_bad_inline_source(self):
        pdf=PDF()
        try:
            with self.assertRaisesRegex(ValueError,'Invalid vector'):add_object(pdf,0,(10,10,50,50),source_svg=b'<svg/>')
        finally:pdf.doc.close()

if __name__=='__main__':unittest.main()
