# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Manage new, selectable page text as an isolated PDF content stream.

No redaction or reconstruction of the pre-existing page is performed. A hash
protects the owned stream against editing by other PDF software. Unknown or
modified streams are never rewritten by these operations.
"""
import base64, hashlib, json, math, uuid
import pymupdf as f
PREFIX=b'% BayspairAddedText1 '

def _encode(meta, body):
    meta=dict(meta, sha=hashlib.sha256(body).hexdigest())
    raw=base64.urlsafe_b64encode(json.dumps(meta,separators=(',',':')).encode())
    x,y=meta['offset']
    return PREFIX+raw+b'\nq\n'+('1 0 0 1 %.8f %.8f cm\n'%(x,y)).encode()+body+b'\nQ\n'

def _decode(data):
    if not data or not data.startswith(PREFIX):return None
    try:
        head,rest=data.split(b'\n',1);meta=json.loads(base64.urlsafe_b64decode(head[len(PREFIX):]))
        x,y=meta['offset'];lead=b'q\n'+('1 0 0 1 %.8f %.8f cm\n'%(x,y)).encode()
        if not rest.startswith(lead) or not rest.endswith(b'\nQ\n'):return None
        body=rest[len(lead):-3]
        # suffix is newline, Q, newline
        if hashlib.sha256(body).hexdigest()!=meta['sha']:return None
        if len(meta['rect'])!=4 or len(meta['matrix'])!=6 or not all(math.isfinite(v) for v in (*meta['rect'],*meta['matrix'],x,y)):return None
        if not isinstance(meta['id'],str) or len(meta['id'])!=32:return None
        return meta,body
    except (ValueError,TypeError,KeyError,OverflowError,AttributeError):return None

def _set_contents(page, refs):
    page.parent.xref_set_key(page.xref,'Contents','['+' '.join(f'{x} 0 R' for x in refs)+']')

def capture(page,before,rect):
    """Combine just the new suffix of streams produced by an Add text call."""
    refs=page.get_contents();n=len(before)
    if refs[:n]!=list(before) or len(refs)<=n:return None
    doc=page.parent;body=b'\n'.join(doc.xref_stream(x) for x in refs[n:]);key=uuid.uuid4().hex
    meta={'id':key,'rect':list(rect),'matrix':list(page.transformation_matrix),'offset':[0,0]}
    x=doc.get_new_xref();doc.update_object(x,'<<>>');doc.update_stream(x,_encode(meta,body));_set_contents(page,[*before,x]);return key

def groups(page):
    if page.rotation:return []
    found=[];doc=page.parent
    for x in page.get_contents():
        data=doc.xref_stream(x)
        if not data or not data.startswith(PREFIX):continue
        info=_decode(data)
        if info and info[0]['matrix']==list(page.transformation_matrix):
            meta,body=info;rect=f.Rect(meta['rect'])
            if not rect.is_empty and (page.rect*page.derotation_matrix).contains(rect):found.append((meta['id'],rect))
    return found

def protected_tail(page,regions):
    """Return only intact, non-overlapping owned streams at the end of a page.

    Keep the original paint order; never detach earlier streams or streams
    whose background or text may overlap a replacement. Callers still perform
    full-page glyph and pixel validation before committing.
    """
    known={key:rect for key,rect in groups(page)};tail=[];doc=page.parent
    for xref in reversed(page.get_contents()):
        body=doc.xref_stream(xref);info=_decode(body)
        if not info:break
        rect=known.get(info[0]['id'])
        if rect is None or any((rect+(-1,-1,1,1)).intersects(region) for region in regions):break
        tail.append((xref,body))
    return list(reversed(tail))


def _locate(page,key):
    if not any(k==key for k,r in groups(page)):raise ValueError('Added text is no longer an independently movable object.')
    refs=page.get_contents();doc=page.parent
    found=[(i,_decode(doc.xref_stream(x))) for i,x in enumerate(refs)]
    matches=[(i,info) for i,info in found if info and info[0]['id']==key]
    if len(matches)!=1:raise ValueError('Ambiguous added text object.')
    i,(meta,body)=matches[0];return refs,i,meta,body

def move(pdf,index,key,delta):
    delta=f.Point(delta)
    if not abs(delta):return
    def op(doc):
        page=doc[index];refs,i,meta,body=_locate(page,key);r=f.Rect(meta['rect']);new=r+(delta.x,delta.y,delta.x,delta.y)
        if not (page.rect*page.derotation_matrix).contains(new):raise ValueError('Text would exceed the page.')
        inv=~page.transformation_matrix;d=delta*inv-f.Point(0,0)*inv
        meta['rect']=list(new);meta['offset']=[meta['offset'][0]+d.x,meta['offset'][1]+d.y]
        # Clone, don't edit a stream potentially shared by other pages.
        x=doc.get_new_xref();doc.update_object(x,'<<>>');doc.update_stream(x,_encode(meta,body));refs[i]=x;_set_contents(page,refs)
    pdf.change(op)

def delete(pdf,index,key):
    def op(doc):
        page=doc[index];refs,i,_,_=_locate(page,key);del refs[i];_set_contents(page,refs)
    pdf.change(op)
