# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Selectable text geometry, markup and direct editing, independent of Qt."""
import math, os, shutil, re, hashlib
from pathlib import Path
import pymupdf as f
from font_resolver import serif, supports, resolve_local, face_bytes, faces, subset_buffer, editable_embedding, buffer_embedding

MARKUPS=('highlight','underline','strikeout','double_strikeout','squiggly','circle')

def runs(page, textpage=None):
    result=[]
    for block in page.get_text('rawdict',textpage=textpage,flags=f.TEXTFLAGS_RAWDICT & ~f.TEXT_PRESERVE_IMAGES,sort=True)['blocks']:
        if block['type']!=0: continue
        for line in block['lines']:
            for span in line['spans']:
                chars=[]
                for c in span['chars']:
                    if not c['c']: continue
                    try: q=f.recover_char_quad(line['dir'],span,c)
                    except Exception: q=f.Rect(c['bbox']).quad
                    value=c['c']
                    # PDF may encode a wide gap as a synthesized ASCII space.
                    if value==' ' and c.get('synthetic',False) and not line['wmode'] and abs(line['dir'][1])<.01 and f.Rect(c['bbox']).width>=.75*span['size']:
                        value='\u3000'
                    chars.append({'c':value,'box':f.Rect(c['bbox']),'quad':q,'origin':f.Point(c['origin']),'synthetic':c.get('synthetic',False)})
                if chars:
                    result.append(dict(chars=chars,box=f.Rect(span['bbox']),origin=f.Point(span['origin']),size=span['size'],font=span['font'],flags=span['flags'],color=span['color'],alpha=span.get('alpha',255),direction=tuple(line['dir']),wmode=line['wmode'],line_key=tuple(line['bbox'])))
    return result

def flatten(runs):
    return [(i,j,c) for i,r in enumerate(runs) for j,c in enumerate(r['chars'])]

def hit(items,point,tolerance=3):
    pt=f.Point(point); best=None; dist=float('inf')
    for k,(_,_,c) in enumerate(items):
        r=c['box']; dx=max(r.x0-pt.x,0,pt.x-r.x1); dy=max(r.y0-pt.y,0,pt.y-r.y1)
        d=math.hypot(dx,dy)
        if d<=tolerance:
            center=(r.tl+r.br)/2; score=d+0.001*abs(center-pt)
            if score<dist: best=k; dist=score
    return best

def selection_text(runs,items):
    out=[]; prev=None
    for i,j,c in items:
        line=runs[i]['line_key']
        if prev is not None and line!=prev: out.append('\n')
        out.append(c['c']); prev=line
    return ''.join(out)

def copy_geometry(runs, items):
    """Merge consecutive same-baseline fragments for clipboard only.

    Preserve selection order, never add unselected glyphs or bridge columns.
    Synthetic spaces are included in the returned items so citation offsets
    and the preview use exactly the same source.
    """
    if not items:return runs,items
    groups=[]
    for item in items:
        i,j,c=item
        if groups and groups[-1][0]==i:groups[-1][1].append(item)
        else:groups.append((i,[item]))
    mapped=[dict(r) for r in runs];out=[];row=[]
    def finish():
        if not row:return
        box=f.Rect(row[0][2]['box'])
        for _,_,c in row:box|=c['box']
        key=tuple(box)
        # Retain full run geometry for partial selections.
        fullbox=f.Rect(runs[row[0][0]]['line_key'])
        for i,_,_ in row:fullbox|=f.Rect(runs[i]['line_key'])
        key=tuple(fullbox)
        for i,_,_ in row:mapped[i]['line_key']=key
        out.extend(row)
    for i,group in groups:
        r=runs[i]; first=group[0][2]
        if row:
            pi,_,last=row[-1];pr=runs[pi];size=max(r['size'],pr['size'],1)
            gap=first['box'].x0-last['box'].x1
            same=(abs(r['direction'][1])<.1 and abs(pr['direction'][1])<.1 and abs(first['origin'].y-last['origin'].y)<.22*size and -.15*size<=gap<=1.6*size)
            if not same:finish();row=[]
            elif gap>.12*size and not last['c'].isspace() and not first['c'].isspace():
                row.append((pi,-1,dict(last,c=' ',box=f.Rect(last['box'].x1,last['box'].y0,first['box'].x0,last['box'].y1))))
        row.extend(group)
    finish()
    return mapped,out


