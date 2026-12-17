# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile, unittest
from pathlib import Path
import pymupdf as f
from engine import PDF
from document_tabs import DocumentTab, same_path, smart_target
from text_layer import runs, flatten
from image_objects import add_object
from test_image_objects import SVG

class TabTests(unittest.TestCase):
    def setUp(self):self.a=PDF();self.b=PDF()
    def tearDown(self):self.a.doc.close();self.b.doc.close()
    def test_isolation(self):
        a,b=DocumentTab(self.a),DocumentTab(self.b);a.index=2;a.scale=2;a.fit=False;a.mode='direct';a.selection.add((0,0));a.layer_cache[0]='ocr';a.scroll=(50,100)
        self.a.blank(1);self.assertEqual(len(self.a.doc),2);self.assertEqual(len(self.b.doc),1);self.assertTrue(self.a.dirty);self.assertFalse(self.b.dirty);self.assertEqual(b.index,0);self.assertEqual(b.scale,1);self.assertTrue(b.fit);self.assertEqual(b.mode,'view');self.assertEqual(b.workspace,'view');self.assertEqual(b.read_layout,'continuous');self.assertFalse(b.selection);self.assertFalse(b.layer_cache);self.assertEqual(b.scroll,(0,0));self.assertFalse(self.b.history());self.assertTrue(self.a.history())
    def test_label_and_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'a.pdf';a=DocumentTab(self.a);self.assertEqual(a.label,'Untitled');self.a.blank(1);self.assertEqual(a.label,'Untitled *');self.a.save(p);self.assertEqual(a.label,'a.pdf');self.assertTrue(same_path(p,p.resolve()));self.assertFalse(same_path(p,Path(tmp)/'b.pdf'));self.assertFalse(same_path(None,p))
    def test_text_blank_ocr(self):
        p=self.a.doc[0];p.insert_text((50,80),'Hello');items=flatten(runs(p));pt=(items[0][2]['box'].tl+items[0][2]['box'].br)/2
        self.assertEqual(smart_target(p,items,pt),('edit',0));self.assertEqual(smart_target(p,items,f.Point(300,200)),('add',None));self.assertEqual(smart_target(p,items,pt,True),('blocked',None));self.assertEqual(smart_target(p,items,(-3,-3)),('blocked',None))
    def test_stamp_and_markup(self):
        p=self.a.doc[0];p.insert_text((50,80),'Hello');items=flatten(runs(p));pt=(items[0][2]['box'].tl+items[0][2]['box'].br)/2;p.add_highlight_annot(items[0][2]['box']);self.assertEqual(smart_target(p,items,pt),('edit',0))
        with tempfile.TemporaryDirectory() as tmp:
            s=Path(tmp)/'s.svg';s.write_text(SVG);add_object(self.a,0,f.Rect(40,150,140,200),s)
        p=self.a.doc[0];self.assertEqual(smart_target(p,items,(90,175)),('blocked',None))
    def test_native_image(self):
        p=self.a.doc[0];pix=f.Pixmap(f.csRGB,f.IRect(0,0,10,10),False);pix.clear_with(200);p.insert_image(f.Rect(20,200,120,300),pixmap=pix);self.assertEqual(smart_target(p,[],(50,250)),('blocked',None))

    def test_web_url_and_text(self):
        from document_tabs import web_url,page_web_links,web_link_at
        self.assertEqual(web_url('https://example.org/a.'),'https://example.org/a')
        self.assertEqual(web_url('https://example.org/a.',exact=True),'https://example.org/a.')
        self.assertEqual(web_url('www.example.org'),'https://www.example.org')
        self.assertIsNone(web_url('file:///tmp/test'));self.assertIsNone(web_url('javascript:alert(1)'))
        p=self.a.doc[0];p.insert_text((50,80),'https://example.org/plain')
        links=page_web_links(p);self.assertEqual(len(links),1);self.assertEqual(web_link_at(links,(links[0][0].tl+links[0][0].br)/2),'https://example.org/plain')
    def test_explicit_uri_priority_and_rotation(self):
        from document_tabs import page_web_links,web_link_at
        p=self.a.doc[0];p.insert_text((50,80),'https://example.org/plain');r=p.search_for('https://example.org/plain')[0]
        p.insert_link({'kind':f.LINK_URI,'from':r,'uri':'https://example.org/actual'})
        p=self.a.doc.reload_page(p);p.set_rotation(90);p=self.a.doc.reload_page(p)
        links=page_web_links(p);self.assertEqual(len(links),1);self.assertEqual(web_link_at(links,(r.tl+r.br)/2),'https://example.org/actual')
