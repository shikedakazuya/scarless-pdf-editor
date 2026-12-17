# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Editable image stamps stored as standard PDF Stamp annotations."""
from pathlib import Path
import math
import uuid
import pymupdf as f

PREFIX = 'Bayspair.Image.v1'
SHAPE_PREFIX = 'Bayspair.Shape.v1'
SUFFIXES = {'.png', '.jpg', '.jpeg', '.svg'}


def image_data(path):
    path = Path(path)
    if path.suffix.lower() not in SUFFIXES:
        raise ValueError('Choose a PNG, JPEG or SVG image.')
    if path.suffix.lower() == '.svg':
        with f.open(stream=path.read_bytes(), filetype='svg') as doc:
            page = doc[0]
            scale = 1800 / max(page.rect.width, page.rect.height)
            pix = page.get_pixmap(matrix=f.Matrix(scale, scale), alpha=True, colorspace=f.csRGB)
            return pix.tobytes('png'), pix.width, pix.height
    pix = f.Pixmap(str(path))
    if pix.colorspace is None: raise ValueError('Unsupported image color space.')
    if pix.colorspace.n not in (1, 3): pix = f.Pixmap(f.csRGB, pix)
    return pix.tobytes('png'), pix.width, pix.height


def is_object(a):
    return (a.type[0] == f.PDF_ANNOT_STAMP and a.info.get('subject') == PREFIX) or is_shape(a)

def is_shape(a):
    return a.type[0] in (f.PDF_ANNOT_SQUARE, f.PDF_ANNOT_CIRCLE) and a.info.get('subject') == SHAPE_PREFIX


def list_objects(page):
    return [(a.info['id'], f.Rect(a.rect), a.info.get('content', 'Image')) for a in page.annots() or [] if is_object(a)]


def get_object(page, key):
    for a in page.annots() or []:
        if is_object(a) and a.info['id'] == key: return a
    raise ValueError('Image object no longer exists.')


def fit_rect(box, ratio):
    box = f.Rect(box).normalize()
    if not math.isfinite(ratio) or ratio <= 0 or box.is_empty: raise ValueError('Invalid image dimensions.')
    w = min(box.width, box.height * ratio); h = w / ratio
    return f.Rect(box.x0+(box.width-w)/2, box.y0+(box.height-h)/2, box.x0+(box.width+w)/2, box.y0+(box.height+h)/2)


def validate_rect(page, box):
    r=f.Rect(box).normalize()
    bounds=page.rect * page.derotation_matrix
    if not all(math.isfinite(v) for v in r) or r.width < 1 or r.height < 1 or not (bounds + (-.05,-.05,.05,.05)).contains(r):
        raise ValueError('Image must fit inside the page (minimum 1 pt).')
    return r