def selection_paragraph_text(runs,items,mode=None):
    """Infer wrapped lines, intentional lines and paragraphs from page geometry.

    Each boundary is one character (LF, U+2028 or U+2029), so offsets still
    match selection_text, including raised-number citation offsets.  Full line
    geometry and style, including unselected neighbors, determine the result.
    Repeated text is intentionally left untouched.
    """
    from statistics import median
    if not items:return ''
    full={}
    for r in runs:
        key=r['line_key']; rec=full.setdefault(key,{'runs':[],'text':[],'dir':r.get('direction',(1,0))})
        rec['runs'].append(r);rec['text'].extend(c['c'] for c in r['chars'])
    for rec in full.values():
        # Dominant style avoids treating a small superscript as a new heading.
        dominant=max(rec['runs'],key=lambda r:sum(len(c['c'].strip()) for c in r['chars']))
        rec['size']=max(1.,dominant['size']);rec['bold']=bool(dominant.get('flags',0)&16)
        rec['text']=''.join(rec['text']).strip()
    lines=[]
    for i,j,c in items:
        key=runs[i]['line_key']
        if not lines or lines[-1][0]!=key:lines.append((key,[]))
        lines[-1][1].append(c['c'])
    if len(lines)<2:return selection_text(runs,items)
    out=[''.join(lines[0][1])]
    bullet=re.compile(r'^\s*(?:[•●▪◦‣・]|[-–—]\s|(?:\(?\d{1,3}[.)、]|[①-⑳])\s*)')
    date=re.compile(r'^\s*\d{4}(?:年|[-/.])\s*\d{1,2}(?:月|[-/.]\d{1,2})?(?:\s*(?:[～〜~–—-]|to)\s*(?:\d{4}(?:年|[-/.])\s*\d{1,2}(?:月|[-/.]\d{1,2})?|現在|present))?\s*$',re.I)
    for (ka,_),(kb,selected) in zip(lines,lines[1:]):
        a,b=full[ka],full[kb];x,y,x1,y1=ka;nx,ny,nx1,ny1=kb
        size=max(a['size'],b['size']);dy=ny-y;at=a['text'];bt=b['text']
        separator='\n'
        horizontal=abs(a['dir'][1])<.1 and abs(b['dir'][1])<.1
        if horizontal:
            # Use neighboring starts, not the page edge or the selection's widest
            # fragment. Limit the neighborhood horizontally to avoid other columns.
            nearby=[(k,r) for k,r in full.items() if abs(k[0]-nx)<3.5*size and abs(k[1]-ny)<9*size and abs(r['dir'][1])<.1 and .65*size<=r['size']<=1.5*size]
            left=min((k[0] for k,r in nearby),default=min(x,nx))
            aligned=[(k,r) for k,r in nearby if abs(k[0]-left)<=.8*size]
            right=max((k[2] for k,r in aligned),default=max(x1,nx1))
            width=max(size,right-left);remaining=right-x1
            short=remaining>max(2.5*size,.12*width)
            # Measure baseline spacing from nearby full lines at similar starts.
            ys=sorted({round(k[1],2) for k,r in nearby if abs(k[0]-left)<2*size})
            steps=[v-u for u,v in zip(ys,ys[1:]) if .65*size<v-u<1.8*size]
            step=median(steps) if steps else 1.25*size
            indent=nx-left>.65*size and nx-left<4*size and nx-x>.65*size
            gap=dy>max(1.55*step,1.75*size)
            terminal=at.endswith(('.', '。','!','?','！','？'))
            # A clear discretionary hyphen is stronger evidence for wrapping,
            # except at an actual paragraph/column boundary.
            hyphen=bool(re.search(r'[A-Za-z0-9][-\u2010\u00ad]$',at)) and bool(re.match(r'[A-Za-z0-9]',bt))
            column_jump=(dy<-.5*size or abs(nx-x)>4*size)
            same_row=abs(dy)<.45*size
            if column_jump or (same_row and (nx>=x1+.5*size or x>=nx1+.5*size)):
                separator='\u2029'
            elif dy>.45*size:
                if gap or (indent and (short or nx-x>.65*size)):
                    separator='\u2029'
                elif not hyphen:
                    label=at.endswith((':','：')) and (short or len(at)<=32)
                    style_change=(a['bold']!=b['bold'] or max(a['size'],b['size'])>1.18*min(a['size'],b['size']))
                    heading=style_change and (short or len(at)<=32 or len(bt)<=32)
                    if mode not in ('english_auto','english_aggressive') and short and terminal and abs(nx-left)<size and (bt[:1].isupper() or at.endswith(('。','！','？'))):
                        separator='\u2029'
                    elif (short and mode not in ('english_auto','english_aggressive')) or label or heading or bullet.match(bt) or date.fullmatch(at) or date.fullmatch(bt):
                        separator='\u2028'
            # Overlapping text / duplicate renderings are not deduplicated.
        else:
            # The horizontal heuristic is not valid for vertical/rotated text.
            separator='\u2028'
        out.extend((separator,''.join(selected)))
    return ''.join(out)

