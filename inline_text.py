# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Add selectable PDF text at a point, with the same font resolver as Direct edit."""
import hashlib
import pymupdf as f
from text_layer import choose_replacement_font, verify_inserted_text
from font_resolver import subset_buffer

def add_inline_text(pdf,index,point,text,size,color,fontfile=None,font_index=0,font_dirs=(),background=None,background_opacity=1.0,background_min_size=(0,0)):
    if not text.strip():return 'No text added'
    text=text.replace('\r\n','\n').replace('\r','\n')
    if '\t' in text:raise ValueError('Use spaces instead of tabs in PDF text.')
    lines=text.split('\n'); sample=''.join(lines)
    size=float(size)
    if size<=0:raise ValueError('Font size must be positive.')
    if not 0 <= background_opacity <= 1:raise ValueError('Invalid background opacity.')
    min_w,min_h=map(float,background_min_size)
    if min_w<0 or min_h<0:raise ValueError('Invalid background size.')
    result=''
    def op(d):
        nonlocal result
        page=d[index]; bounds=page.rect*page.derotation_matrix
        if page.rotation:raise ValueError('Rotate the page to upright before inline editing.')
        run={'font':'Helvetica','flags':0}
        data,name,result=choose_replacement_font(page,run,sample,fontfile,font_index,font_dirs)
        if data:data=subset_buffer(data,sample)
        ft=f.Font(fontbuffer=data) if data else f.Font(fontname=name)
        if any(not ft.has_glyph(ord(c),fallback=False) for c in sample):raise ValueError('Font does not contain all characters.')
        x,y=point; baseline=y+size*max(.8,ft.ascender); leading=size*max(1.3,ft.ascender-ft.descender)
        if x<bounds.x0 or y<bounds.y0 or baseline+(len(lines)-1)*leading-ft.descender*size>bounds.y1+.01 or any(x+ft.text_length(line,fontsize=size)>bounds.x1+.01 for line in lines):raise ValueError('Text exceeds the page. Reduce font size, add line breaks or choose a different position.')
        if data:
            name='BPFont'+hashlib.sha256(data).hexdigest()[:12];page.insert_font(fontname=name,fontbuffer=data)
        if name in ('japan','japan-s'):
            from font_resolver import serif
            xref=page.insert_font(fontname=name);actual=next((info[3] for info in page.get_fonts() if info[0]==xref and info[4]==name),'')
            if actual and serif(actual)!=(name=='japan-s'):raise ValueError('PDF reused a different Japanese font. Choose a local font file.')
        page.wrap_contents()
        before=page.get_contents()
        right=x+max(ft.text_length(line,fontsize=size) for line in lines)
        bottom=baseline+(len(lines)-1)*leading-ft.descender*size
        rect=f.Rect(x,y,right,bottom)
        if background is not None and background_opacity>0:
            rect=f.Rect(x,y,max(right,x+min_w),max(bottom,y+min_h))
            if not bounds.contains(rect):raise ValueError('Text background exceeds the page.')
            page.draw_rect(rect,color=None,fill=background,fill_opacity=background_opacity,overlay=True)
        for i,line in enumerate(lines):
            if line:
                before_trace=len(page.get_texttrace())
                page.insert_text((x,baseline+i*leading),line,fontsize=size,fontname=name,color=color,overlay=True)
                verify_inserted_text(page,before_trace,line,ft,size)
        from added_text import capture
        capture(page,before,rect)
    pdf.change(op)
    return result
