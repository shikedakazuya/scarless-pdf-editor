# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest, tempfile, os
from pathlib import Path
import pymupdf as f
from engine import PDF
from text_layer import *

class TextTests(unittest.TestCase):
    def setUp(self):
        self.p=PDF(); page=self.p.doc[0]; page.insert_text((50,80),'ABC DEF GHI',fontsize=12); page.draw_rect(f.Rect(40,60,300,100),color=(0,0,0)); page.insert_text((50,130),'日本語テスト',fontname='japan',fontsize=12)
    def tearDown(self):self.p.doc.close()
    def test_select_and_copy(self):
        r=runs(self.p.doc[0]); it=flatten(r); self.assertEqual(selection_text(r,it[:3]),'ABC'); self.assertEqual(hit(it,(it[1][2]['box'].tl+it[1][2]['box'].br)/2),1); self.assertEqual(len(selection_quads(r,it[:3])),1)
        self.p.doc[0].set_rotation(90); page=self.p.doc[0]; rr=runs(page); point=rr[0]['chars'][0]['box'].tl; self.assertLess(abs(point*page.rotation_matrix*page.derotation_matrix-point),.001)
    def test_all_markup_save_and_delete(self):
        r=runs(self.p.doc[0]); q=selection_quads(r,flatten(r)[:3]);
        for kind in MARKUPS:markup(self.p,0,q,kind,(1,0,0),.7,1.2)
        with tempfile.TemporaryDirectory() as tmp:
            self.p.save(Path(tmp)/'test.pdf'); d=f.open(Path(tmp)/'test.pdf'); page=d[0]; a=list(page.annots()); self.assertEqual(len(a),len(MARKUPS)); self.assertEqual(a[3].type[1],'Ink'); self.assertEqual(len(a[3].vertices),2); d.close()
        xref=list(self.p.doc[0].annots())[3].xref; update_annotation(self.p,0,xref,(0,0,1),.5,2); page=self.p.doc[0]; a=page.load_annot(xref); self.assertAlmostEqual(a.opacity,.5); self.assertEqual(a.border['width'],2); update_annotation(self.p,0,xref,(0,0,0),1,delete=True); self.assertEqual(len(list(self.p.doc[0].annots())),len(MARKUPS)-1); self.assertTrue(self.p.history()); self.assertEqual(len(list(self.p.doc[0].annots())),len(MARKUPS))
    def test_native_edit_partial(self):
        page=self.p.doc[0]; r=runs(page)[0]; original_drawings=len(page.get_drawings()); direct_edit(self.p,0,r,r['chars'][:3],'XYZ'); page=self.p.doc[0]; self.assertNotIn('ABC',page.get_text()); self.assertIn('XYZ',page.get_text()); self.assertIn('DEF GHI',page.get_text()); self.assertEqual(len(page.get_drawings()),original_drawings); self.assertTrue(self.p.history()); self.assertIn('ABC DEF GHI',self.p.doc[0].get_text())
    def test_japanese_edit(self):
        r=runs(self.p.doc[0])[1]; direct_edit(self.p,0,r,r['chars'],'日本語更新'); self.assertIn('日本語更新',self.p.doc[0].get_text()); self.assertNotIn('日本語テスト',self.p.doc[0].get_text())
    def test_mincho_and_fullwidth_space(self):
        self.p.doc.close(); self.p=PDF(); page=self.p.doc[0]; original='拝啓\u3000貴社ますますご清栄のこととお慶び申しあげます。'; new=original.replace('ます。','ません。'); page.insert_text((30,250),original,fontname='japan-s',fontsize=11)
        r=next(r for r in runs(page) if ''.join(c['c'] for c in r['chars'])==original)
        prefix=original.index('す。'); origin=[tuple(c['origin']) for c in r['chars'][:prefix]]
        clip=f.Rect(30,235,30+11*prefix-.2,255); before=page.get_pixmap(matrix=f.Matrix(2,2),clip=clip).samples
        result=direct_edit(self.p,0,r,r['chars'],new);page=self.p.doc[0]
        self.assertIn('Mincho',result);self.assertIn(new,page.get_text());self.assertNotIn(original,page.get_text())
        self.assertEqual(before,page.get_pixmap(matrix=f.Matrix(2,2),clip=clip).samples)
        self.assertEqual([tuple(c['origin']) for r in runs(page) for c in r['chars'] if abs(c['origin'].y-250)<.1][:prefix],origin)
    def test_base14_repeated_edit_is_independent_of_host_fonts(self):
        from unittest.mock import patch
        p=PDF()
        try:
            p.blank(1);p.doc[1].insert_text((80,300),'Inline regression',fontsize=16)
            with patch('text_layer.resolve_local',side_effect=AssertionError('Standard font must not resolve through host fonts')):
                for layout in ('continuous','spread'):
                    r=runs(p.doc[1])[0];direct_edit(p,1,r,r['chars'],'Revised '+layout)
                    self.assertEqual(p.doc[1].get_text().strip(),'Revised '+layout)
                    self.assertEqual({r['font'] for r in runs(p.doc[1])},{'Helvetica'})
            self.assertEqual(p.doc[0].get_text(),'')
        finally:p.doc.close()
    def test_repeated_edit_with_intervening_added_text(self):
        # Reproduce v0.4.31 Windows smoke failure without Qt.
        from inline_text import add_inline_text
        from added_text import groups, move
        p=PDF()
        try:
            p.blank(1);p.doc[1].insert_text((80,300),'Inline regression',fontsize=16)
            r=runs(p.doc[1])[0];direct_edit(p,1,r,r['chars'],'Revised continuous')
            add_inline_text(p,1,f.Point(90,350),'New note continuous',16,(0,0,0),background=(1,1,1))
            key,rect=groups(p.doc[1])[0];r=runs(p.doc[1])[0]
            prefix=[tuple(c['origin']) for c in r['chars'][:8]]
            direct_edit(p,1,r,r['chars'],'Revised spread')
            self.assertEqual(p.doc[1].get_text().splitlines(),['Revised spread','New note continuous'])
            self.assertEqual({r['font'] for r in runs(p.doc[1])},{'Helvetica'})
            self.assertEqual([tuple(c['origin']) for c in runs(p.doc[1])[0]['chars'][:8]],prefix)
            self.assertEqual(groups(p.doc[1]),[(key,rect)])
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'regression.pdf';p.save(path);q=PDF(path)
                try:
                    self.assertEqual(q.doc[1].get_text().splitlines(),['Revised spread','New note continuous'])
                    self.assertEqual(groups(q.doc[1]),[(key,rect)])
                    move(q,1,key,(10,0));self.assertAlmostEqual(groups(q.doc[1])[0][1].x0,rect.x0+10)
                    self.assertIn('Revised spread',q.doc[1].get_text());self.assertTrue(q.history())
                    self.assertEqual(groups(q.doc[1]),[(key,rect)])
                finally:q.doc.close()
            self.assertTrue(p.history());self.assertIn('Revised continuous',p.doc[1].get_text())
            self.assertEqual(groups(p.doc[1]),[(key,rect)])
        finally:p.doc.close()
    def test_repeated_edit_with_unowned_intervening_text(self):
        p=PDF()
        try:
            p.doc[0].insert_text((80,300),'Revised continuous',fontsize=16)
            p.doc[0].insert_text((90,350),'Other ordinary PDF text',fontsize=16)
            r=runs(p.doc[0])[0];direct_edit(p,0,r,r['chars'],'Revised spread')
            self.assertIn('Revised spread',p.doc[0].get_text())
            self.assertIn('Other ordinary PDF text',p.doc[0].get_text())
            self.assertNotIn('continuous',p.doc[0].get_text())
        finally:p.doc.close()
    def test_font_style_fallback(self):
        self.assertEqual(font_for('明朝',0,'MS-PMincho'),'japan-s');self.assertEqual(font_for('明朝',0,'游明朝'),'japan-s');self.assertEqual(font_for('ゴシック',4,'MS-Gothic'),'japan')
    def test_fullwidth_space_on_whole_run_rewrite(self):
        self.p.doc.close();self.p=PDF();page=self.p.doc[0];page.insert_text((30,200),'拝啓\u3000貴社',fontname='japan-s',fontsize=12)
        r=next(r for r in runs(page) if r['font']=='Mincho');direct_edit(self.p,0,r,r['chars'],'前略\u3000貴社',preserve=False)
        r=next(r for r in runs(self.p.doc[0]) if r['font']=='Mincho');self.assertEqual(''.join(c['c'] for c in r['chars']),'前略\u3000貴社');self.assertAlmostEqual(r['chars'][3]['origin'].x-r['chars'][2]['origin'].x,12,places=2)
    def test_local_font_collection_and_unicode(self):
        from font_resolver import local_faces,face_bytes
        face=next((v for v in local_faces() if v.label=='Noto Serif CJK JP'),None)
        if face is None:self.skipTest('No Noto Serif CJK JP installed on this machine')
        r=runs(self.p.doc[0])[0];direct_edit(self.p,0,r,r['chars'],'更新\u3000明朝',fontfile=face.path,font_index=face.index)
        self.assertIn('更新\u3000明朝',self.p.doc[0].get_text());self.assertLess(len(self.p.doc.tobytes(deflate=True)),500000)
    def test_middle_deletion_original_pdf_codes(self):
        # No host font dependency, no regenerated characters or font resource.
        original='氏名様｜連絡先　2026年12月16日'
        wanted=original.replace('様','')
        p=PDF()
        try:
            page=p.doc[0];page.insert_text((40,80),original,fontname='japan',fontsize=12)
            page.insert_text((40,120),'Unrelated text',fontsize=11)
            r=runs(page)[0];fonts=page.get_fonts();prior=page.get_pixmap(matrix=f.Matrix(2,2)).samples
            from unittest.mock import patch
            with patch('text_layer.choose_replacement_font',side_effect=AssertionError('Must preserve original codes')):
                self.assertIn('native deletion',direct_edit(p,0,r,r['chars'],wanted))
            page=p.doc[0];self.assertEqual(page.get_text().splitlines(),[wanted,'Unrelated text'])
            self.assertEqual(page.get_fonts(),fonts)
            with tempfile.TemporaryDirectory() as tmp:
                file=Path(tmp)/'result.pdf';p.save(file)
                with f.open(file) as d:
                    self.assertEqual(d[0].get_text(),page.get_text())
                    self.assertEqual(d[0].get_pixmap().samples,page.get_pixmap().samples)
            self.assertTrue(p.history());self.assertEqual(p.doc[0].get_pixmap(matrix=f.Matrix(2,2)).samples,prior)
        finally:p.doc.close()
    def test_cid_cff_subsetting_preserves_glyph_ids_and_rendering(self):
        from font_resolver import local_faces,face_bytes,subset_buffer
        from fontTools.ttLib import TTFont
        from io import BytesIO
        face=next((v for v in local_faces() if v.label=='Noto Sans CJK JP'),None)
        if face is None:self.skipTest('No CID-keyed Noto Sans CJK JP installed')
        data=face_bytes(face)
        with TTFont(BytesIO(data)) as font:
            if 'CFF ' not in font or not getattr(font['CFF '].cff.topDictIndex[0],'ROS',None):self.skipTest('Not a CID CFF font')
        text='氏名様｜連絡先　2026年12月16日'
        # Independent fixture: keep CID positions while limiting the initial
        # cmap to the source text (avoids duplicate Unicode aliases in Noto).
        from fontTools import subset
        with TTFont(BytesIO(data)) as font:
            options=subset.Options();options.retain_gids=True
            sub=subset.Subsetter(options=options);sub.populate(text=text);sub.subset(font)
            out=BytesIO();font.save(out);data=out.getvalue()
        with f.open() as ref:
            page=ref.new_page();page.insert_font(fontname='demo',fontbuffer=data);page.insert_text((40,80),text,fontname='demo',fontsize=12)
            embedded=ref.extract_font(page.get_fonts()[0][0])[3]
            reduced=subset_buffer(embedded,text)
            a,b=f.Font(fontbuffer=embedded),f.Font(fontbuffer=reduced)
            self.assertEqual([a.has_glyph(ord(c)) for c in text],[b.has_glyph(ord(c)) for c in text])
            with f.open() as compare:
                q=compare.new_page();q.insert_font(fontname='demo',fontbuffer=reduced);q.insert_text((40,80),text,fontname='demo',fontsize=12)
                self.assertEqual(q.get_text(),page.get_text())
                self.assertEqual(q.get_pixmap(matrix=f.Matrix(2,2)).samples,page.get_pixmap(matrix=f.Matrix(2,2)).samples)
            # Force the non-native replacement path too (the same font bug).
            with tempfile.TemporaryDirectory() as tmp:
                source=Path(tmp)/'source.pdf';ref.save(source);p=PDF(source)
                try:
                    r=runs(p.doc[0])[0];wanted=text.replace('様','')
                    direct_edit(p,0,r,r['chars'],wanted,preserve=False)
                    self.assertEqual(p.doc[0].get_text().strip(),wanted)
                    with f.open() as expected:
                        q=expected.new_page();q.insert_font(fontname='demo',fontbuffer=data);q.insert_text((40,80),wanted,fontname='demo',fontsize=12)
                        self.assertEqual(p.doc[0].get_pixmap(matrix=f.Matrix(2,2)).samples,q.get_pixmap(matrix=f.Matrix(2,2)).samples)
                finally:p.doc.close()
    def test_invalid_replacement_rolls_back(self):
        from unittest.mock import patch
        page=self.p.doc[0];r=runs(page)[0];before=page.get_pixmap().samples
        insert=f.Page.insert_text
        def corrupt(page,point,text,*args,**kwargs):
            return insert(page,point,'Q',*args,**kwargs)
        with patch.object(f.Page,'insert_text',corrupt):
            with self.assertRaisesRegex(ValueError,'Replacement text'):direct_edit(self.p,0,r,r['chars'][:3],'XYZ')
        self.assertEqual(self.p.doc[0].get_pixmap().samples,before)
        self.assertFalse(self.p.dirty)
    def test_invisible_text_requires_cover(self):
        p=self.p.doc[0]; p.insert_text((50,200),'HIDDEN',render_mode=3); r=next(r for r in runs(p) if ''.join(c['c'] for c in r['chars'])=='HIDDEN'); self.assertEqual(r['alpha'],0)
        with self.assertRaises(ValueError):direct_edit(self.p,0,r,r['chars'],'REPLACED')
        direct_edit(self.p,0,r,r['chars'],'REPLACED',cover=True); self.assertIn('REPLACED',self.p.doc[0].get_text()); self.assertNotIn('HIDDEN',self.p.doc[0].get_text())
    @unittest.skipUnless(tessdata_path(),'Tesseract language data unavailable')
    def test_ocr(self):
        with f.open() as d:
            page=d.new_page(width=300,height=150); page.insert_text((20,65),'OCR TEST 123',fontsize=24); pix=page.get_pixmap(matrix=f.Matrix(2,2));
            with f.open() as raster:
                rp=raster.new_page(width=300,height=150); rp.insert_image(rp.rect,pixmap=pix); self.assertFalse(runs(rp)); r=ocr_runs(rp,'eng'); self.assertIn('OCR TEST 123',selection_text(r,flatten(r)))
    def test_edit_rejects_unrelated_content_change(self):
        from unittest.mock import patch
        p=self.p;before=p.doc[0].get_pixmap().samples;r=runs(p.doc[0])[0]
        actual=f.Page.apply_redactions
        def corrupt(page,*args,**kwargs):
            result=actual(page,*args,**kwargs)
            page.insert_text((50,400),'Unexpected change');return result
        with patch.object(f.Page,'apply_redactions',corrupt):
            with self.assertRaisesRegex(ValueError,'unrelated'):direct_edit(p,0,r,r['chars'][:3],'XYZ')
        self.assertEqual(p.doc[0].get_pixmap().samples,before);self.assertFalse(p.dirty)
if __name__=='__main__':unittest.main(verbosity=2)