def selection_quads(runs,items):
    groups=[]
    for i,j,c in items:
        if groups and groups[-1][0]==i and groups[-1][1]+1==j:
            groups[-1][1]=j; groups[-1][3]=c['quad']
        else: groups.append([i,j,c['quad'],c['quad']])
    return [f.Quad(a.ul,b.ur,a.ll,b.lr) for _,_,a,b in groups]

def circle_rects(quads):
    # Merge adjacent font runs on the same visual line, not separate columns.
    groups=[]
    for q in quads:
        r=f.Rect(q.rect)
        if groups:
            prev=groups[-1]; overlap=min(prev.y1,r.y1)-max(prev.y0,r.y0)
            gap=max(r.x0-prev.x1,prev.x0-r.x1,0)
            if overlap>=.65*min(prev.height,r.height) and gap<=max(prev.height,r.height)*.6:
                groups[-1]=prev|r; continue
        groups.append(r)
    result=[]
    for r in groups:
        cx=(r.x0+r.x1)/2;cy=(r.y0+r.y1)/2
        # Keep horizontal padding modest to avoid circling adjacent words.
        w=max(r.width+max(2,min(r.width*.25,r.height*.30)),r.height*.85);h=r.height*1.75+2
        result.append(f.Rect(cx-w/2,cy-h/2,cx+w/2,cy+h/2))
    return result


def checkmark(pdf,index,point,color=(0,0,0),opacity=1,width=1.5,size=14):
    """An editable vector ink annotation, independent of fonts."""
    pt=f.Point(point); size=max(4,min(100,float(size)))
    def op(d):
        p=d[index]; bounds=p.rect*p.derotation_matrix
        if not bounds.contains(pt):raise ValueError('Choose a point inside the page.')
        x=max(bounds.x0+size/2,min(bounds.x1-size/2,pt.x));y=max(bounds.y0+size/2,min(bounds.y1-size/2,pt.y))
        # Construct in display coordinates so rotated pages still show an upright tick.
        center=f.Point(x,y)*p.rotation_matrix
        path=[tuple((center+f.Point(dx*size,dy*size))*p.derotation_matrix) for dx,dy in [(-.46,.02),(-.14,.37),(.48,-.39)]]
        a=p.add_ink_annot([path]);a.set_info(title='Check mark',subject='Check mark');a.set_colors(stroke=color);a.set_border(width=width);a.set_opacity(opacity);a.update()
    pdf.change(op)


