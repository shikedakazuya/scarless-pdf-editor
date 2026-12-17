# SPDX-License-Identifier: AGPL-3.0-only
import unittest
from PIL import Image, ImageDraw
from signature_vector import SignaturePhoto, vectorize
import mouse_controls as mc
from test_preferences import FakeSettings

class SignaturePhotoTests(unittest.TestCase):
    def setUp(self):
        self.image=Image.new('RGB',(400,200),'white');d=ImageDraw.Draw(self.image);d.rectangle((10,10,40,40),fill='red');d.line((150,80,240,110),fill='black',width=8)
    def test_crop_then_rotate_only_crop(self):
        p=SignaturePhoto(self.image);self.assertTrue(p.crop((.25,.25,.75,.75)));self.assertEqual(p.render().size,(200,100));p.angle=90;self.assertEqual(p.render().size,(100,200));self.assertNotIn((255,0,0),p.render().getdata());self.assertTrue(p.is_cropped)
    def test_rotation_non_cumulative(self):
        p=SignaturePhoto(self.image);p.crop((.25,.25,.75,.75));base=p.render().tobytes();p.angle=23.1;p.render();p.angle=-72.4;p.render();p.angle=0;self.assertEqual(p.render().tobytes(),base)
    def test_recrop_rotated(self):
        p=SignaturePhoto(self.image);p.angle=90;rot=p.render();p.crop((0,0,.5,.5));self.assertEqual(p.render().tobytes(),rot.crop((0,0,100,200)).tobytes());self.assertEqual(p.angle,0);p.reset();self.assertEqual(p.render().tobytes(),self.image.tobytes())
    def test_flip_preserves_crop(self):
        p=SignaturePhoto(self.image);p.crop((.25,.25,.75,.75));p.flipped=True;self.assertEqual(p.render().size,(200,100));self.assertNotIn((255,0,0),p.render().getdata());p.reset();self.assertFalse(p.flipped)
    def test_invalid_crop(self):
        p=SignaturePhoto(self.image);self.assertFalse(p.crop((.5,.5,.5,.5)));self.assertEqual(p.render().size,(400,200))
    def test_rotated_cropped_trace_is_vector(self):
        p=SignaturePhoto(self.image);p.crop((.25,.25,.75,.75));p.angle=30;svg=vectorize(p.render());self.assertIn(b'<path',svg);self.assertNotIn(b'<image',svg)
    def test_bindings(self):
        self.assertEqual(mc.binding(FakeSettings(),'signature_pan'),'middle:none');self.assertEqual(mc.binding(FakeSettings(),'signature_rotate'),'left:ctrl');self.assertNotIn('left:none',mc.options('signature_rotate'));self.assertEqual(mc.binding(FakeSettings({'mouse/signature_rotate':'left:alt'}),'signature_rotate'),'left:alt');self.assertIsNone(mc.conflicts(mc.DEFAULTS));self.assertEqual(mc.conflicts(dict(mc.DEFAULTS,signature_rotate='middle:none')),('signature_pan','signature_rotate'))

if __name__=='__main__':unittest.main()
