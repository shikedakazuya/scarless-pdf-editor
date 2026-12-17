# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Move original PDF text drawing instructions without re-embedding fonts.
Identify original text-show operators in one probe, then validate all glyphs and rendering before committing.
"""
from collections import Counter, defaultdict
import pymupdf as f
from pypdf.generic import ContentStream, DecodedStreamObject, FloatObject, TextStringObject, ByteStringObject, ArrayObject, DictionaryObject
from text_layer import runs


def _stream(data):
    s=DecodedStreamObject();s.set_data(data);return ContentStream(s,None)


def _preserve_strings(obj):
    if isinstance(obj,TextStringObject):return ByteStringObject(obj.original_bytes)
    if isinstance(obj,ArrayObject):return ArrayObject(_preserve_strings(v) for v in obj)
    if isinstance(obj,DictionaryObject):return DictionaryObject({k:_preserve_strings(v) for k,v in obj.items()})
    if isinstance(obj,list):return [_preserve_strings(v) for v in obj]
    return obj


def _outside_unchanged(before,after,regions,scale):
    if (before.width,before.height,before.n)!=(after.width,after.height,after.n):return False
    a,b=before.samples,after.samples;stride=before.stride;n=before.n
    boxes=[(max(0,int(r.x0*scale)-5),max(0,int(r.y0*scale)-5),min(before.width,int(r.x1*scale)+6),min(before.height,int(r.y1*scale)+6)) for r in regions]
    for y in range(before.height):
        intervals=sorted((x0,x1) for x0,y0,x1,y1 in boxes if y0<=y<y1)
        x=0;row=y*stride
        for left,right in intervals:
            if left>x and a[row+x*n:row+left*n]!=b[row+x*n:row+left*n]:return False
            x=max(x,right)
        if a[row+x*n:row+before.width*n]!=b[row+x*n:row+before.width*n]:return False
    return True


def _glyphs(layer, selected=None, dx=0,dy=0, *, raw_geometry=False):
    # Retain individual glyph identity and metrics, not just the Unicode string.
    # Bit 0 is MuPDF inferred superscript status, not a font property; moving
    # text can change that classification of an adjacent glyph without changing it.
    result=[]
    for r in layer:
        for j,c in enumerate(r['chars']):
            moved=selected is not None and selected[0] is r and j in selected[1]
            if c.get('synthetic'):continue
            x,y=c['origin']; b=c['box']; ox=dx if moved else 0;oy=dy if moved else 0
            geometry=(x+ox,y+oy,b.width,b.height)
            if not raw_geometry:geometry=tuple(round(v,2) for v in geometry)
            result.append((c['c'],r['font'],r['flags'] & ~1,r['color'],r['alpha'],round(r['size'],3),*geometry))
    return Counter(result)


def _same_moved_glyphs(expected,actual,tolerance=.002):
    # Comparing rounded coordinates for equality is unstable at decimal boundaries.
    # Match exact character/font/style/count and compare unrounded geometry within
    # 0.002 PDF points (about 0.0007 mm). Raster verification remains independent.
    def group(counter):
        result=defaultdict(list)
        for glyph,count in counter.items():result[glyph[:6]].extend([glyph[6:]]*count)
        return result
    a,b=group(expected),group(actual)
    if a.keys()!=b.keys():return False
    for key in a:
        if len(a[key])!=len(b[key]):return False
        # Sort by position only for candidate discovery; floating point jitter
        # can reorder repeated glyphs at the same x. Require a one-to-one match
        # with every geometric dimension still within the original tolerance.
        from bisect import bisect_left, bisect_right
        right=sorted(b[key]);xs=[v[0] for v in right];owner={}
        for i,g in enumerate(a[key]):
            candidates=[j for j in range(bisect_left(xs,g[0]-tolerance),bisect_right(xs,g[0]+tolerance)) if all(abs(u-v)<=tolerance for u,v in zip(g,right[j]))]
            candidates.sort(key=lambda j:sum(abs(u-v) for u,v in zip(g,right[j])))
            # Only identical / near-identical glyphs can compete for a slot.
            j=next((j for j in candidates if j not in owner),None)
            if j is None:return False
            owner[j]=i
    return True


def _groups(ops):
    # Track the graphics transform at each independent text object.
    ctm=f.Matrix(1,1); stack=[]; start=None; valid=True
    for i,(args,op) in enumerate(ops):
        if op==b'q':stack.append(f.Matrix(ctm))
        elif op==b'Q':
            if not stack:raise ValueError('Unbalanced PDF graphics state.')
            ctm=stack.pop()
        elif op==b'cm':ctm=f.Matrix(*map(float,args))*ctm
        elif op==b'BT':start=i;valid=True;matrix=f.Matrix(ctm)
        elif start is not None:
            if op==b'ET':
                if valid and any(o in (b'Tj',b'TJ',b"'",b'"') for _,o in ops[start:i]):yield start,i,matrix
                start=None
            elif op==b'Tr' and int(args[0])>=4:valid=False
            elif op not in (b'Tc',b'Tw',b'Tz',b'TL',b'Tf',b'Tr',b'Ts',b'Td',b'TD',b'Tm',b'T*',b'Tj',b'TJ',b"'",b'"',b'g',b'G',b'rg',b'RG',b'k',b'K',b'cs',b'CS',b'sc',b'SC',b'scn',b'SCN',b'gs',b'BMC',b'BDC',b'EMC'):valid=False


def _put(doc,page,xref,data):
    doc.update_stream(xref,data)
    doc.xref_set_key(page.xref,'Contents',f'{xref} 0 R')


SHOWS=(b'Tj',b'TJ',b"'",b'"')

class NativeMoveUnavailable(ValueError):
    """A safe, exact move could not be constructed; no document change."""


def _key(c):
    return (c['c'],round(c['origin'].x,2),round(c['origin'].y,2))


def _states(ops):
    """Track text linear transforms and text state (no glyph decoding needed)."""
    ctm=f.Matrix(1,1); tm=f.Matrix(1,1); size=0.; scale=100.; rise=0.; mode=0
    stack=[]; inside=False; states={}
    for i,(a,o) in enumerate(ops):
        if o==b'q':stack.append((f.Matrix(ctm),size,scale,rise,mode))
        elif o==b'Q':
            if not stack:raise NativeMoveUnavailable('Unbalanced PDF graphics state.')
            ctm,size,scale,rise,mode=stack.pop()
        elif o==b'cm':ctm=f.Matrix(*map(float,a))*ctm
        elif o==b'BT':inside=True;tm=f.Matrix(1,1)
        elif o==b'ET':inside=False
        elif o==b'Tm':tm=f.Matrix(*map(float,a))
        elif o==b'Tf':size=float(a[1])
        elif o==b'Tz':scale=float(a[0])
        elif o==b'Ts':rise=float(a[0])
        elif o==b'Tr':mode=int(a[0])
        elif inside and o in SHOWS:states[i]=(f.Matrix(tm)*ctm,size,scale,rise,mode)
    return states


def _tagged(ops,states):
    if len(states)>=65535:raise NativeMoveUnavailable('Page has too many independent text operations.')
    tags={};result=[]
    for i,(a,o) in enumerate(ops):
        if i in states:
            tag=0x5a0000+len(tags)+1;tags[tag]=i
            rgb=[FloatObject(((tag>>k)&255)/255) for k in (16,8,0)]
            result.extend([(rgb,b'rg'),(rgb,b'RG')])
        result.append((a,o))
    return tags,result


def _shifted_show(args,op,local,size,scale,rise):
    """Translate the glyphs only: compensate TJ advance and restore text rise.
    Original byte strings, kerning, font, and subsequent text matrix remain intact.
    Quote operators also advance the text line, so do that before the shift.
    """
    prefix=[]
    if op==b"'":prefix=[([],b'T*')];arr=ArrayObject([args[0]])
    elif op==b'"':prefix=[([args[0]],b'Tw'),([args[1]],b'Tc'),([],b'T*')];arr=ArrayObject([args[2]])
    elif op==b'Tj':arr=ArrayObject([args[0]])
    else:arr=ArrayObject(args[0])
    if abs(size*scale)<1e-9:raise NativeMoveUnavailable('Invalid text scale.')
    adjustment=1000*local.x/(size*scale/100)
    if abs(local.x)>1e-7:arr=ArrayObject([FloatObject(-adjustment),*arr,FloatObject(adjustment)])
    if abs(local.y)>1e-7:prefix.append(([FloatObject(rise+local.y)],b'Ts'))
    prefix.append(([arr],b'TJ'))
    if abs(local.y)>1e-7:prefix.append(([FloatObject(rise)],b'Ts'))
    return prefix


def _partial_show(args,op,mask,local,size,scale,rise):
    # A one- or two-byte code per visible glyph is common for simple fonts
    # and Identity-H CID fonts. Never guess silently: glyph and raster checks
    # below reject a bad segmentation, ligature or nonuniform encoding.
    prefix=[]
    if op==b"'":prefix=[([],b'T*')];arr=[args[0]]
    elif op==b'"':prefix=[([args[0]],b'Tw'),([args[1]],b'Tc'),([],b'T*')];arr=[args[2]]
    elif op==b'Tj':arr=[args[0]]
    else:arr=list(args[0])
    total=sum(len(v) for v in arr if isinstance(v,ByteStringObject))
    if not mask or total not in (len(mask),2*len(mask)):
        raise NativeMoveUnavailable('Selected glyphs cannot be safely separated from the original character codes.')
    width=total//len(mask);chunks=[];cursor=0
    def append(active,value):
        if not chunks or chunks[-1][0]!=active:chunks.append((active,[]))
        chunks[-1][1].append(value)
    for v in arr:
        if isinstance(v,ByteStringObject):
            if len(v)%width:raise NativeMoveUnavailable('Unsupported mixed-width character codes.')
            for start in range(0,len(v),width):
                active=mask[cursor];chunk=ByteStringObject(v[start:start+width]);cursor+=1
                if chunks and chunks[-1][0]==active and chunks[-1][1] and isinstance(chunks[-1][1][-1],ByteStringObject):
                    chunks[-1][1][-1]=ByteStringObject(chunks[-1][1][-1]+chunk)
                else:append(active,chunk)
        else:append(chunks[-1][0] if chunks else False,v)
    if cursor!=len(mask):raise NativeMoveUnavailable('Selected glyph mapping is incomplete.')
    for active,chunk in chunks:
        if active:prefix.extend(_shifted_show([ArrayObject(chunk)],b'TJ',local,size,scale,rise))
        else:prefix.append(([ArrayObject(chunk)],b'TJ'))
    return prefix


def move_native(pdf,index,run,dx,dy):
    pdf.ensure_editable()
    page=pdf.doc[index]; bounds=page.rect*page.derotation_matrix
    moved=f.Rect(run['box'])+ (dx,dy,dx,dy)
    if not (bounds+(-.02,-.02,.02,.02)).contains(moved):raise NativeMoveUnavailable('Moved text exceeds page bounds.')
    if abs(dx)+abs(dy)<.001:return 'Original font preserved (no change)'
    if run['wmode'] or abs(run['direction'][1])>.01 or run['direction'][0]<0:raise NativeMoveUnavailable('Native move supports horizontal left-to-right text only.')
    original=runs(page)
    selected_keys=[_key(c) for c in run['chars'] if not c.get('synthetic')]
    if not selected_keys:raise NativeMoveUnavailable('No native glyphs selected.')
    match=[]
    for r in original:
        if r['font']!=run['font']:continue
        actual=[(j,_key(c)) for j,c in enumerate(r['chars']) if not c.get('synthetic')]
        n=len(selected_keys)
        for j in range(len(actual)-n+1):
            if [k for _,k in actual[j:j+n]]==selected_keys:match.append((r,{k for k,_ in actual[j:j+n]}))
    if len(match)!=1:raise NativeMoveUnavailable('Selected text is ambiguous; nothing changed.')
    target=Counter(selected_keys)
    expected=_glyphs(original,match[0],dx,dy,raw_geometry=True)
    raw=page.read_contents(); parsed=_stream(raw);ops=[(_preserve_strings(args),op) for args,op in parsed.operations]
    states=_states(ops);tags,tagged=_tagged(ops,states)
    if not tags:raise NativeMoveUnavailable('Text is inside a Form XObject or has no direct text operators; nothing changed.')
    scale=min(1,1600/max(page.rect.width,page.rect.height));matrix=f.Matrix(scale,scale);original_image=page.get_pixmap(matrix=matrix,annots=False)
    # Clone the original document instead of importing a page. insert_pdf may
    # alter page resources / transparency or color management, even on an
    # untouched page (e.g. Office-produced Japanese PDFs). Retain exact raster
    # verification against the source, not a relaxed pixel tolerance.
    with f.open(stream=pdf.snapshot(),filetype="pdf") as trial:
        p=trial[index];xref=trial.get_new_xref();trial.update_object(xref,'<<>>')
        parsed.operations=tagged;_put(trial,p,xref,parsed.get_data());p=trial[index]
        seen=defaultdict(list)
        for r in runs(p):
            if r['color'] in tags:
                seen[tags[r['color']]].extend(_key(c) for c in r['chars'] if not c.get('synthetic'))
        selected=[];found=Counter()
        for i,keys in seen.items():
            mask=[k in target for k in keys]
            if any(mask):selected.append((i,mask));found.update(k for k,active in zip(keys,mask) if active)
        if found!=target:raise NativeMoveUnavailable('Selected text shares a single drawing instruction with other text, or is in a form; nothing changed.')
        transform=~page.transformation_matrix
        shift=f.Point(dx,dy)*transform-f.Point(0,0)*transform
        replace={}
        for i,mask in selected:
            m,size,hscale,rise,mode=states[i]
            if mode not in (0,1,2) or abs(m.a*m.d-m.b*m.c)<1e-9:raise NativeMoveUnavailable('Unsupported text rendering state; nothing changed.')
            local=shift*~m-f.Point(0,0)*~m
            replace[i]=(_shifted_show(*ops[i],local,size,hscale,rise) if all(mask) else _partial_show(*ops[i],mask,local,size,hscale,rise))
        candidate=[]
        for i,op in enumerate(ops):candidate.extend(replace.get(i,[op]))
        parsed.operations=candidate;chosen=parsed.get_data()
        _put(trial,p,xref,chosen);p=trial[index]
        if not _same_moved_glyphs(expected,_glyphs(runs(p),raw_geometry=True)) or not _outside_unchanged(original_image,p.get_pixmap(matrix=matrix,annots=False),[run['box'],moved],scale):
            raise NativeMoveUnavailable('Exact movement could not be verified; nothing changed.')
    def op(d):
        p=d[index];xref=d.get_new_xref();d.update_object(xref,'<<>>');_put(d,p,xref,chosen)
        actual=d[index]
        if not _same_moved_glyphs(expected,_glyphs(runs(actual),raw_geometry=True)) or not _outside_unchanged(original_image,actual.get_pixmap(matrix=matrix,annots=False),[run['box'],moved],scale):raise NativeMoveUnavailable('Native text validation failed; nothing changed.')
    pdf.change(op)
    return 'Original PDF font and glyph spacing preserved'

def delete_run_substring(pdf,index,run,start,count):
    """Remove a middle substring of one complete, directly drawn text run.

    Reuse original encoded bytes and original font, not Unicode re-embedding.
    Only accept a single plain Tj/TJ string, with an independent text object
    and a provable one-code-per-glyph mapping. Retain other streams verbatim.
    """
    pdf.ensure_editable()
    page=pdf.doc[index]; chars=run['chars']; end=start+count
    if not 0<=start<end<len(chars) or any(c.get('synthetic') for c in chars):
        raise NativeMoveUnavailable('Unsupported original glyph sequence.')
    original=runs(page); keys=[_key(c) for c in chars]
    matches=[r for r in original if r['font']==run['font'] and [_key(c) for c in r['chars']]==keys]
    if len(matches)!=1 or len(set(keys))!=len(keys):
        raise NativeMoveUnavailable('Ambiguous original text.')
    run=matches[0];chars=run['chars']
    shift=chars[start]['origin'].x-chars[end]['origin'].x
    if shift>=0:raise NativeMoveUnavailable('Unsupported character advance.')
    # A deletion changes only the removed glyphs and the selected run's suffix.
    kept=dict(run,chars=[*chars[:start],*[dict(c,origin=c['origin']+f.Point(shift,0)) for c in chars[end:]]])
    expected=_glyphs(original,raw_geometry=True)-_glyphs([run],raw_geometry=True)
    expected.update(_glyphs([kept],raw_geometry=True))
    refs=page.get_contents()
    if len(refs)!=len(set(refs)):raise NativeMoveUnavailable('Repeated content streams.')
    streams=[_stream(page.parent.xref_stream(x)) for x in refs]
    # Confirm independent parsing of streams matches the combined parser.
    parsed=_stream(page.read_contents());ops=[(_preserve_strings(a),o) for a,o in parsed.operations]
    individual=[(_preserve_strings(a),o) for st in streams for a,o in st.operations]
    if individual!=ops:raise NativeMoveUnavailable('Split content instructions.')
    states=_states(ops);tags,tagged=_tagged(ops,states)
    if not tags:raise NativeMoveUnavailable('No direct text operators.')
    scale=min(2,2400/max(page.rect.width,page.rect.height,1));matrix=f.Matrix(scale,scale)
    pixels=page.get_pixmap(matrix=matrix,annots=False)
    def validate(p):
        return (_same_moved_glyphs(expected,_glyphs(runs(p),raw_geometry=True)) and
                _outside_unchanged(pixels,p.get_pixmap(matrix=matrix,annots=False),[run['box']*p.rotation_matrix],scale))
    from added_text import PREFIX,_set_contents
    with f.open(stream=pdf.snapshot(),filetype='pdf') as trial:
        p=trial[index];xref=trial.get_new_xref();trial.update_object(xref,'<<>>')
        parsed.operations=tagged;_put(trial,p,xref,parsed.get_data());p=trial[index]
        seen=defaultdict(list)
        for r in runs(p):
            if r['color'] in tags:seen[tags[r['color']]].extend(_key(c) for c in r['chars'] if not c.get('synthetic'))
        candidates=[i for i,ks in seen.items() if ks==keys]
        if len(candidates)!=1:raise NativeMoveUnavailable('Original glyph codes not uniquely identified.')
        i=candidates[0];args,operator=ops[i];m,size,hscale,rise,mode=states[i]
        if mode not in (0,1,2):raise NativeMoveUnavailable('Unsupported text rendering.')
        # No subsequent text show may depend on this string's text advance.
        if not any(a<i<b and sum(o in SHOWS for _,o in ops[a:b])==1 for a,b,_ in _groups(ops)):
            raise NativeMoveUnavailable('Text advance is shared with another instruction.')
        arr=list(args[0]) if operator==b'TJ' else list(args) if operator==b'Tj' else []
        if len(arr)!=1 or not isinstance(arr[0],ByteStringObject):raise NativeMoveUnavailable('Complex kerning or text codes.')
        raw=bytes(arr[0]);width,rem=divmod(len(raw),len(chars))
        if rem or width not in (1,2):raise NativeMoveUnavailable('Mixed character codes.')
        new=ByteStringObject(raw[:start*width]+raw[end*width:])
        replacement=([ArrayObject([new])],b'TJ') if operator==b'TJ' else ([new],b'Tj')
        offset=0
        for slot,stream in enumerate(streams):
            n=len(stream.operations)
            if offset<=i<offset+n:break
            offset+=n
        else:raise NativeMoveUnavailable('Content stream not identified.')
        if page.parent.xref_stream(refs[slot]).startswith(PREFIX):
            raise NativeMoveUnavailable('Owned text stream needs its own editing path.')
        stream.operations=individual[offset:offset+n]
        stream.operations[i-offset]=replacement
        chosen=stream.get_data()
        trial.update_stream(xref,chosen);new_refs=list(refs);new_refs[slot]=xref;_set_contents(p,new_refs)
        if not validate(trial[index]):raise NativeMoveUnavailable('Exact deletion could not be verified.')
    def op(doc):
        p=doc[index];xref=doc.get_new_xref();doc.update_object(xref,'<<>>');doc.update_stream(xref,chosen)
        new_refs=list(refs);new_refs[slot]=xref;_set_contents(p,new_refs)
        if not validate(doc[index]):raise NativeMoveUnavailable('Native deletion validation failed.')
    pdf.change(op)
    return 'Original PDF font preserved (native deletion)'