def markup(pdf,index,quads,kind,color,opacity,width):
    if not quads:return
    def op(d):
        p=d[index]
        if kind=='circle':
            for r in circle_rects(quads):
                a=p.add_circle_annot(r);a.set_info(title='Circle text',subject='Circle text');a.set_colors(stroke=color);a.set_border(width=width);a.set_opacity(opacity);a.update()
            return
        if kind=='double_strikeout':
            paths=[]
            for q in quads:
                for t in (.40,.60):
                    paths.append([tuple(q.ul+(q.ll-q.ul)*t),tuple(q.ur+(q.lr-q.ur)*t)])
            a=p.add_ink_annot(paths); a.set_border(width=width); a.set_info(title='Double strikeout',subject='Double strikeout')
        else:
            fn={'highlight':p.add_highlight_annot,'underline':p.add_underline_annot,'strikeout':p.add_strikeout_annot,'squiggly':p.add_squiggly_annot}[kind]
            a=fn(quads)
        a.set_colors(stroke=color); a.set_opacity(opacity); a.update()
    pdf.change(op)

def update_annotation(pdf,index,xref,color,opacity,width=None,delete=False):
    def op(d):
        p=d[index]; a=p.load_annot(xref)
        if delete:p.delete_annot(a);return
        a.set_colors(stroke=color);a.set_opacity(opacity)
        if width is not None and a.type[1] in ('Ink','Line','Square','Circle','PolyLine','Polygon'):a.set_border(width=width)
        a.update()
    pdf.change(op)

def font_for(text,flags,original=''):
    if any(ord(c)>255 for c in text):return 'japan-s' if serif(original,flags) else 'japan'
    family='cour' if flags&8 else 'tiro' if flags&4 else 'helv'
    bold=bool(flags&16); italic=bool(flags&2)
    if family=='helv':return 'hebi' if bold and italic else 'hebo' if bold else 'heit' if italic else 'helv'
    if family=='cour':return 'cobi' if bold and italic else 'cobo' if bold else 'coit' if italic else 'cour'
    return 'tibi' if bold and italic else 'tibo' if bold else 'tiit' if italic else 'tiro'

def embedded_font(page,run,text):
    def norm(name):return re.sub(r'[^a-z0-9]','',name.split('+')[-1].lower())
    target=norm(run['font'])
    for info in page.get_fonts(full=True):
        if not info[0] or norm(info[3])!=target:continue
        try:
            name,ext,kind,buffer=page.parent.extract_font(info[0])
            if not buffer or ext not in ('ttf','otf') or not editable_embedding(buffer_embedding(buffer)):continue
            ft=f.Font(fontbuffer=buffer)
            if supports(buffer,text):return buffer
        except Exception:continue
    return None

def standard_pdf_font(page,run,text):
    """An actual unembedded Base-14 resource, not merely a similar font name."""
    base=run['font'].lower()
    if text.isascii() and base in f.Base14_fontdict and base not in ('symbol','symb','zapfdingbats','zadb'):
        if any(info[1]=='n/a' and info[2]=='Type1' and info[3].lower()==base for info in page.get_fonts(full=True)):
            return base
    return None


def _natural_prefix(page,run,chars,count,text):
    """Only rewrite a standard-font prefix when its existing metrics agree."""
    name=standard_pdf_font(page,run,text)
    if not name or len(chars)!=len(run['chars']) or any(c.get('synthetic') for c in chars):return False
    if run.get('alpha',255)!=255:return False
    ft=f.Font(fontname=name);x,y=chars[0]['origin'];size=run['size']
    for c in chars[:count]:
        width=ft.text_length(c['c'],fontsize=size)
        if abs(c['origin'].x-x)>.002 or abs(c['origin'].y-y)>.002 or abs(c['box'].width-width)>.002:return False
        x+=width
    return True


def choose_replacement_font(page,run,text,fontfile=None,font_index=0,font_dirs=()):
    if fontfile:
        face=next((v for v in faces(fontfile) if v.index==font_index),None)
        if face is None:raise ValueError('Unable to open the selected font face.')
        data=face_bytes(face)
        if not supports(data,text):raise ValueError('Selected font does not contain every replacement character (including spaces).')
        return data,None,face.label+' (selected)'
    data=embedded_font(page,run,text)
    if data:return data,None,run['font']+' (embedded)'
    base=standard_pdf_font(page,run,text)
    if base:return None,base,run['font']+' (original PDF font family)'
    # The standard Japanese PDF resource is already a valid exact match.
    if run['font'].lower() in ('mincho','gothic'):
        name='japan-s' if run['font'].lower()=='mincho' else 'japan'
        return None,name,run['font']+' (original PDF font family)'
    local=resolve_local(run['font'],run['flags'],text,font_dirs)
    if local:return local[0],None,local[1]+' (local font)'
    name=font_for(text,run['flags'],run['font'])
    return None,name,('Japanese Mincho' if name=='japan-s' else 'Japanese Gothic' if name=='japan' else name)+' (fallback)'

