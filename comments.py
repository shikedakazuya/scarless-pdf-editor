# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Standard PDF sticky-note operations, independent of Qt."""

def add_comment(pdf,index,point,text):
    if not text.strip():return
    pdf.change(lambda doc:doc[index].add_text_annot(point,text))

def edit_comment(pdf,index,xref,text):
    def change(doc):
        page=doc[index];note=page.load_annot(xref)
        if note.type[1]!='Text':raise ValueError('Not a sticky-note comment.')
        note.set_info(content=text);note.update()
    pdf.change(change)
