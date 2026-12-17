# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile, unittest
from pathlib import Path
import pymupdf as f
from engine import PDF
from image_objects import add_object, move_object, delete_object, get_object, list_objects, preview, nudge_rect, add_shape, is_shape, template_png

SVG='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50"><rect x="10" y="10" width="80" height="30" fill="#ff0000"/></svg>'

class ImageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.folder=Path(self.tmp.name); self.path=self.folder/'sign.svg'; self.path.write_text(SVG); self.pdf=PDF()
    def tearDown(self):self.pdf.doc.close(); self.tmp.cleanup()
    def rect(self,key):
        page=self.pdf.doc[0]; return get_object(page,key).rect
    def assertRect(self,r,wanted):
        for a,b in zip(r,wanted):self.assertAlmostEqual(a,b,places=2)
    def pixel(self,x,y):return self.pdf.doc[0].get_pixmap().pixel(x,y)
    def test_svg_appearance_and_alpha(self):
        self.pdf.doc[0].draw_rect(f.Rect(0,0,300,300),color=None,fill=(0,0,1))
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path)
        self.assertRect(self.rect(key),(50,50,150,100)); self.assertEqual(self.pixel(55,55),(0,0,255)); self.assertEqual(self.pixel(100,75),(255,0,0)); self.assertEqual(preview(self.pdf.doc[0],key).n,4)
    def test_stamp_opacity_render_save_undo(self):
        from image_objects import set_object_opacity, object_opacity, template_vector
        self.pdf.doc[0].draw_rect(f.Rect(0,0,300,300),color=None,fill=(0,0,1))
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path,opacity=.5)
        r,g,b=self.pixel(100,75);self.assertTrue(120<=r<=135 and 120<=b<=135 and g==0)
        set_object_opacity(self.pdf,0,key,0);self.assertEqual(self.pixel(100,75),(0,0,255))
        self.pdf.history();self.assertEqual(object_opacity(self.pdf.doc[0],key),.5)
        out=self.folder/'opacity.pdf';self.pdf.save(out);self.pdf.doc.close();self.pdf=PDF(out)
        self.assertEqual(object_opacity(self.pdf.doc[0],key),.5)
        self.assertEqual(template_vector(self.pdf.doc[0],key),self.path.read_bytes())
        set_object_opacity(self.pdf,0,key,1);self.assertEqual(self.pixel(100,75),(255,0,0))
    def test_white_removal(self):
        from PIL import Image
        path=self.folder/'white.png';im=Image.new('RGB',(100,100),'white');im.paste('red',(25,25,75,75));im.save(path)
        self.pdf.doc[0].draw_rect(f.Rect(0,0,300,300),color=None,fill=(0,0,1))
        key=add_object(self.pdf,0,f.Rect(50,50,150,150),path,remove_white=True)
        self.assertEqual(self.pixel(55,55),(0,0,255));self.assertEqual(self.pixel(100,100),(255,0,0))

    def test_png_jpeg(self):
        with f.open(stream=SVG.encode(),filetype='svg') as doc:
            for suffix,alpha in [('png',True),('jpg',False)]:
                path=self.folder/('image.'+suffix); doc[0].get_pixmap(alpha=alpha).save(str(path)); key=add_object(self.pdf,0,f.Rect(50,50,150,150),path); self.assertRect(self.rect(key),(50,75,150,125)); self.assertGreater(self.pixel(100,100)[0],220);delete_object(self.pdf,0,key)
    def test_move_resize_and_save_reopen(self):
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path)
        move_object(self.pdf,0,key,f.Rect(100,150,300,250)); self.assertEqual(self.pixel(100,75),(255,255,255));self.assertEqual(self.pixel(200,200),(255,0,0))
        path=self.folder/'output.pdf'; self.pdf.save(path); self.pdf.doc.close();self.pdf=PDF(path)
        self.assertRect(self.rect(key),(100,150,300,250));move_object(self.pdf,0,key,f.Rect(50,50,150,100));self.assertEqual(self.pixel(100,75),(255,0,0));self.assertEqual(self.pixel(200,200),(255,255,255))
    def test_delete_undo_redo(self):
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path);move_object(self.pdf,0,key,f.Rect(100,100,200,150));self.pdf.history();self.assertRect(self.rect(key),(50,50,150,100));self.pdf.history(True);self.assertRect(self.rect(key),(100,100,200,150));delete_object(self.pdf,0,key);self.assertEqual(list_objects(self.pdf.doc[0]),[]);self.pdf.history();self.assertRect(self.rect(key),(100,100,200,150))
    def test_rotated_and_cropped_page(self):
        self.pdf.crop(0,f.Rect(20,30,500,700));self.pdf.rotate([0],90);key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path); self.assertRect(self.rect(key),(50,50,150,100)); p=self.pdf.doc[0]; pt=f.Point(100,75)*p.rotation_matrix; self.assertEqual(p.get_pixmap().pixel(int(pt.x),int(pt.y)),(255,0,0)); move_object(self.pdf,0,key,f.Rect(100,100,200,150));self.assertRect(self.rect(key),(100,100,200,150))
    def test_nudge_preserves_stamp_and_other_content(self):
        self.pdf.doc[0].insert_text((30,30),'Keep this text')
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path)
        other=add_object(self.pdf,0,f.Rect(200,200,300,250),self.path)
        old=self.rect(key);page=self.pdf.doc[0];new=nudge_rect(page,old,1,5)
        move_object(self.pdf,0,key,new);self.assertRect(self.rect(key),(51,55,151,105));self.assertRect(self.rect(other),(200,200,300,250));self.assertIn('Keep this text',self.pdf.doc[0].get_text());self.pdf.history();self.assertRect(self.rect(key),old)
    def test_nudge_rotated_and_clamped(self):
        self.pdf.rotate([0],90);page=self.pdf.doc[0];r=f.Rect(50,50,150,100);v=r*page.rotation_matrix
        n=nudge_rect(page,r,5,-1)*page.rotation_matrix;self.assertRect(n,v+(5,-1,5,-1))
        n=nudge_rect(page,r,-10000,10000)*page.rotation_matrix;self.assertAlmostEqual(n.x0,page.rect.x0);self.assertAlmostEqual(n.y1,page.rect.y1);self.assertAlmostEqual(n.width,v.width);self.assertAlmostEqual(n.height,v.height)
    def test_invalid_move_rolls_back(self):
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path)
        with self.assertRaises(ValueError):move_object(self.pdf,0,key,f.Rect(-10,50,150,100))
        self.assertRect(self.rect(key),(50,50,150,100))
    def test_redact_removes_intersecting_object(self):
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path); self.pdf.redact(0,f.Rect(90,65,110,85)); self.assertEqual(list_objects(self.pdf.doc[0]),[]);self.assertEqual(self.pixel(100,75),(0,0,0));self.pdf.history();self.assertRect(self.rect(key),(50,50,150,100))
    def test_extract_and_reorder(self):
        key=add_object(self.pdf,0,f.Rect(50,50,150,100),self.path);self.pdf.blank(0);self.pdf.reorder([1,0]);self.assertRect(self.rect(key),(50,50,150,100));out=self.folder/'extract.pdf';self.pdf.extract([0],out)
        with f.open(out) as d:self.assertEqual(list_objects(d[0])[0][0],key); self.assertEqual(d[0].get_pixmap().pixel(100,75),(255,0,0))

    def test_filled_shapes_move_resize_save_undo(self):
        page=self.pdf.doc[0];page.draw_rect(f.Rect(0,0,400,400),color=None,fill=(0,0,1));page.insert_text((30,30),'Keep original text')
        key=add_shape(self.pdf,0,(50,50,150,100),'rectangle',fill=(1,1,1),stroke=None)
        self.assertRect(self.rect(key),(50,50,150,100));self.assertEqual(self.pixel(100,75),(255,255,255))
        ellipse=add_shape(self.pdf,0,(180,100,280,200),'ellipse',fill=(1,0,0),stroke=None,opacity=.5)
        self.assertEqual(self.pixel(181,101),(0,0,255));self.assertGreater(self.pixel(230,150)[0],100)
        move_object(self.pdf,0,key,(80,250,250,290));self.assertRect(self.rect(key),(80,250,250,290));self.assertEqual(self.pixel(100,75),(0,0,255));self.assertEqual(self.pixel(150,270),(255,255,255))
        path=self.folder/'shapes.pdf';self.pdf.save(path);self.pdf.doc.close();self.pdf=PDF(path);self.assertRect(self.rect(key),(80,250,250,290));self.assertIn('Keep original text',self.pdf.doc[0].get_text())
        page=self.pdf.doc[0];self.assertTrue(is_shape(get_object(page,ellipse)));self.assertAlmostEqual(get_object(page,ellipse).opacity,.5)
        delete_object(self.pdf,0,key);self.assertEqual(self.pixel(150,270),(0,0,255));self.pdf.history();self.assertEqual(self.pixel(150,270),(255,255,255))
    def test_shape_outline_and_rotated_nudge(self):
        self.pdf.rotate([0],90);key=add_shape(self.pdf,0,(50,50,150,100),'ellipse',fill=None,stroke=(1,0,0),width=5)
        page=self.pdf.doc[0];a=get_object(page,key);self.assertEqual(a.colors['fill'],[]);self.assertEqual(a.border['width'],5);r=a.rect;new=nudge_rect(page,r,1,0)
        move_object(self.pdf,0,key,new);self.assertRect(self.rect(key),new)
        self.assertAlmostEqual(self.rect(key).width,r.width);self.assertAlmostEqual(self.rect(key).height,r.height)

    def test_save_reuse_signature_original_image_and_alpha(self):
        from image_objects import image_data
        raster=self.folder/'signature.png';raster.write_bytes(image_data(self.path)[0])
        key=add_object(self.pdf,0,(50,50,150,100),raster)
        out=self.folder/'signed.pdf';self.pdf.save(out)
        # Source file is gone: recovery is from the image embedded in the PDF.
        self.path.unlink()
        with f.open(out) as doc:
            data=template_png(doc[0],key)
        recovered=f.Pixmap(data);self.assertTrue(recovered.alpha)
        self.assertEqual((recovered.width,recovered.height),(1800,900))
        self.assertEqual(recovered.pixel(0,0)[-1],0)
        self.assertEqual(recovered.pixel(900,450),(255,0,0,255))
        reuse=self.folder/'Saved Signature.png';reuse.write_bytes(data)
        self.pdf.blank(1);key2=add_object(self.pdf,1,(100,200,300,300),reuse)
        self.assertEqual(f.Pixmap(template_png(self.pdf.doc[1],key2)).samples,recovered.samples)
        self.assertIn(key2,[k for k,r,n in list_objects(self.pdf.doc[1])])

    def test_shape_cannot_be_saved_as_signature(self):
        key=add_shape(self.pdf,0,(50,50,150,100),'rectangle')
        with self.assertRaisesRegex(ValueError,'not a shape'):template_png(self.pdf.doc[0],key)

if __name__=='__main__':unittest.main()