def verify_inserted_text(page,before_trace,text,font,size):
    """Check the actual PDF's new glyph codes and advances, not only cmap coverage."""
    trace=page.get_texttrace()
    inserted=[c for span in trace[before_trace:] for c in span['chars']]
    if ''.join(chr(c[0]) for c in inserted)!=text:
        raise ValueError('Replacement text could not be verified; nothing changed.')
    for u,gid,origin,box in inserted:
        expected=font.glyph_advance(u)*size
        if gid<=0 or abs((box[2]-box[0])-expected)>max(.06,size*.015):
            raise ValueError('Replacement font produced incorrect glyph metrics; nothing changed.')

def direct_edit(pdf,index,run,chars,new_text,size=None,color=None,cover=False,align='left',dx=0,dy=0,fontfile=None,font_index=0,font_dirs=(),preserve=True,page_align=None,page_margin=0):
    if not chars:raise ValueError('No characters selected.')
    if run['wmode'] or abs(run['direction'][1])>.01 or run['direction'][0]<0:raise ValueError('Direct editing supports horizontal left-to-right text only.')
    if '\n' in new_text or '\r' in new_text:raise ValueError('Direct editing is single-line. Use Add text for multiple lines.')
    if run['alpha']==0 and not cover:raise ValueError('Invisible text layer: visible content may be vector outlines or an image. Use the explicit white-cover option.')
    size=float(size or run['size']); original_color=f.sRGB_to_pdf(run['color']); col=color if color is not None else original_color
    if any(a.type[0]==12 for a in pdf.doc[index].annots() or ()):raise ValueError('Existing redaction annotations must be resolved first.')
    original=''.join(c['c'] for c in chars); result='Original text preserved'
    # Keep unchanged leading glyphs at their original coordinates rather than reconstructing the whole run.
    # When removing a trailing part, no replacement font is needed.
    if preserve and page_align is None and not cover and not fontfile and align=='left' and not dx and not dy and abs(size-run['size'])<.011 and all(abs(a-b)<.001 for a,b in zip(col,original_color)):
        common=0
        for a,b in zip(original,new_text):
            if a!=b:break
            common+=1
        if common==len(original)==len(new_text):return result
        # A pure middle deletion should not regenerate the unaffected suffix.
        # On a simple complete run, edit its original encoded text directly.
        removed=len(original)-len(new_text)
        if removed>0 and common<len(new_text) and len(chars)==len(run['chars']) and original[common+removed:]==new_text[common:]:
            from native_move import delete_run_substring, NativeMoveUnavailable
            try:return delete_run_substring(pdf,index,run,common,removed)
            except NativeMoveUnavailable:pass
        # Do not split a trailing insertion off from the original run: position is ambiguous.
        if common<len(original):
            # A kept prefix and appended suffix are separate PDF text objects.
            # If an intervening note or drawing has its own text stream, text
            # extraction can split the edited sentence. For ordinary Base-14
            # text with verified original spacing, replace the selected run as
            # a single text object. Retain the prefix for nonstandard metrics,
            # subset fonts, CJK and trailing deletions.
            if not (common and common<len(new_text) and _natural_prefix(pdf.doc[index],run,chars,common,new_text)):
                chars=chars[common:]; new_text=new_text[common:]
        elif common==len(original):
            common=0
    rect=f.Rect(chars[0]['box'])
    for c in chars[1:]:rect|=c['box']
    boxes=[]
    for c in chars:
        if c.get('synthetic'):continue
        r=c['box']; cx=(r.x0+r.x1)/2; cy=(r.y0+r.y1)/2; boxes.append(f.Rect(cx-.05,cy-.05,cx+.05,cy+.05))
    def op(d):
        nonlocal result
        p=d[index]; x=chars[0]['origin'].x+dx; y=chars[0]['origin'].y+dy
        if new_text:
            data,name,result=choose_replacement_font(p,run,new_text,fontfile,font_index,font_dirs)
            if data:data=subset_buffer(data,new_text)
            ft=f.Font(fontbuffer=data) if data else f.Font(fontname=name)
            missing=[c for c in new_text if not ft.has_glyph(ord(c),fallback=False)]
            if missing:raise ValueError('Font does not contain all replacement characters. Choose a font file.')
            length=ft.text_length(new_text,fontsize=size)
            if align=='right':x=rect.x1-length+dx
            elif align=='center':x=(rect.x0+rect.x1-length)/2+dx
            bounds=p.rect*p.derotation_matrix
            if page_align is not None:
                from layout_tools import aligned_rect
                target=aligned_rect(f.Rect(0,0,length,rect.height),bounds,page_align,rect.y0+dy,margin=page_margin)
                x=target.x0
            if x<bounds.x0-.01 or x+length>bounds.x1+.01 or y-size*ft.ascender<bounds.y0-.01 or y-size*ft.descender>bounds.y1+.01:raise ValueError('Replacement exceeds page bounds.')
        # Applying redactions may rewrite the entire content stream, including
        # unrelated subset/CID fonts. Validate the untouched content before commit.
        from native_move import _glyphs, _same_moved_glyphs, _outside_unchanged
        if any(a.type[0]==12 for a in p.annots() or ()):raise ValueError('Existing redaction annotations must be resolved first.')
        before_layer=_glyphs(runs(p),raw_geometry=True)
        target=_glyphs([dict(run,chars=chars)],raw_geometry=True)
        if not target or target-before_layer:raise ValueError('Text selection is stale or unavailable; nothing changed.')
        scale=min(2,2400/max(p.rect.width,p.rect.height,1));matrix=f.Matrix(scale,scale)
        original_pixels=p.get_pixmap(matrix=matrix,annots=False)
        # MuPDF redaction normalizes page contents and can destroy our movable
        # added-text metadata even when the note is untouched. Temporarily
        # detach only verified, disjoint, trailing owned streams. Restore them
        # for the original safety check and after the replacement is inserted.
        from added_text import protected_tail, _set_contents
        edit_regions=[rect]
        if new_text:edit_regions.append(f.Rect(x,y-size*ft.ascender,x+length,y-size*ft.descender))
        tail=protected_tail(p,edit_regions) if boxes else []
        if tail:_set_contents(p,p.get_contents()[:-len(tail)])
        for b in boxes:p.add_redact_annot(b,fill=False,cross_out=False)
        if boxes:p.apply_redactions(images=0,graphics=0,text=0)
        if tail:
            remaining=p.get_contents();_set_contents(p,remaining+[xref for xref,body in tail])
        if not _same_moved_glyphs(before_layer-target,_glyphs(runs(p),raw_geometry=True)) or not _outside_unchanged(original_pixels,p.get_pixmap(matrix=matrix,annots=False),[rect*p.rotation_matrix],scale):
            raise ValueError('Editing would change unrelated PDF text or graphics. Nothing changed.')
        if tail:_set_contents(p,remaining)
        if cover:p.draw_rect(rect,color=None,fill=(1,1,1),overlay=True)
        if new_text:
            if data:
                name='BPFont'+hashlib.sha256(data).hexdigest()[:12]
                p.insert_font(fontname=name,fontbuffer=data)
            if name in ('japan','japan-s'):
                # MuPDF can reuse the first CJK font resource in a document, even for a different serif setting.
                # Refuse a silently wrong family; the user can choose a local embeddable font instead.
                xref=p.insert_font(fontname=name)
                actual=next((info[3] for info in p.get_fonts() if info[0]==xref and info[4]==name),'')
                if actual and serif(actual)!=(name=='japan-s'):
                    raise ValueError('PDF engine reused a different Japanese font family. Select a matching local font file instead.')
            before_trace=len(p.get_texttrace())
            p.insert_text((x,y),new_text,fontsize=size,fontname=name,color=col,overlay=True)
            verify_inserted_text(p,before_trace,new_text,ft,size)
        if tail:
            if any(d.xref_stream(xref)!=body for xref,body in tail):raise ValueError('Unrelated added text changed. Nothing changed.')
            _set_contents(p,p.get_contents()+[xref for xref,body in tail])
        regions=[rect*p.rotation_matrix]
        if new_text:
            regions.append(f.Rect(x,y-size*ft.ascender,x+length,y-size*ft.descender)*p.rotation_matrix)
        if not _outside_unchanged(original_pixels,p.get_pixmap(matrix=matrix,annots=False),regions,scale):
            raise ValueError('Editing would change unrelated PDF graphics. Nothing changed.')
    pdf.change(op)
    return result

