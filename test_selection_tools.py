# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest, tempfile
from pathlib import Path
import pymupdf as f
from engine import PDF
from text_layer import runs,flatten,selection_text,add_form_mark,form_mark_at,move_form_mark,erase_annotation
from selection_tools import line_indices,word_indices,full_run,short_tab,smart_gesture,unit_selection,movable_run

class SelectionTests(unittest.TestCase):
    def test_modifier_gestures(self):
        self.assertEqual(smart_gesture(False,False,True,True),'select')
        self.assertEqual(smart_gesture(False,True,True),'move_unit')
        self.assertEqual(smart_gesture(True,False,True),'edit_unit')
        self.assertEqual(smart_gesture(True,True,True,True),'move_partial')
        self.assertEqual(smart_gesture(True,True,True,False),'select')
        self.assertEqual(smart_gesture(True,False,False),'blank_check')
    def test_modifier_unit_with_citation(self):
        rr=[{'line_key':(0,0),'chars':[{'c':c} for c in 'Main text']},{'line_key':(0,0),'chars':[{'c':c} for c in '5-8']}];it=flatten(rr)
        self.assertEqual(unit_selection(it,3),it[:9]);self.assertEqual(unit_selection(it,10),it[9:]);self.assertEqual(unit_selection(it,None),[])
    def test_partial_preserves_run(self):
        p=PDF();page=p.doc[0];page.insert_text((50,80),'Alpha beta gamma');rr=runs(page);it=flatten(rr)
        part=movable_run(rr,it[6:10]);self.assertEqual(''.join(c['c'] for c in part['chars']),'beta');self.assertEqual(part['font'],rr[0]['font']);p.doc.close()
    def test_word_line_selection(self):
        p=PDF();page=p.doc[0];page.insert_text((50,80),'Alpha beta gamma');page.insert_text((50,110),'Other line');rr=runs(page);it=flatten(rr);k=7
        self.assertEqual(selection_text(rr,[it[i] for i in word_indices(rr,it,k)]),'beta')
        self.assertEqual(selection_text(rr,[it[i] for i in line_indices(rr,it,k)]),'Alpha beta gamma');p.doc.close()
    def test_line_with_multiple_font_runs(self):
        rr=[{'line_key':(1,2,3,4),'chars':[{'c':c} for c in 'Alpha ']},{'line_key':(1,2,3,4),'chars':[{'c':c} for c in 'beta']}];it=flatten(rr)
        self.assertEqual(line_indices(rr,it,0),list(range(10)));self.assertIsNone(full_run(rr,it));self.assertIs(full_run(rr,it[:6]),rr[0]);self.assertIsNone(full_run(rr,it[:4]))
    def test_dirty_tabs(self):
        self.assertEqual(short_tab('Research paper.pdf *'),'*Resea…');self.assertEqual(short_tab('a.pdf'),'a.pdf')
    def test_japanese_script_selection(self):
        rr=[{'line_key':(1,2,3,4),'chars':[{'c':c} for c in 'ゲノム編集について。']}];it=flatten(rr)
        self.assertEqual(word_indices(rr,it,1),[0,1,2]);self.assertEqual(word_indices(rr,it,3),[3,4])

class DeleteTextTests(unittest.TestCase):
    def test_delete_unit_and_undo(self):
        from text_layer import delete_native_text
        p=PDF();page=p.doc[0];page.insert_text((50,80),'Delete me',fontname='tiro');page.insert_text((50,120),'Keep me');page.draw_line((35,85),(150,85))
        rr=runs(page);old=rr[1];delete_native_text(p,0,rr[0]);self.assertNotIn('Delete me',p.doc[0].get_text());self.assertIn('Keep me',p.doc[0].get_text());self.assertEqual(runs(p.doc[0])[0]['origin'],old['origin']);self.assertEqual(len(p.doc[0].get_drawings()),1);self.assertTrue(p.history());self.assertIn('Delete me',p.doc[0].get_text());p.doc.close()
    def test_delete_partial_preserves_neighbor_glyphs(self):
        from text_layer import delete_native_text
        p=PDF();p.doc[0].insert_text((50,80),'Alpha beta gamma');rr=runs(p.doc[0]);part=movable_run(rr,flatten(rr)[6:10]);delete_native_text(p,0,part);text=p.doc[0].get_text();self.assertNotIn('beta',text);self.assertIn('Alpha',text);self.assertIn('gamma',text);p.doc.close()
    def test_delete_refuses_existing_redaction(self):
        from text_layer import delete_native_text
        p=PDF();page=p.doc[0];page.insert_text((50,80),'Keep');page.add_redact_annot(f.Rect(20,20,40,40));rr=runs(page)
        with self.assertRaises(ValueError):delete_native_text(p,0,rr[0])
        self.assertIn('Keep',p.doc[0].get_text());self.assertFalse(p.dirty);p.doc.close()

