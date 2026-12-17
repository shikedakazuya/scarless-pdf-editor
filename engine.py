# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""PDF operations independent of the desktop GUI."""
from pathlib import Path
import os, tempfile, difflib
import pymupdf as fitz
from font_resolver import preview_print_fonts
from save_safety import signed_pdf_policy

class PDF:
    def __init__(self, path=None):
        original=Path(path).read_bytes() if path else None
        self.doc = fitz.open(stream=original,filetype="pdf") if path else fitz.open()
        if not path: self.doc.new_page()
        if self.doc.needs_pass:
            self.doc.close(); raise ValueError('Password-protected PDF is not supported in this version.')
        self.path = Path(path) if path else None
        self.read_only_fonts=preview_print_fonts(self.doc) if path else ()
        self.signed_policy=signed_pdf_policy(self.doc) if path else ''
        self._signed_original=original if self.signed_policy else None
        self.undo_stack=[]; self.redo_stack=[]; self.dirty=False
    def ensure_editable(self):
        if self.signed_policy:raise ValueError(self.signed_policy)
        if self.read_only_fonts:raise ValueError("Read-only PDF: embedded Preview / Print fonts: "+", ".join(self.read_only_fonts))
    def snapshot(self):
        return self.doc.tobytes(garbage=0,deflate=True)
    def change(self, fn):
        self.ensure_editable()
        before=self.snapshot()
        try: fn(self.doc)
        except Exception:
            self.doc.close(); self.doc=fitz.open(stream=before,filetype='pdf'); raise
        self.undo_stack.append(before); self.undo_stack=self.undo_stack[-12:]; self.redo_stack.clear(); self.dirty=True
    def history(self, redo=False):
        src,dst=(self.redo_stack,self.undo_stack) if redo else (self.undo_stack,self.redo_stack)
        if not src: return False
        dst.append(self.snapshot()); data=src.pop(); self.doc.close(); self.doc=fitz.open(stream=data,filetype='pdf'); self.dirty=True; return True
    def save(self, path):
        if self.signed_policy:
            # Byte-for-byte copy only. No serializer touches the signed revision.
            if self.dirty or self.doc.is_dirty:raise ValueError(self.signed_policy)
            path=Path(path)
            if self.path and path.resolve()==self.path.resolve():
                if path.read_bytes()!=self._signed_original:raise ValueError('Signed source changed on disk; reopen it before saving.')
                return
            path.parent.mkdir(parents=True,exist_ok=True)
            fd,tmp=tempfile.mkstemp(suffix='.pdf',dir=path.parent)
            try:
                with os.fdopen(fd,'wb') as out:out.write(self._signed_original)
                os.replace(tmp,path)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            self.path=path;return
        self.ensure_editable()
        path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(suffix='.pdf',dir=path.parent); os.close(fd)
        try:
            from save_safety import save_signature, verify_roundtrip
            expected=save_signature(self.doc,fresh=True)
            # Remove only unreferenced objects; never merge font dictionaries or streams.
            self.doc.save(tmp,garbage=1,clean=False,deflate=True,encryption=fitz.PDF_ENCRYPT_NONE)
            with fitz.open(tmp) as candidate:verify_roundtrip(expected,candidate)
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
        self.path=path; self.dirty=False
    def insert(self, paths, at):
        def op(d):
            pos=at
            for path in paths:
                with fitz.open(path) as other:
                    if other.needs_pass: raise ValueError('Encrypted input PDF')
                    if preview_print_fonts(other):raise ValueError('Cannot insert a read-only PDF containing Preview / Print fonts.')
                    d.insert_pdf(other,start_at=pos); pos+=len(other)
        self.change(op)
    def remove(self, pages):
        pages=sorted(set(pages))
        if len(pages)>=len(self.doc): raise ValueError('Keep at least one page.')
        self.change(lambda d:d.delete_pages(pages))
    def reorder(self, order):
        if sorted(order)!=list(range(len(self.doc))): raise ValueError('Invalid page order')
        self.change(lambda d:d.select(order))
    def rotate(self, pages, angle):
        def op(d):
            for i in pages: d[i].set_rotation((d[i].rotation+angle)%360)
        self.change(op)
    def blank(self, at): self.change(lambda d:d.new_page(pno=at))
    def extract(self,pages,path):
        self.ensure_editable()
        with fitz.open() as out:
            for i in pages: out.insert_pdf(self.doc,from_page=i,to_page=i)
            out.save(path,garbage=1,clean=False,deflate=True)
    def crop(self,i,r):
        def op(d):
            p=d[i]; box=p.cropbox; r2=fitz.Rect(r.x0+box.x0,r.y0+box.y0,r.x1+box.x0,r.y1+box.y0); p.set_cropbox(r2)
        self.change(op)
    def redact(self,i,r):
        def op(d):
            p=d[i]
            from image_objects import is_object
            for a in list(p.annots() or []):
                if is_object(a) and a.rect.intersects(r):p.delete_annot(a)
            p.add_redact_annot(r,fill=(0,0,0),cross_out=False); p.apply_redactions(images=2,graphics=2,text=0)
        self.change(op)
    def text(self,i,r,text,size=11,color=(0,0,0),replace=False):
        def op(d):
            p=d[i]
            if replace:
                p.add_redact_annot(r,fill=False,cross_out=False); p.apply_redactions(images=0,graphics=0,text=0)
            # built-in CJK font avoids a platform-specific Japanese font dependency
            font='japan' if any(ord(c)>255 for c in text) else 'helv'
            result=p.insert_textbox(r,text,fontsize=size,fontname=font,color=color,overlay=True)
            if result<0: raise ValueError('Text does not fit. Enlarge the box or reduce font size.')
        self.change(op)
    def image(self,i,r,path): self.change(lambda d:d[i].insert_image(r,filename=str(path),keep_proportion=True,overlay=True))
    def annotate(self,i,r,kind,text='',color=(.1,.42,.39),opacity=1,width=1.5):
        def op(d):
            p=d[i]
            if kind=='highlight':
                a=p.add_highlight_annot(r); a.set_opacity(.35); a.update()
            elif kind=='rectangle':
                a=p.add_rect_annot(r); a.set_colors(stroke=color); a.set_border(width=width); a.set_opacity(opacity); a.update()
            elif kind=='note': p.add_text_annot(r.tl,text)
        self.change(op)
    def page_numbers(self,start=1):
        def op(d):
            for i,p in enumerate(d):
                r=p.rect* p.derotation_matrix
                p.insert_textbox(fitz.Rect(20,r.height-32,r.width-20,r.height-12),str(i+start),fontsize=10,align=1)
        self.change(op)
    def form(self,i,xref,value):
        def op(d):
            page=d[i]; w=next(w for w in page.widgets() if w.xref==xref); w.field_value=value; w.update()
        self.change(op)

def compare_text(a,b):
    with fitz.open(a) as x, fitz.open(b) as y:
        result=[]
        for i in range(max(len(x),len(y))):
            s=x[i].get_text().splitlines() if i<len(x) else []
            t=y[i].get_text().splitlines() if i<len(y) else []
            diff=list(difflib.unified_diff(s,t,fromfile='Before',tofile='After',lineterm=''))
            if diff: result.append(f'Page {i+1}\n'+'\n'.join(diff))
        return '\n\n'.join(result) or 'No extracted-text differences.'
