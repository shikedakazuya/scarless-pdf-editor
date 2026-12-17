# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
import pymupdf as f
from figure_copy import Figure,extract_svg,doi_candidates,compact_citation

class FigureCopyTests(unittest.TestCase):
    def setUp(self):
        self.d=f.open();p=self.d.new_page(width=400,height=300)
        p.insert_text((20,20),'doi:10.1234/Example.');p.draw_rect(f.Rect(100,100,200,150),color=(0,0,1),fill=(1,0,0));p.insert_text((120,120),'Figure')
        self.region=f.Rect(90,90,220,160)
    def tearDown(self):self.d.close()
    def figure(self):return Figure(extract_svg(self.d,0,self.region))
    def test_crop_vector_and_original(self):
        before=self.d[0].get_text();fig=self.figure();self.assertEqual((fig.width,fig.height),(130,70));self.assertEqual(fig.render().width,260)
        with f.open(stream=fig.pdf_bytes(),filetype='pdf') as pdf:
            self.assertEqual(pdf[0].rect,f.Rect(0,0,130,70));self.assertTrue(pdf[0].get_drawings());self.assertFalse(pdf[0].get_images())
        self.assertEqual(self.d[0].get_text(),before);self.assertEqual(self.d[0].rect,f.Rect(0,0,400,300))
    def test_delete_isolate_undo_annotation(self):
        fig=self.figure();orig=fig.render().samples;keys=[k for k,l in fig.objects() if l=='Text: Figure'];self.assertEqual(len(keys),1)
        self.assertNotEqual(fig.render(only=keys).samples,orig);fig.remove(keys);self.assertNotEqual(fig.render().samples,orig);self.assertFalse(any(l=='Text: Figure' for k,l in fig.objects()));fig.restore();self.assertEqual(fig.render().samples,orig)
        fig.add_text(10,45,'Label');self.assertTrue(any(l=='Text: Label' for k,l in fig.objects()));self.assertNotEqual(fig.render().samples,orig);fig.restore();self.assertEqual(fig.render().samples,orig)
    def test_rotation_and_crop_offset(self):
        p=self.d[0];p.set_cropbox(f.Rect(20,20,380,280));p.set_rotation(90)
        fig=Figure(extract_svg(self.d,0,f.Rect(70,70,200,140)));self.assertEqual((fig.width,fig.height),(70,130));self.assertEqual(p.rotation,90);self.assertEqual(p.cropbox,f.Rect(20,20,380,280))
    def test_doi_format(self):
        self.assertEqual(doi_candidates(self.d),['10.1234/Example']);m={'author':[{'family':'Smith'},{'family':'Lee'}],'short-container-title':['Nature'],'published':{'date-parts':[[2025,1,1]]},'volume':'12','page':'1–5'}
        self.assertEqual(compact_citation(m,'10.1234/Example'),'Smith et al., Nature (2025), 12, 1–5. doi:10.1234/Example')
    def test_raster_panel_remains_raster(self):
        p=self.d[0];pix=f.Pixmap(f.csRGB,f.IRect(0,0,10,10),False);pix.clear_with(170);p.insert_image(f.Rect(100,100,110,110),pixmap=pix)
        fig=self.figure();self.assertIn(b'<image',fig.svg())
        with f.open(stream=fig.pdf_bytes(),filetype='pdf') as pdf:self.assertTrue(pdf[0].get_images())

    def test_outside_pruned_and_vector_unchanged(self):
        svg=extract_svg(self.d,0,self.region);fig=Figure(svg)
        with f.open(stream=svg.encode(),filetype='svg') as raw:
            baseline=raw[0].get_pixmap(matrix=f.Matrix(2,2),alpha=True).samples
        self.assertEqual(fig.render().samples,baseline)
        self.assertFalse(any('doi:' in l for k,l in fig.objects()))
        self.assertNotIn(b'data-text="d"',fig.svg())
    def test_box_overlap_contained_keep_and_undo(self):
        fig=self.figure();orig=fig.render().samples
        key=next(k for k,l in fig.objects() if l=='Text: Figure');r=fig.bounds(key)
        left=(r[0]-1,r[1]-1,(r[0]+r[2])/2,r[3]+1)
        self.assertIn(key,fig.select_box(left));self.assertNotIn(key,fig.select_box(left,True))
        full=(r[0]-.1,r[1]-.1,r[2]+.1,r[3]+.1);self.assertIn(key,fig.select_box(full,True))
        self.assertEqual(fig.select_point((r[0]+r[2])/2,(r[1]+r[3])/2),[key])
        fig.keep([key]);self.assertEqual(fig.objects(),[(key,'Text: Figure')]);fig.restore();self.assertEqual(fig.render().samples,orig)
    def test_crop_trim_and_footer_do_not_resurface_content(self):
        fig=self.figure();before=fig.render().samples;w,h=fig.width,fig.height
        self.assertTrue(fig.trim(2));self.assertLess(fig.width,w);self.assertLess(fig.height,h)
        fig.restore();self.assertEqual(fig.render().samples,before)
        self.assertTrue(fig.crop((20,20,65,35),0));base=fig.render().samples
        clone=fig.clone();clone.add_footer('Source: Smith et al. (2025)',8,align='left')
        self.assertGreater(clone.height,fig.height);self.assertEqual(fig.render().samples,base)
        with f.open(stream=clone.pdf_bytes(),filetype='pdf') as pdf:
            self.assertFalse(pdf[0].get_images());self.assertTrue(pdf[0].get_drawings())
        clone.restore();self.assertEqual(clone.render().samples,base)
    def test_citation_template_and_annotations(self):
        from figure_copy import citation_fields,format_citation,CITATION_PRESETS
        m={'author':[{'family':'Ikeda','given':'Kazuya'},{'family':'Example','given':'A'}],'container-title':['Nature Methods'],'short-container-title':['Nat Methods'],'published':{'date-parts':[[2018]]}}
        fields=citation_fields(m,'10.1234/example','2a','1234')
        self.assertEqual(format_citation(CITATION_PRESETS['Presentation'],fields),'Ikeda et al., Nat Methods (2018), Fig. 2a')
        self.assertEqual(format_citation('{first_author_initials} / {pmid} / {unknown}',fields),'Ikeda K. / 1234 / {unknown}')
        fig=self.figure();original=fig.render().samples
        for kind in ('rectangle','ellipse','arrow'):fig.add_shape(kind,(5,8,15,18))
        self.assertNotEqual(fig.render().samples,original)
        for _ in range(3):fig.restore()
        self.assertEqual(fig.render().samples,original)
    def test_rotated_selection_and_clip(self):
        p=self.d[0];p.set_rotation(90);fig=self.figure()
        key=next(k for k,l in fig.objects() if l=='Text: Figure');r=fig.bounds(key)
        self.assertIn(key,fig.select_box(r,True));self.assertTrue(0<=r[0]<=r[2]<=fig.width);self.assertTrue(0<=r[1]<=r[3]<=fig.height)
    def test_panel_label_candidates(self):
        fig=self.figure();fig.add_text(5,15,'a');fig.add_text(5,30,'legend')
        self.assertEqual(len(fig.likely_panel_labels()),1)

    def test_edge_panel_label_and_containment_tolerance(self):
        p=self.d[0];p.insert_text((50,20),'b',fontsize=8);p.draw_rect(f.Rect(40,0,200,50),color=(1,0,0))
        fig=Figure(extract_svg(self.d,0,f.Rect(48,14,200,100)))
        key=next(k for k,l in fig.objects() if l=='Text: b');a,b,c,d=fig.bounds(key)
        self.assertEqual(fig.select_point((a+c)/2,(b+d)/2),[key])
        self.assertNotIn(key,fig.select_box((a+.1,b,c,d),True))
        self.assertIn(key,fig.select_box((a+.1,b,c,d),True,tolerance=.2))
        fig.remove([key]);self.assertFalse(any(l=='Text: b' for k,l in fig.objects()));fig.restore();self.assertIn((key,'Text: b'),fig.objects())

