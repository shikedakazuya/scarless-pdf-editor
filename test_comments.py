# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest,tempfile
from pathlib import Path
from engine import PDF
from comments import add_comment,edit_comment
from text_layer import erase_annotation
class CommentTests(unittest.TestCase):
    def test_standard_note_undo_edit_delete_roundtrip(self):
        p=PDF()
        try:
            add_comment(p,0,(50,50),'日本語 Review');page=p.doc[0];a=next(page.annots());self.assertEqual(a.type[1],'Text');self.assertEqual(a.info['content'],'日本語 Review');xref=a.xref
            edit_comment(p,0,xref,'Updated');page=p.doc[0];self.assertEqual(page.load_annot(xref).info['content'],'Updated');p.history();page=p.doc[0];self.assertEqual(page.load_annot(xref).info['content'],'日本語 Review');p.history(True)
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'comment.pdf';p.save(path);other=PDF(path)
                try:
                    page=other.doc[0];a=next(page.annots());self.assertEqual(a.info['content'],'Updated');erase_annotation(other,0,a.xref);self.assertFalse(list(other.doc[0].annots() or ()))
                finally:other.doc.close()
        finally:p.doc.close()