def add_object(pdf, index, box, path=None, name=None, *, source_svg=None, opacity=1.0, remove_white=False):
    from signature_vector import is_vector_signature
    source=source_svg if source_svg is not None else Path(path).read_bytes() if Path(path).suffix.lower()=='.svg' else b''
    vector=source_svg is not None or (path is not None and Path(path).suffix.lower()=='.svg')
    if source_svg is not None and not is_vector_signature(source):raise ValueError('Invalid vector signature.')
    if remove_white:
        from PIL import Image
        import io
        png,w,h=image_data(path)
        im=Image.open(io.BytesIO(png)).convert("RGBA")
        im.putdata([(r,g,b,round(a*(255-min(r,g,b))/255)) if min(r,g,b)>=245 else (r,g,b,a) for r,g,b,a in im.getdata()])
        out=io.BytesIO();im.save(out,format="PNG");png=out.getvalue();vector=False
    if vector:
        if not source or len(source)>8_000_000:raise ValueError('SVG is empty or too large (8 MB limit).')
        with f.open(stream=source,filetype='svg') as svg:
            w,h=svg[0].rect.width,svg[0].rect.height
            vector_pdf=svg.convert_to_pdf()
    elif not remove_white:png,w,h=image_data(path)
    key='BPImage-'+uuid.uuid4().hex
    def op(d):
        page=d[index]; rect=validate_rect(page,fit_rect(box,w/h))
        # Allocate image XObject in this PDF via a temporary page, then retain it
        # as a resource of the stamp appearance before the next garbage collection.
        scratch=d.new_page(width=100,height=100)
        if vector:
            with f.open(stream=vector_pdf,filetype='pdf') as src:
                sw,sh=src[0].rect.width,src[0].rect.height
                ix=scratch.show_pdf_page(scratch.rect,src,0,keep_proportion=False)
        else:
            ix=scratch.insert_image(scratch.rect,stream=png,keep_proportion=False)
            mask_type,mask=d.xref_get_key(ix,'SMask')
            for image_xref in [ix]+([int(mask.split()[0])] if mask_type=='xref' else []):
                if d.xref_get_key(image_xref,'Filter')[0]=='null':
                    d.update_stream(image_xref,d.xref_stream(image_xref),compress=True)
        d.delete_page(len(d)-1)
        page=d[index]; a=page.add_stamp_annot(rect,stamp=0)
        a.set_rect(rect)
        a.set_info(subject=PREFIX,content=name or (Path(path).stem if path is not None else 'Signature'),title='Bayspair PDF Editor')
        d.xref_set_key(a.xref,'NM',f.get_pdf_str(key))
        d.xref_set_key(a.xref,'Name','/Image')
        ap=d.get_new_xref()
        d.update_object(ap,f'<< /Type /XObject /Subtype /Form /FormType 1 /BBox [0 0 1 1] /Matrix [1 0 0 1 0 0] /Resources << /XObject << /Im0 {ix} 0 R >> >> >>')
        d.update_stream(ap,(f'q {1/sw:.10f} 0 0 {1/sh:.10f} 0 0 cm /Im0 Do Q'.encode() if vector else b'q 1 0 0 1 0 0 cm /Im0 Do Q'))
        if vector:
            source_xref=d.get_new_xref();d.update_object(source_xref,'<< >>')
            d.update_stream(source_xref,source,compress=True)
            d.xref_set_key(a.xref,'ScarlessSignatureSVGSource',f'{source_xref} 0 R')
        d.xref_set_key(a.xref,'AP',f'<< /N {ap} 0 R >>')
        _set_opacity(d,a,opacity)
        # Annotation stays printable and independently editable; never call update()
        # on the custom appearance, which would replace it with a stock stamp.
    pdf.change(op)
    return key


def _set_opacity(doc,a,value):
    if not math.isfinite(value) or not 0 <= value <= 1:raise ValueError('Invalid opacity.')
    # Apply opacity in the custom appearance itself (MuPDF does not apply CA
    # automatically to custom stamp appearances). Keep the source XObject intact.
    ap=int(doc.xref_get_key(a.xref,'AP/N')[1].split()[0])
    stream=doc.xref_stream(ap)
    prefix=b'q /ScarlessOpacity gs '
    if stream.startswith(prefix):stream=stream[len(prefix):-2]
    doc.xref_set_key(ap,'Resources/ExtGState/ScarlessOpacity',f'<< /Type /ExtGState /ca {value:.6f} /CA {value:.6f} >>')
    doc.update_stream(ap,prefix+stream+b' Q')
    doc.xref_set_key(a.xref,'ScarlessOpacity',str(float(value)))
    f.TOOLS.store_shrink(100)

def object_opacity(page,key):
    a=get_object(page,key)
    typ,value=page.parent.xref_get_key(a.xref,"ScarlessOpacity")
    return float(value) if typ in ("int","float") else 1.0

def set_object_opacity(pdf,index,key,value):
    def op(d):
        page=d[index];a=get_object(page,key)
        if is_shape(a):raise ValueError('Select a stamp.')
        _set_opacity(d,a,value)
    pdf.change(op)


def template_vector(page,key):
    from signature_vector import is_vector_signature
    a=get_object(page,key)
    typ,value=page.parent.xref_get_key(a.xref,'ScarlessSignatureSVGSource')
    if typ=='xref':return page.parent.xref_stream(int(value.split()[0]))
    typ,value=page.parent.xref_get_key(a.xref,'ScarlessSignatureSVG')
    if typ=='string':
        data=value.encode('utf-8')
        if is_vector_signature(data):return data
    return None


