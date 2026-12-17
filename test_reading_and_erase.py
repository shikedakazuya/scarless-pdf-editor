# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
import pymupdf as f
from engine import PDF
from reading_layout import page_rows,fit_scale
from text_layer import runs,flatten,selection_quads,markup,annotation_at,erase_annotation,MARKUPS
from layout_tools import move_text
from font_resolver import local_faces,editable_embedding,face_bytes

class ReadingTests(unittest.TestCase):
    def test_rows(self):
        self.assertEqual(page_rows(5,'spread'),[(0,1),(2,3),(4,)])
        self.assertEqual(page_rows(3,'continuous'),[(0,),(1,),(2,)])
    def test_fit(self):
        self.assertAlmostEqual(fit_scale([(500,700)]*3,'spread',1036),1)
        self.assertAlmostEqual(fit_scale([(500,700)]*3,'continuous',524),1)
        self.assertEqual(fit_scale([],'spread',600),1)
    def test_tab_layout(self):
        from document_tabs import DocumentTab
        p=PDF();a=DocumentTab(p);b=DocumentTab(p);a.read_layout='spread';self.assertEqual(b.read_layout,'continuous');p.doc.close()

class EraseTests(unittest.TestCase):
    def test_all_markups_undo(self):
        for kind in MARKUPS:
            with self.subTest(kind=kind):
                p=PDF();p.doc[0].insert_text((40,100),'Annotation sample');layer=runs(p.doc[0]);q=selection_quads(layer,flatten(layer));markup(p,0,q,kind,(1,0,0),.6,1)
                page=p.doc[0];a=next(page.annots());pt=(a.rect.tl+a.rect.br)/2;self.assertEqual(annotation_at(page,pt),a.xref);erase_annotation(p,0,a.xref);self.assertEqual(list(p.doc[0].annots()),[]);self.assertIn('Annotation sample',p.doc[0].get_text());self.assertTrue(p.history());self.assertEqual(len(list(p.doc[0].annots())),1);p.doc.close()
    def test_non_markup_not_hit(self):
        p=PDF();page=p.doc[0];a=page.add_stamp_annot(f.Rect(30,50,140,100));self.assertIsNone(annotation_at(page,(80,70)));self.assertRaises(ValueError,erase_annotation,p,0,a.xref);p.doc.close()