def tessdata_path():
    env=os.environ.get('TESSDATA_PREFIX'); paths=[Path(env)] if env else []
    exe=shutil.which('tesseract')
    if exe:paths.extend([Path(exe).parent/'tessdata',Path(exe).resolve().parent.parent/'share'/'tessdata'])
    paths.extend(Path(x) for x in ['/opt/homebrew/share/tessdata','/usr/local/share/tessdata','/usr/share/tesseract-ocr/5/tessdata','/usr/share/tessdata','C:/Program Files/Tesseract-OCR/tessdata'])
    return next((str(p) for p in paths if (p/'eng.traineddata').is_file()),None)

def ocr_runs(page,language='eng+jpn'):
    path=tessdata_path()
    if not path:raise ValueError('Tesseract language data not found. See README / OCR setup.')
    for lang in language.split('+'):
        if not (Path(path)/(lang+'.traineddata')).is_file():raise ValueError('OCR language data missing: '+lang)
    tp=page.get_textpage_ocr(language=language,dpi=250,full=True,tessdata=path)
    return runs(page,tp)


def annotation_at(page,point,tolerance=2):
    """Hit text markup only, never stamps, form fields, or redactions."""
    p=f.Point(point)
    for a in reversed(list(page.annots() or ())):
        kind=a.type[0]
        if kind in (8,9,10,11):
            vertices=a.vertices or []
            for i in range(0,len(vertices),4):
                pts=vertices[i:i+4]
                if len(pts)!=4:continue
                r=f.Quad(*pts).rect+(-tolerance,-tolerance,tolerance,tolerance)
                if r.contains(p):return a.xref
        elif kind==15 and a.info.get('subject')=='Double strikeout':
            if (a.rect+(-tolerance,-tolerance,tolerance,tolerance)).contains(p):return a.xref
        elif kind in (0,4,5,6,7,15):
            # Ordinary comments, shapes and ink, but never our image stamps.
            if (a.rect+(-tolerance,-tolerance,tolerance,tolerance)).contains(p):return a.xref
    return None