def template_png(page, key):
    """Recover the original stamp image and alpha, not a screenshot of the page."""
    a = get_object(page, key)
    if is_shape(a):
        raise ValueError('Select an image or signature, not a shape.')
    doc = page.parent
    def reference(xref, name):
        kind, value = doc.xref_get_key(xref, name)
        return int(value.split()[0]) if kind == 'xref' else None
    ap = reference(a.xref, 'AP/N')
    ix = reference(ap, 'Resources/XObject/Im0') if ap else None
    if ix is None or doc.xref_get_key(ix, 'Subtype')[1] != '/Image':
        raise ValueError('This stamp does not contain a reusable Bayspair image.')
    pix = f.Pixmap(doc, ix)
    if pix.colorspace is None:
        raise ValueError('Unsupported stamp image.')
    if pix.colorspace.n not in (1, 3):
        pix = f.Pixmap(f.csRGB, pix)
    mask = reference(ix, 'SMask')
    if mask:
        if pix.alpha:
            pix = f.Pixmap(pix, 0)
        pix = f.Pixmap(pix, f.Pixmap(doc, mask))
    return pix.tobytes('png')


def nudge_rect(page,box,dx,dy):
    """Move in visible page coordinates; clamp to page and preserve size."""
    r=f.Rect(box)*page.rotation_matrix;b=page.rect
    dx=max(b.x0-r.x0,min(b.x1-r.x1,dx));dy=max(b.y0-r.y0,min(b.y1-r.y1,dy))
    return (r+(dx,dy,dx,dy))*page.derotation_matrix


def move_object(pdf,index,key,box):
    def op(d):
        p=d[index]; a=get_object(p,key); r=validate_rect(p,box)
        if is_shape(a): set_shape_rect(a,r)
        else:
            a.set_rect(r)
            # Drop the old scaled annotation appearance cache before repainting.
            f.TOOLS.store_shrink(100)
    pdf.change(op)


def delete_object(pdf,index,key):
    def op(d):
        p=d[index]; p.delete_annot(get_object(p,key))
    pdf.change(op)


def preview(page,key,scale=2):
    a=get_object(page,key)
    return a.get_pixmap(matrix=f.Matrix(scale,scale),alpha=True)


def add_shape(pdf,index,box,kind,fill=(1,1,1),stroke=None,width=1,opacity=1):
    """Standard vector annotation, independently editable and printable."""
    if kind not in ('rectangle','ellipse'):raise ValueError('Unknown shape.')
    if fill is None and stroke is None:raise ValueError('Choose a fill or outline.')
    if not 0 < opacity <= 1 or not 0 < width <= 20:raise ValueError('Invalid shape style.')
    key='BPShape-'+uuid.uuid4().hex
    def op(d):
        page=d[index];r=validate_rect(page,box)
        a=page.add_rect_annot(r) if kind=='rectangle' else page.add_circle_annot(r)
        a.set_info(subject=SHAPE_PREFIX,content=kind.title(),title='Bayspair PDF Editor')
        d.xref_set_key(a.xref,'NM',f.get_pdf_str(key))
        a.set_colors(stroke=stroke if stroke is not None else [],fill=fill if fill is not None else [])
        a.set_border(width=width if stroke is not None else 0)
        a.update(opacity=opacity)
        set_shape_rect(a,r)
    pdf.change(op)
    return key


def set_shape_rect(a,outer):
    # MuPDF's setter accepts the inner rectangle and expands it by /RD.
    # Compensate so repeated arrow-key nudges do not grow the object.
    margin=max(1.,float(a.border.get('width',0))/2)
    inner=f.Rect(outer)+(margin,margin,-margin,-margin)
    if inner.width<1 or inner.height<1:raise ValueError('Shape is too small for its outline width.')
    a.set_rect(inner);a.update()
    if any(abs(x-y)>.03 for x,y in zip(a.rect,outer)):
        raise ValueError('Shape placement could not be verified.')