if __name__=='__main__':unittest.main()

class NativeEngineTests(unittest.TestCase):
    def test_native_export_and_edit(self):
        from figure_copy import figure_engine
        import pymupdf as f
        with f.open() as d:
            p=d.new_page(width=200,height=200);p.draw_rect(f.Rect(20,20,100,100),fill=(1,0,0));p.insert_text((30,50),'Native label')
            fig,mode,_=figure_engine(d,0,f.Rect(10,10,120,120),'native');self.assertEqual(mode,'native')
            with f.open(stream=fig.pdf_bytes(),filetype='pdf') as out:
                self.assertIn('Native label',out[0].get_text());self.assertTrue(out[0].get_drawings())
            fig.add_text(20,100,'Added');fig.crop((5,5,105,105));self.assertEqual(fig.render(1).width,100)
            fig.remove([fig.artwork]);fig.render(1);fig.restore();fig.render(1)
            raster,mode,_=figure_engine(d,0,f.Rect(10,10,120,120),'raster');self.assertEqual(mode,'raster');raster.render(1)

class NativeIndividualTests(unittest.TestCase):
    def test_native_text_and_vector_removal(self):
        from figure_copy import figure_engine
        with f.open() as d:
            p=d.new_page(width=200,height=200)
            p.draw_rect(f.Rect(10,10,80,80),fill=(1,0,0))
            p.draw_rect(f.Rect(110,110,150,150),fill=(0,1,0))
            p.insert_text((20,40),'Delete me');p.insert_text((20,65),'Keep me')
            fig,_,_=figure_engine(d,0,p.rect,'native');original=fig.render().samples
            key=next(k for k,l in fig.objects() if l=='Text: Delete me');fig.remove([key])
            with f.open(stream=fig.pdf_bytes(),filetype='pdf') as out:
                self.assertNotIn('Delete me',out[0].get_text());self.assertIn('Keep me',out[0].get_text());self.assertEqual(len(out[0].get_drawings()),2)
            fig.restore();self.assertEqual(fig.render().samples,original)
            key=next(k for k,l in fig.objects() if l=='Vector');fig.remove([key])
            with f.open(stream=fig.pdf_bytes(),filetype='pdf') as out:
                self.assertEqual(len(out[0].get_drawings()),1);self.assertIn('Delete me',out[0].get_text())
            fig.restore();self.assertEqual(fig.render().samples,original)