class NativeMoveTests(unittest.TestCase):
    def test_preserve_font_and_spacing(self):
        p=PDF();page=p.doc[0];page.insert_text((50,80),'Original serif',fontname='tiro',fontsize=13,color=(.1,.2,.3));page.insert_text((50,180),'Other text',fontname='helv');r=runs(page)[0];old=[(c['c'],c['origin'].x-r['origin'].x,c['box'].width) for c in r['chars']];move_text(p,0,r,dx=35,dy=20);new=runs(p.doc[0])[0];self.assertEqual(r['font'],new['font']);self.assertEqual(r['size'],new['size']);self.assertEqual(r['color'],new['color']);self.assertEqual([x[0] for x in old],[c['c'] for c in new['chars']]);
        for a,c in zip(old,new['chars']):self.assertAlmostEqual(a[1],c['origin'].x-new['origin'].x,places=3);self.assertAlmostEqual(a[2],c['box'].width,places=3)
        self.assertEqual(runs(p.doc[0])[1]['origin'],f.Point(50,180));p.doc.close()
    def test_embedded_font(self):
        # Generate a deterministic, original TrueType fixture in memory. Do not
        # select an arbitrary installed font (which may lack Latin glyphs).
        from fontTools.fontBuilder import FontBuilder
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        from io import BytesIO
        text='Original font'; codes=sorted(set(map(ord,text)))
        names={c:'uni%04X'%c for c in codes}; order=['.notdef',*names.values()]
        fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(order);fb.setupCharacterMap(names)
        glyphs={};metrics={}
        for i,name in enumerate(order):
            pen=TTGlyphPen(None)
            if name!=names[32]:
                pen.moveTo((40,0));pen.lineTo((390,0));pen.lineTo((390,700));pen.lineTo((40,700));pen.closePath()
            glyphs[name]=pen.glyph();metrics[name]=(795 if i%2 else 455,40 if name!=names[32] else 0)
        fb.setupGlyf(glyphs);fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=800,descent=-200)
        fb.setupNameTable({'familyName':'Bayspair Test Fixture','styleName':'Regular','uniqueFontIdentifier':'BayspairTestFixture-Regular','fullName':'Bayspair Test Fixture Regular','psName':'BayspairTestFixture-Regular'});fb.setupOS2(sTypoAscender=800,sTypoDescender=-200,usWinAscent=800,usWinDescent=200,fsType=0);fb.setupPost();buf=BytesIO();fb.save(buf)
        p=PDF()
        try:
            page=p.doc[0];page.insert_font(fontname='CustomFont',fontbuffer=buf.getvalue());page.insert_text((50,80),text,fontname='CustomFont');page.insert_text((50,180),'Other text');r=runs(page)[0];fonts=page.get_fonts();move_text(p,0,r,dx=30,dy=30);new=runs(p.doc[0]);self.assertEqual(p.doc[0].get_fonts(),fonts);self.assertEqual(new[0]['font'],r['font']);self.assertEqual(''.join(c['c'] for c in new[0]['chars']),text);self.assertAlmostEqual(new[0]['origin'].x,80,places=3);self.assertAlmostEqual(new[0]['origin'].y,110,places=3);self.assertEqual(new[1]['origin'],f.Point(50,180));self.assertTrue(p.history());self.assertEqual(runs(p.doc[0])[0]['origin'],r['origin'])
        finally:p.doc.close()
    def test_geometry_rounding_boundary(self):
        from native_move import _same_moved_glyphs
        from collections import Counter
        base=('A','Fixture',0,0,255,11.)
        def glyph(x,font='Fixture'):return Counter({(base[0],font,*base[2:],x,110.,8.745,12.):1})
        self.assertTrue(_same_moved_glyphs(glyph(142.974999),glyph(142.975001)))
        self.assertFalse(_same_moved_glyphs(glyph(142.975),glyph(142.985)))
        self.assertFalse(_same_moved_glyphs(glyph(142.975),glyph(142.975,'Other')))
        self.assertFalse(_same_moved_glyphs(glyph(142.975),Counter()))
    def test_two_text_matrices(self):
        p=PDF();page=p.doc[0];page.insert_font(fontname='helv');xref=p.doc.get_new_xref();p.doc.update_object(xref,'<<>>');p.doc.update_stream(xref,b'BT /helv 12 Tf 1 0 0 1 50 750 Tm (First) Tj 1 0 0 1 50 700 Tm (Second) Tj ET');page.set_contents(xref);r=runs(page);move_text(p,0,r[0],dx=20,dy=20);new=runs(p.doc[0]);self.assertEqual(new[0]['origin'],r[0]['origin']+f.Point(20,20));self.assertEqual(new[1]['origin'],r[1]['origin']);p.doc.close()
    def test_partial_word_in_same_show(self):
        from selection_tools import movable_run
        p=PDF();page=p.doc[0];page.insert_text((50,100),'Alpha beta gamma',fontname='tiro',fontsize=13,color=(.1,.2,.3));rr=runs(page);r=movable_run(rr,flatten(rr)[6:10]);old=rr[0];fonts=page.get_fonts();move_text(p,0,r,dx=35,dy=30);new=runs(p.doc[0]);self.assertEqual(p.doc[0].get_fonts(),fonts)
        moved=next(v for v in new if ''.join(c['c'] for c in v['chars'])=='beta');self.assertEqual(moved['font'],old['font']);self.assertEqual(moved['color'],old['color']);self.assertAlmostEqual(moved['origin'].x,r['origin'].x+35,places=3);self.assertAlmostEqual(moved['origin'].y,r['origin'].y+30,places=3)
        unmoved=[c for v in new for c in v['chars'] if abs(c['origin'].y-old['origin'].y)<.01 and not c.get('synthetic')];self.assertEqual([(c['c'],c['origin']) for c in unmoved],[(c['c'],c['origin']) for c in old['chars'][:6]+old['chars'][10:]]);self.assertTrue(p.history());self.assertIn('Alpha beta gamma',p.doc[0].get_text());p.doc.close()
    def test_partial_kerning_array(self):
        from selection_tools import movable_run
        p=PDF();page=p.doc[0];page.insert_font(fontname='tiro');x=p.doc.get_new_xref();p.doc.update_object(x,'<<>>');p.doc.update_stream(x,b'BT /tiro 12 Tf 1 0 0 1 50 700 Tm [(Alpha ) -20 (beta) 30 ( gamma)] TJ ET');page.set_contents(x);rr=runs(page);r=movable_run(rr,flatten(rr)[6:10]);move_text(p,0,r,dx=5,dy=12);m=next(v for v in runs(p.doc[0]) if ''.join(c['c'] for c in v['chars'])=='beta');self.assertAlmostEqual(m['origin'].y,r['origin'].y+12,places=3);self.assertEqual(m['font'],r['font']);p.doc.close()
    def test_partial_cid_font(self):
        from selection_tools import movable_run
        p=PDF();page=p.doc[0];page.insert_text((40,100),'\u65e5\u672c\u8a9e\u306e\u6587\u5b57\u79fb\u52d5\u30c6\u30b9\u30c8',fontname='japan',fontsize=12);rr=runs(page);r=movable_run(rr,flatten(rr)[:3]);move_text(p,0,r,dx=5,dy=12);m=next(v for v in runs(p.doc[0]) if ''.join(c['c'] for c in v['chars'])=='\u65e5\u672c\u8a9e');self.assertEqual(m['font'],r['font']);self.assertAlmostEqual(m['origin'].y,r['origin'].y+12,places=3);p.doc.close()
    def test_form_rejected_without_change(self):
        p=PDF();other=f.open();other.new_page().insert_text((40,80),'In a form');p.doc[0].show_pdf_page(p.doc[0].rect,other,0);r=runs(p.doc[0])[0];old=p.doc[0].get_text();self.assertRaises(ValueError,move_text,p,0,r,dx=25,dy=25);self.assertEqual(p.doc[0].get_text(),old);self.assertFalse(p.dirty);other.close();p.doc.close()