def erase_annotation(pdf,index,xref):
    def op(d):
        p=d[index];a=p.load_annot(xref)
        if a.type[0] not in (0,4,5,6,7,8,9,10,11,15):raise ValueError('This object is not an erasable annotation.')
        p.delete_annot(a)
    pdf.change(op)

# Freely positionable vector form marks (not attached to the underlying text).
FORM_MARKS=('Check mark','X mark')

def form_mark_at(page,point,tolerance=3):
    pt=f.Point(point)
    for a in reversed(list(page.annots() or ())):
        if a.type[1]=='Ink' and a.info.get('subject') in FORM_MARKS and (a.rect+(-tolerance,-tolerance,tolerance,tolerance)).contains(pt):return a.xref
    return None

def add_form_mark(pdf,index,point,kind='Check mark',color=(0,0,0),opacity=1,width=1.5,size=14):
    if kind=='Check mark':return checkmark(pdf,index,point,color,opacity,width,size)
    if kind!='X mark':raise ValueError('Unknown form mark.')
    pt=f.Point(point);size=max(4,min(100,float(size)))
    def op(d):
        p=d[index];bounds=p.rect*p.derotation_matrix
        if not bounds.contains(pt):raise ValueError('Choose a point inside the page.')
        x=max(bounds.x0+size/2,min(bounds.x1-size/2,pt.x));y=max(bounds.y0+size/2,min(bounds.y1-size/2,pt.y));center=f.Point(x,y)*p.rotation_matrix
        paths=[[tuple((center+f.Point(dx*size,dy*size))*p.derotation_matrix) for dx,dy in path] for path in [[(-.4,-.4),(.4,.4)],[(-.4,.4),(.4,-.4)]]]
        a=p.add_ink_annot(paths);a.set_info(title=kind,subject=kind);a.set_colors(stroke=color);a.set_border(width=width);a.set_opacity(opacity);a.update()
    pdf.change(op)

