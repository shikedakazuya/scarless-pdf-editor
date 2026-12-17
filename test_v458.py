# SPDX-License-Identifier: AGPL-3.0-only
import unittest
import pymupdf as fitz
from text_layer import runs,flatten,selection_text,selection_paragraph_text
from smart_copy import clean_copy,review_copy,break_choices,apply_break_choices
from citation_copy import candidates,remove_selected

class LineStructureTests(unittest.TestCase):
    def layer(self,rows):
        with fitz.open() as doc:
            p=doc.new_page()
            for x,y,text,font,size in rows:p.insert_text((x,y),text,fontname=font,fontsize=size)
            return runs(p)
    def test_resume_japanese(self):
        rows=[(70,'営業職'),(82,'静岡銀行'),(94,'2008年4月 ～ 2012年4月'),(106,'職業カテゴリー：'),(118,'銀行個人営業、銀行法人営業'),(142,'経験のある業界・部門：'),(154,'地方銀行')]
        r=self.layer([(50,y,s,'japan',10) for y,s in rows]);items=flatten(r)
        raw=selection_paragraph_text(r,items)
        expected='\n'.join(s for _,s in rows).replace('営業\n経験','営業\n\n経験')
        for mode in ('auto','japanese','english'):self.assertEqual(clean_copy(raw,mode),expected)
        self.assertEqual(clean_copy(raw,'original'),selection_text(r,items))
    def test_partial_selection_uses_full_line(self):
        r=self.layer([(50,100,'This is a long line of words which wraps','helv',10),(50,112,'and a second long line with similar width','helv',10),(50,124,'last line.','helv',10)])
        items=flatten(r);part=items[15:-2];raw=selection_paragraph_text(r,part)
        self.assertNotIn('\u2028',raw);self.assertNotIn('\u2029',raw)
        self.assertEqual(clean_copy(raw,'english'),selection_text(r,part).replace('\n',' '))
    def test_unselected_neighbor_sets_width(self):
        r=self.layer([(50,100,'A very long line in the same region provides its width','helv',10),(50,112,'Role','helv',10),(50,124,'Company','helv',10)])
        items=[item for item in flatten(r) if item[0]>0];self.assertEqual(clean_copy(selection_paragraph_text(r,items),'auto'),'Role\nCompany')
    def test_columns(self):
        r=self.layer([(50,100,'Left column','helv',10),(300,100,'Right column','helv',10)])
        self.assertEqual(clean_copy(selection_paragraph_text(r,flatten(r)),'english'),'Left column\n\nRight column')
    def test_heading_and_bullet(self):
        r=self.layer([(50,100,'Experience','hebo',12),(50,114,'Company','helv',10),(50,126,'- First item','helv',10),(50,138,'- Second item','helv',10)])
        result=clean_copy(selection_paragraph_text(r,flatten(r)),'english');self.assertEqual(result,'Experience\nCompany\n- First item\n- Second item')
    def test_all_modes_and_manual_review(self):
        raw='A\u2028B\u2029C\nD'; choices=break_choices(raw)
        self.assertEqual([c.offset for c in choices],[1,3,5]);self.assertEqual(clean_copy(raw,'original'),'A\nB\nC\nD');self.assertEqual(clean_copy(raw,'space'),'A B C D');self.assertEqual(clean_copy(raw,'join'),'ABCD');self.assertEqual(clean_copy(raw,'english'),'A\nB\n\nC D')
        changed=apply_break_choices(raw,{1:'\n',3:'\u2028',5:'\u2029'});self.assertEqual(len(changed),len(raw));self.assertEqual(clean_copy(changed,'english'),'A B\nC\n\nD')
    def test_citation_offsets_and_hyphen(self):
        raw='Prior [12]\npro-\ntein';structured=raw.replace('\n','\u2028',1);marks=candidates(raw)
        changed=apply_break_choices(structured,{raw.index('\n'):'\u2029'})
        result,hyphens=review_copy(remove_selected(changed,marks),'english');self.assertEqual(result,'Prior\n\nprotein');self.assertEqual(result[hyphens[0].start:hyphens[0].end],'protein')
    def test_duplicate_text_not_removed(self):
        r=self.layer([(50,100,'Role','helv',10),(50.2,100.2,'Role','helv',10),(50,112,'Company','helv',10)])
        original=selection_text(r,flatten(r));structured=selection_paragraph_text(r,flatten(r));self.assertEqual(clean_copy(structured,'original'),original);self.assertEqual(clean_copy(structured,'auto').count('Role'),original.count('Role'))
