# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
from smart_copy import clean_copy, review_copy

class SmartCopyTests(unittest.TestCase):
    def test_original(self):
        s='  A\u3000B\r\nC\nD  ';self.assertEqual(clean_copy(s),s)
    def test_join(self):
        self.assertEqual(clean_copy('ゲノム\n 編集\n技術','join'),'ゲノム編集技術')
    def test_space(self):
        self.assertEqual(clean_copy('one   two \r\n three\n four','space'),'one two three four')
    def test_english_wrap(self):
        self.assertEqual(clean_copy('The differen-\ntiation of human\n cells.','english'),'The differentiation of human cells.')
    def test_compounds(self):
        self.assertEqual(clean_copy('A cell-\ntype and well-\nknown method.','english'),'A cell-type and well-known method.')
    def test_soft_hyphen(self):
        self.assertEqual(clean_copy('expres\u00ad\nsion','english'),'expression')
    def test_japanese_gap(self):
        self.assertEqual(clean_copy('本 発 明 は 、\n細　胞　を 提 供 す る 。','japanese'),'本発明は、細胞を提供する。')
    def test_japanese_keeps_latin_and_numeric(self):
        self.assertEqual(clean_copy('遺 伝 子 BRCA1 と 10 mg/mL','japanese'),'遺伝子 BRCA1 と 10 mg/mL')
    def test_auto(self):
        self.assertEqual(clean_copy('遺 伝 子\n編 集\nThe differen-\ntiation of cells.','auto'),'遺伝子編集The differentiation of cells.')
    def test_nonwrapped_hyphen(self):
        self.assertEqual(clean_copy('two-step and A-123\nresults','english'),'two-step and A-123 results')

    def test_protein_review(self):
        out,items=review_copy('fusion pro-\ntein and cell-\ntype','english')
        self.assertEqual(out,'fusion protein and cell-type')
        self.assertEqual([out[c.start:c.end] for c in items],['protein','cell-type'])
        self.assertEqual([c.join for c in items],[True,False])
        out,items=review_copy('fusion pro-\ntein and cell-\ntype','english',{0:False,1:True})
        self.assertEqual(out,'fusion pro-tein and celltype');self.assertEqual([out[c.start:c.end] for c in items],['pro-tein','celltype'])
    def test_scientific_identifiers(self):
        out,items=review_copy('B2M–HLA-\nA*24 fusion pro-\ntein','english')
        self.assertEqual(out,'B2M–HLA-A*24 fusion protein');self.assertEqual(len(items),2)
    def test_soft_hyphen_no_review(self):
        self.assertEqual(review_copy('expres\u00ad\nsion','english'),('expression',[]))
    def test_review_offsets_unicode(self):
        out,items=review_copy('🧬 pro-\ntein\n細 胞 cell-\ntype','auto')
        self.assertEqual([out[c.start:c.end] for c in items],['protein','cell-type'])
    def test_original_mode_no_review(self):
        self.assertEqual(review_copy('pro-\ntein','original'),('pro-\ntein',[]))

class PatentCopyTests(unittest.TestCase):
    def test_missing_hyphens(self):
        source='pro\nduction and rejec\ntion, dis\nclosed, cer\ntain, hu\nman and universal\ndonor.'
        result, choices=review_copy(source,'english')
        self.assertEqual(result,'production and rejection, disclosed, certain, human and universal donor.')
        self.assertEqual(len(choices),5)
        for c in choices:self.assertEqual(result[c.start:c.end],c.joined)
        for decision,expected in [(False,'pro duction'),('hyphen','pro-duction'),('line','pro\nduction')]:
            self.assertEqual(review_copy('pro\nduction','english',{0:decision})[0],expected)
    def test_realistic_geometry(self):
        import pymupdf as f
        from text_layer import runs,flatten,copy_geometry,selection_paragraph_text
        from citation_copy import candidates
        with f.open() as d:
            p=d.new_page()
            for x,y,t in [(20,100,'Left column'),(300,100,'(57) Abstract: pro'),(300,112,'duction.'),(345,112,'The universal'),(415,112,'donor')]:p.insert_text((x,y),t,fontsize=10)
            r=runs(p);i=[v for v in flatten(r) if v[2]['box'].x0>=299];rr,ii=copy_geometry(r,i);raw=selection_paragraph_text(rr,ii)
            self.assertNotIn('Left',raw);self.assertIn('duction. The universal donor',raw);self.assertEqual(candidates(raw),[])

class PaperPolicyTests(unittest.TestCase):
    def test_policies(self):
        s='First line\u2028second line\u2029Third line with applica-\ntions.'
        self.assertEqual(clean_copy(s,'english'),'First line\nsecond line\n\nThird line with applications.')
        self.assertEqual(clean_copy(s,'english_aggressive'),'First line second line\n\nThird line with applications.')
        self.assertEqual(clean_copy(s,'english_single'),'First line second line Third line with applications.')
    def test_manual_override_single(self):
        from smart_copy import mode_boundaries,apply_break_choices
        s=mode_boundaries('A\u2029B','english_single')
        self.assertEqual(review_copy(apply_break_choices(s,{1:'\u2028'}),'english_single',prepared=True)[0],'A\nB')
    def test_auto_short_lines(self):
        import pymupdf as f
        from text_layer import runs,flatten,copy_geometry,selection_paragraph_text
        with f.open() as d:
            p=d.new_page()
            for y,t in [(100,'A much longer line establishes the column width'),(112,'stem cells'),(124,'(hPSCs) represent a goal for applica-'),(136,'tions.'),(160,'Next paragraph.')]:p.insert_text((50,y),t,fontsize=10)
            r=runs(p);rr,ii=copy_geometry(r,flatten(r));s=selection_paragraph_text(rr,ii,'english_auto')
            self.assertEqual(clean_copy(s,'english_auto'),'A much longer line establishes the column width stem cells (hPSCs) represent a goal for applications.\n\nNext paragraph.')