def move_form_mark(pdf,index,xref,delta):
    delta=f.Point(delta);result=[]
    def op(d):
        p=d[index];a=p.load_annot(xref)
        if a.type[1]!='Ink' or a.info.get('subject') not in FORM_MARKS:raise ValueError('Only check and X marks can be moved here.')
        bounds=p.rect*p.derotation_matrix;r=a.rect
        dx=max(bounds.x0-r.x0,min(bounds.x1-r.x1,delta.x));dy=max(bounds.y0-r.y0,min(bounds.y1-r.y1,delta.y))
        paths=[[tuple(f.Point(v)+f.Point(dx,dy)) for v in path] for path in a.vertices]
        info=a.info;colors=a.colors;opacity=a.opacity;border=a.border;flags=a.flags
        new=p.add_ink_annot(paths);new.set_info(info);new.set_colors(stroke=colors['stroke']);new.set_border(width=border['width']);new.set_opacity(opacity if opacity>=0 else 1);new.set_flags(flags);new.update();result.append(new.xref);p.delete_annot(a)
    pdf.change(op);return result[0]

def selected_markups(page,quads):
    """Return only erasable text-related markup overlapping the selection."""
    boxes=[q.rect for q in quads];result=[]
    for a in page.annots() or ():
        kind=a.type[1];subject=a.info.get('subject','')
        if kind in ('Highlight','Underline','StrikeOut','Squiggly'):
            vertices=a.vertices or []
            regions=[f.Quad(*vertices[i:i+4]).rect for i in range(0,len(vertices),4) if len(vertices[i:i+4])==4]
        elif subject in ('Double strikeout','Circle text'):
            regions=[a.rect]
        else:continue
        if any(r.intersects(b) for r in regions for b in boxes):result.append((a.xref,subject or kind))
    return result


def delete_native_text(pdf,index,run):
    """Delete only the selected visible native glyphs; never redraw remaining text.

    Reject ambiguous overlaps rather than silently deleting neighboring glyphs.
    The change is undoable and is not a confidential export.
    """
    from native_move import _glyphs
    page=pdf.doc[index]
    if run['alpha']==0:raise ValueError('Invisible text cannot be deleted with this tool.')
    if any(a.type[0]==12 for a in page.annots() or ()):raise ValueError('Existing redaction annotations must be resolved first.')
    target=_glyphs([run]);before=_glyphs(runs(page))
    if not target or target-before:raise ValueError('Text selection is stale or unavailable.')
    if any(before[key]!=count for key,count in target.items()):raise ValueError('Overlapping identical glyphs: nothing changed.')
    expected=before-target
    boxes=[]
    for c in run['chars']:
        if c.get('synthetic'):continue
        r=c['box'];cx=(r.x0+r.x1)/2;cy=(r.y0+r.y1)/2
        boxes.append(f.Rect(cx-.05,cy-.05,cx+.05,cy+.05))
    if not boxes:raise ValueError('No native glyphs selected.')
    # PyMuPDF also removes intersecting hyperlinks when applying redactions.
    if any(f.Rect(link['from']).intersects(b) for link in page.get_links() for b in boxes):
        raise ValueError('Selected text overlaps a PDF link; nothing changed.')
    def op(doc):
        p=doc[index]
        for b in boxes:p.add_redact_annot(b,fill=False,cross_out=False)
        p.apply_redactions(images=0,graphics=0,text=0)
        if _glyphs(runs(p))!=expected:raise ValueError('Could not isolate selected glyphs; nothing changed.')
    pdf.change(op)