class MarkTests(unittest.TestCase):
    def test_black_form_defaults(self):
        p=PDF();add_form_mark(p,0,(100,120));add_form_mark(p,0,(200,120),'X mark')
        page=p.doc[0];self.assertEqual([tuple(a.colors['stroke']) for a in page.annots()],[(0,0,0),(0,0,0)]);p.doc.close()
    def test_x_move_save_delete_undo(self):
        p=PDF();p.doc[0].insert_text((50,80),'Underlying text');add_form_mark(p,0,(100,140),'X mark',(0,.4,.8),.8,1.2,16)
        page=p.doc[0];a=next(page.annots());self.assertEqual(a.info['subject'],'X mark');self.assertEqual(len(a.vertices),2);old=[list(v) for v in a.vertices];xref=a.xref;self.assertEqual(form_mark_at(page,(100,140)),xref)
        new=move_form_mark(p,0,xref,(20,15));page=p.doc[0];a=page.load_annot(new);self.assertEqual(a.info['subject'],'X mark');self.assertAlmostEqual(a.opacity,.8,places=5);self.assertAlmostEqual(a.border['width'],1.2,places=5)
        for path0,path1 in zip(old,a.vertices):
            for b,c in zip(path0,path1):self.assertAlmostEqual(c[0]-b[0],20,places=3);self.assertAlmostEqual(c[1]-b[1],15,places=3)
        with tempfile.TemporaryDirectory() as tmp:
            p.save(Path(tmp)/'mark.pdf');q=PDF(Path(tmp)/'mark.pdf');page=q.doc[0];a=next(page.annots());erase_annotation(q,0,a.xref);self.assertIn('Underlying text',q.doc[0].get_text());self.assertTrue(q.history());self.assertEqual(next(q.doc[0].annots()).info['subject'],'X mark');q.doc.close()
        p.doc.close()
    def test_move_check_rotation(self):
        p=PDF();p.doc[0].set_rotation(90);add_form_mark(p,0,(100,100));page=p.doc[0];a=next(page.annots());old=[f.Point(v) for v in a.vertices[0]];new=move_form_mark(p,0,a.xref,(12,8));page=p.doc[0];a=page.load_annot(new)
        self.assertEqual(a.info['subject'],'Check mark');self.assertEqual(len(list(page.annots())),1)
        for b,c in zip(old,a.vertices[0]):self.assertAlmostEqual(c[0]-b.x,12,places=3);self.assertAlmostEqual(c[1]-b.y,8,places=3)
        self.assertTrue(p.history());self.assertEqual(len(list(p.doc[0].annots())),1);p.doc.close()
    def test_selected_markup_candidates(self):
        from text_layer import markup,selection_quads,selected_markups
        p=PDF();page=p.doc[0];page.insert_text((50,80),'Alpha');page.insert_text((50,130),'Beta');rr=runs(page);it=flatten(rr);q=selection_quads(rr,it[:5]);markup(p,0,q,'highlight',(1,1,0),.5,1);markup(p,0,q,'double_strikeout',(1,0,0),1,1);add_form_mark(p,0,(60,80));page=p.doc[0];self.assertEqual(len(selected_markups(page,q)),2);self.assertEqual(selected_markups(page,selection_quads(rr,it[5:])),[]);p.doc.close()