class SymbolTests(unittest.TestCase):
    def test_circle_geometry_and_multiline(self):
        from text_layer import circle_rects
        qs=[f.Rect(30,40,50,52).quad,f.Rect(51,40,85,52).quad,f.Rect(30,70,60,82).quad]
        rr=circle_rects(qs);self.assertEqual(len(rr),2);self.assertTrue(rr[0].contains(f.Rect(30,40,85,52)))
        p=PDF();markup(p,0,qs,'circle',(1,0,0),.8,1.5);self.assertEqual(len(list(p.doc[0].annots())),2);self.assertTrue(p.history());self.assertFalse(list(p.doc[0].annots()));p.doc.close()
    def test_checkmark_save_erase_and_undo(self):
        from text_layer import checkmark
        import tempfile
        from pathlib import Path
        p=PDF();p.doc[0].insert_text((30,80),'Keep this text');p.doc[0].set_rotation(90);checkmark(p,0,(120,100),(0,.4,.8),.8,1.5,14)
        page=p.doc[0];a=next(page.annots());self.assertEqual(a.info['subject'],'Check mark');self.assertEqual(a.type[1],'Ink');pts=[f.Point(v)*page.rotation_matrix for v in a.vertices[0]];self.assertGreater(pts[1].y,pts[0].y);self.assertLess(pts[2].y,pts[1].y)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'check.pdf';p.save(path);q=PDF(path);page=q.doc[0];a=next(page.annots());self.assertEqual(annotation_at(page,(a.rect.tl+a.rect.br)/2),a.xref);erase_annotation(q,0,a.xref);self.assertIn('Keep this text',q.doc[0].get_text());self.assertTrue(q.history());self.assertEqual(len(list(q.doc[0].annots())),1);q.doc.close()
        p.doc.close()
