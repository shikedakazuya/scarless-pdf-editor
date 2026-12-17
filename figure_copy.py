# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Experimental, independent SVG figure workspace; never changes the source PDF."""
import re
import copy
import math
import xml.etree.ElementTree as ET
import pymupdf as fitz
from figure_geometry import Geometry,intersect,contains,numbers,matrix
from fontTools.misc.transform import Identity

SVG='http://www.w3.org/2000/svg'
XLINK='http://www.w3.org/1999/xlink'
ET.register_namespace('',SVG)
ET.register_namespace('xlink',XLINK)
ET.register_namespace('inkscape','http://www.inkscape.org/namespaces/inkscape')
def tag(n):return '{'+SVG+'}'+n
def local(e):return e.tag.rsplit('}',1)[-1]
DRAWABLE={'path','use','image','text','rect','ellipse','circle','line','polyline','polygon'}
RESOURCE={'defs','clipPath','mask','pattern','symbol','marker','linearGradient','radialGradient','filter'}
DOI_RE=re.compile(r'10\.\d{4,9}/[-._;()/:A-Z0-9]+',re.I)

def doi_candidates(doc):
    # Do not read bibliography pages, or send document text to external services.
    meta=doc.metadata or {}; raw='\n'.join(str(meta.get(k,'') or '') for k in ('subject','keywords','title'))
    if len(doc):raw+='\n'+doc[0].get_text()
    found=[]
    for m in DOI_RE.finditer(raw):
        doi=m.group().rstrip('.,;:')
        while doi.endswith(')') and doi.count(')')>doi.count('('):doi=doi[:-1]
        if doi.lower() not in [v.lower() for v in found]:found.append(doi)
    return found

def extract_svg(doc,index,rect):
    page=doc[index];r=fitz.Rect(rect)&(page.rect*page.derotation_matrix)
    if r.is_empty or r.width<2 or r.height<2:raise ValueError('Select a larger figure region.')
    # Retain source resources, rotation, fonts and paths on a private page copy.
    with fitz.open() as temp:
        temp.insert_pdf(doc,from_page=index,to_page=index,annots=False,links=False,widgets=False)
        p=temp[0];box=p.cropbox; p.set_cropbox(fitz.Rect(r.x0+box.x0,r.y0+box.y0,r.x1+box.x0,r.y1+box.y0))
        return p.get_svg_image(text_as_path=True)

CITATION_PRESETS={
    'Presentation': '{author}, {journal} ({year}){figure_suffix}',
    'Detailed': '{author}, {journal} ({year}), {volume}, {pages}. doi:{doi}{figure_suffix}',
    'Full reference': '{authors}. {title}. {journal_full} {volume}, {pages} ({year}). https://doi.org/{doi}{figure_suffix}',
}
CITATION_FIELDS=('author','first_author','first_author_initials','authors','journal','journal_full','year','volume','issue','pages','doi','pmid','title','figure','figure_suffix')

def citation_fields(message,doi='',figure='',pmid=''):
    authors=message.get('author') or [];first=authors[0] if authors else {}
    def name(a):return a.get('family') or a.get('name') or ''
    def initials(a):return ' '.join(part[0]+'.' for part in re.findall(r"[\w]+",a.get('given','')) if part)
    def full(a):return ' '.join(x for x in (name(a),initials(a)) if x)
    first_name=name(first) or 'Unknown author'
    parts=message.get('published',{}).get('date-parts') or message.get('issued',{}).get('date-parts') or [[]]
    return {'author':first_name+(' et al.' if len(authors)>1 else ''),'first_author':first_name,'first_author_initials':full(first) or first_name,
            'authors':', '.join(full(a) for a in authors) or first_name,'journal':(message.get('short-container-title') or message.get('container-title') or [''])[0],
            'journal_full':(message.get('container-title') or message.get('short-container-title') or [''])[0],
            'year':str(parts[0][0]) if parts[0] else 'n.d.','volume':str(message.get('volume','') or ''),'issue':str(message.get('issue','') or ''),
            'pages':str(message.get('page') or message.get('article-number') or ''),'doi':doi or message.get('DOI',''),'pmid':pmid,'title':(message.get('title') or [''])[0],'figure':figure,'figure_suffix':(', Fig. '+figure) if figure else ''}

def format_citation(template,fields):
    # Only named placeholders; never interpret arbitrary Python formatting expressions.
    return re.sub(r'\{([a-z_]+)\}',lambda m:str(fields.get(m.group(1),m.group(0))),template).strip()

def compact_citation(message,doi):
    f=citation_fields(message,doi);details=', '.join(f[x] for x in ('volume','pages') if f[x])
    return f"{f['author']}, {f['journal']} ({f['year']})"+(f', {details}' if details else '')+f'. doi:{doi}'

class Figure:
    def __init__(self,svg):
        self.root=ET.fromstring(svg);self.undo=[];self.serial=0
        self._index(self.root);self._refresh();self._prune_outside();self._refresh()
    def clone(self):
        result=copy.copy(self);result.root=copy.deepcopy(self.root);result.undo=[];result._refresh();return result
    def _id(self,e):
        self.serial+=1;e.set('data-bp-object',str(self.serial));return str(self.serial)
    def _index(self,parent):
        # Group adjacent glyphs with the same baseline into a text run. Other
        # paint operations remain individual; clipping and resource trees stay intact.
        previous=None;key=None;last=None
        for e in list(parent):
            kind=local(e)
            if kind in RESOURCE:previous=None;key=None;continue
            if kind=='use' and e.get('data-text') is not None:
                mat=e.get('transform','');vals=numbers(mat)
                style=tuple(sorted((k,v) for k,v in e.attrib.items() if k not in ('transform','data-text','id','{'+XLINK+'}href','href')))
                if len(vals)==6:
                    a,b,c,d,x,y=vals;em=max(math.hypot(a,b),.01);baseline=round((-b*x+a*y)/em,2);position=(a*x+b*y)/em
                    k=(tuple(vals[:4]),baseline,style);gap=last is not None and abs(position-last)>2*em
                else:k=(mat,style);position=0;gap=False
                if previous is None or key!=k or gap:
                    previous=ET.Element(tag('g'));parent.insert(list(parent).index(e),previous);self._id(previous);key=k
                parent.remove(e);previous.append(e);last=position;continue
            previous=None;key=None
            if kind in DRAWABLE:self._id(e)
            elif len(e):self._index(e)
    def _refresh(self):
        self.x,self.y,self.width,self.height=map(float,self.root.get('viewBox').split());self.geometry=Geometry(self.root)
    def _prune_outside(self):
        keys={k for k,b in self.geometry.bounds.items() if b is None and k not in self.geometry.unknown}
        self._remove(keys)
    def _remove(self,keys):
        for parent in self.root.iter():
            for e in list(parent):
                if e.get('data-bp-object') in keys:parent.remove(e)
    def bounds(self,key):return self.geometry.bounds.get(key)
    def select_box(self,rect,contained=False,tolerance=0):
        r=tuple(rect);t=max(0,float(tolerance));r=(r[0]-t,r[1]-t,r[2]+t,r[3]+t)
        test=contains if contained else intersect
        return [k for k,_ in self.objects() if self.bounds(k) is not None and test(r,self.bounds(k))]
    def select_point(self,x,y,tolerance=2):
        # Exact hits take precedence over nearby objects; compact text labels
        # should remain selectable over large background/plot paths.
        rows=self.objects();exact=[(k,l) for k,l in rows if self.bounds(k) is not None and contains(self.bounds(k),(x,y,x,y))]
        candidates=exact or [(k,l) for k,l in rows if self.bounds(k) is not None and intersect((x-tolerance,y-tolerance,x+tolerance,y+tolerance),self.bounds(k))]
        if not candidates:return []
        if exact:
            texts=[k for k,l in candidates if l.startswith('Text:')]
            if texts:return texts[-1:]
            return [candidates[-1][0]]
        def distance(row):
            a,b,c,d=self.bounds(row[0]);return (max(a-x,0,x-c)**2+max(b-y,0,y-d)**2,0 if row[1].startswith('Text:') else 1)
        return [min(reversed(candidates),key=distance)[0]]
    def kind(self,key):
        return next((('Text' if label.startswith('Text:') else label) for k,label in self.objects() if k==key),'')
    def likely_panel_labels(self):
        return [k for k,l in self.objects() if re.fullmatch(r'Text: [a-zA-Z]',l.strip())]
    def keep(self,keys):
        if keys:self.remove(set(k for k,_ in self.objects())-set(keys))
    def crop(self,rect,padding=0):
        r=intersect(tuple(rect),(self.x,self.y,self.x+self.width,self.y+self.height))
        if not r or r[2]-r[0]<1 or r[3]-r[1]<1:return False
        self.snapshot();self._clip_existing(r);self._set_view((r[0]-padding,r[1]-padding,r[2]+padding,r[3]+padding));self._prune_outside();self._refresh();return True
    def _clip_existing(self,r):
        self.serial+=1;cid='bp_crop_'+str(self.serial)
        defs=ET.SubElement(self.root,tag('defs'));clip=ET.SubElement(defs,tag('clipPath'),{'id':cid,'clipPathUnits':'userSpaceOnUse'});ET.SubElement(clip,tag('rect'),{'x':str(r[0]),'y':str(r[1]),'width':str(r[2]-r[0]),'height':str(r[3]-r[1])})
        children=[e for e in self.root if local(e) not in RESOURCE];group=ET.SubElement(self.root,tag('g'),{'clip-path':'url(#'+cid+')'})
        for e in children:self.root.remove(e);group.append(e)
    def _set_view(self,r):
        x,y,x1,y1=r;w,h=x1-x,y1-y
        self.root.set('viewBox',f'{x} {y} {w} {h}');self.root.set('width',str(w));self.root.set('height',str(h));self._refresh()
    def trim(self,padding=2):
        # Render a small preview to ignore white backgrounds, without rasterizing export.
        scale=min(2,1200/max(self.width,self.height));pix=self.render(scale);buf=pix.samples
        # Premultiplied RGBA: visible nonwhite if alpha exceeds any color channel.
        x0,y0,x1,y1=pix.width,pix.height,-1,-1
        for y in range(pix.height):
            for x in range(pix.width):
                i=(y*pix.width+x)*4;r,g,b,a=buf[i:i+4]
                if a-min(r,g,b)>0:x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y)
        if x1<0:return False
        return self.crop((self.x+(x0-1)/scale,self.y+(y0-1)/scale,self.x+(x1+2)/scale,self.y+(y1+2)/scale),padding)
    def objects(self):
        rows=[]
        for e in self.root.iter():
            k=e.get('data-bp-object')
            if not k or (self.geometry.bounds.get(k) is None and k not in self.geometry.unknown):continue
            text=''.join(x.get('data-text','') for x in e.iter()) or (e.text or '')
            kind=local(e);ref=self.geometry.ids.get((e.get('{'+XLINK+'}href') or e.get('href') or '').lstrip('#')) if kind=='use' else None
            if ref is not None and any(local(c)=='image' for c in ref.iter()):kind='image'
            label=('Text: '+text[:100]) if text else kind.title()
            rows.append((k,label))
        return rows
    def snapshot(self):self.undo.append(ET.tostring(self.root,encoding='utf-8'));self.undo=self.undo[-20:]
    def remove(self,keys):
        keys=set(keys)
        if not keys:return
        self.snapshot()
        self._remove(keys);self._refresh()
    def move(self,keys,dx,dy):
        """Translate selected vector elements in document coordinates, preserving SVG resources."""
        keys=set(keys);edits=[]
        def walk(parent,transform):
            for e in parent:
                if local(e) in RESOURCE:continue
                if e.get('data-bp-object') in keys:
                    inverse=transform.inverse();a=inverse.transformPoint((0,0));b=inverse.transformPoint((dx,dy))
                    edits.append((e,f'translate({b[0]-a[0]:.9g} {b[1]-a[1]:.9g}) '+e.get('transform','')))
                else:walk(e,transform.transform(matrix(e.get('transform'))))
        if not keys or not (dx or dy):return False
        walk(self.root,matrix(self.root.get('transform')))
        if not edits:return False
        self.snapshot()
        for e,value in edits:e.set('transform',value.strip())
        self._refresh();return True
    def restore(self):
        if self.undo:self.root=ET.fromstring(self.undo.pop());self._refresh()
    def add_text(self,x,y,text,size=10,color='#20252b',family='sans-serif',italic=False,bold=False,anchor='start',snapshot=True):
        if not text.strip():return
        if snapshot:self.snapshot()
        e=ET.SubElement(self.root,tag('text'),{'x':str(x),'y':str(y),'font-size':str(size),'font-family':family,'fill':color,'font-style':'italic' if italic else 'normal','font-weight':'bold' if bold else 'normal','text-anchor':anchor});e.text=text;self._id(e);self._refresh()
    def add_footer(self,text,size=10,color='#20252b',family='sans-serif',italic=False,bold=False,align='right'):
        if not text.strip():return
        self.snapshot();x,y,w,h=self.x,self.y,self.width,self.height;self._clip_existing((x,y,x+w,y+h))
        # Wrap using a conservative width estimate, keeping citation inside the export.
        import textwrap
        limit=max(8,int((w-8)/(size*.65)));lines=textwrap.wrap(text,width=limit,break_long_words=True,break_on_hyphens=False)
        pad=4;line_h=size*1.35;self._set_view((x,y,x+w,y+h+len(lines)*line_h+2*pad))
        xx={'left':x+pad,'center':x+w/2,'right':x+w-pad}[align];anchor={'left':'start','center':'middle','right':'end'}[align]
        for i,line in enumerate(lines):self.add_text(xx,y+h+pad+size+i*line_h,line,size,color,family,italic,bold,anchor,snapshot=False)
    def add_shape(self,kind,rect,color='#cc3322',width=1.5):
        x0,y0,x1,y1=rect;self.snapshot()
        if kind=='rectangle':e=ET.SubElement(self.root,tag('rect'),{'x':str(min(x0,x1)),'y':str(min(y0,y1)),'width':str(abs(x1-x0)),'height':str(abs(y1-y0))})
        elif kind=='ellipse':e=ET.SubElement(self.root,tag('ellipse'),{'cx':str((x0+x1)/2),'cy':str((y0+y1)/2),'rx':str(abs(x1-x0)/2),'ry':str(abs(y1-y0)/2)})
        else:
            import math
            angle=math.atan2(y1-y0,x1-x0);l=min(8,math.hypot(x1-x0,y1-y0)/3)
            a=(x1-l*math.cos(angle-.5),y1-l*math.sin(angle-.5));b=(x1-l*math.cos(angle+.5),y1-l*math.sin(angle+.5))
            e=ET.SubElement(self.root,tag('path'),{'d':f'M{x0} {y0} L{x1} {y1} M{a[0]} {a[1]} L{x1} {y1} L{b[0]} {b[1]}'})
        e.set('fill','none');e.set('stroke',color);e.set('stroke-width',str(width));self._id(e);self._refresh()
    def svg(self,only=None):
        # Isolate selection for inspection. Do not mutate the editing tree.
        tree=ET.fromstring(ET.tostring(self.root));only=set(only) if only is not None else None
        for p in tree.iter():
            for e in list(p):
                k=e.get('data-bp-object')
                if k and only is not None and k not in only:p.remove(e)
        for e in tree.iter():e.attrib.pop('data-bp-object',None)
        return ET.tostring(tree,encoding='utf-8',xml_declaration=True)
    def render(self,scale=2,only=None):
        with fitz.open(stream=self.svg(only),filetype='svg') as d:
            return d[0].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=True)
    def pdf_bytes(self):
        with fitz.open(stream=self.svg(),filetype='svg') as d:return d.convert_to_pdf()


# Native PDF artwork is retained as a vector Form XObject on PDF export.
# The SVG representation of this engine is explicitly a raster preview.
def native_region(doc,index,rect):
    page=doc[index];r=fitz.Rect(rect)&(page.rect*page.derotation_matrix)
    if r.is_empty or min(r.width,r.height)<2:raise ValueError('Select a larger figure region.')
    with fitz.open() as src, fitz.open() as out:
        src.insert_pdf(doc,from_page=index,to_page=index,annots=False,links=False,widgets=False)
        p=src[0];p.set_rotation(0)
        q=out.new_page(width=r.width,height=r.height)
        q.show_pdf_page(q.rect,src,0,clip=r)
        return out.tobytes(garbage=4,deflate=True)

class NativeFigure(Figure):
    def __init__(self,data,raster=False):
        import base64
        self.native_data=data;self.raster=raster
        with fitz.open(stream=data,filetype='pdf') as d:
            p=d[0];w,h=p.rect.width,p.rect.height
            scale=min(600/72,5000/max(w,h))
            png=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=True).tobytes('png')
        uri='data:image/png;base64,'+base64.b64encode(png).decode('ascii')
        super().__init__(f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><image x="0" y="0" width="{w}" height="{h}" xlink:href="{uri}"/></svg>')
        self.artwork=self.objects()[0][0]
    def move(self,keys,dx,dy):
        if self.artwork in keys and not self.raster:raise ValueError('Native artwork cannot be moved independently. Use Editable SVG or Raster.')
        return super().move(keys,dx,dy)
    def pdf_bytes(self,only=None):
        if self.raster:
            with fitz.open(stream=self.svg(only),filetype='svg') as d:return d.convert_to_pdf()
        tree=copy.deepcopy(self.root);image=next((e for e in tree.iter() if e.get('data-bp-object')==self.artwork),None)
        # Crop wrappers intersect the original artwork; preserve their clip bounds.
        region=self.bounds(self.artwork) if image is not None else None
        for parent in tree.iter():
            for e in list(parent):
                k=e.get('data-bp-object')
                if k and (k==self.artwork or (only is not None and k not in only)):parent.remove(e)
        with fitz.open() as out,fitz.open(stream=self.native_data,filetype='pdf') as src:
            p=out.new_page(width=self.width,height=self.height)
            if region and (only is None or self.artwork in only):
                r=fitz.Rect(region)&src[0].rect
                if not r.is_empty:p.show_pdf_page(r-(self.x,self.y,self.x,self.y),src,0,clip=r)
            with fitz.open(stream=ET.tostring(tree),filetype='svg') as overlay:
                with fitz.open(stream=overlay.convert_to_pdf(),filetype='pdf') as ov:
                    p.show_pdf_page(p.rect,ov,0)
            return out.tobytes(garbage=4,deflate=True)
    def render(self,scale=2,only=None):
        with fitz.open(stream=self.pdf_bytes(only),filetype='pdf') as d:
            return d[0].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=True)

class EditableNativeFigure(NativeFigure):
    """Native PDF text removal without painting over underlying artwork."""
    def __init__(self,data):
        super().__init__(data)
        self.native_items={};self.deleted=set();self.native_history=[];self.native_types={}
        with fitz.open(stream=data,filetype='pdf') as d:
            for block in d[0].get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
                for line in block.get('lines',[]):
                    for span in line['spans']:
                        if not span['text'].strip():continue
                        r=fitz.Rect(span['bbox']) & d[0].rect
                        if r.is_empty:continue
                        key='native-text-'+str(len(self.native_items))
                        self.native_items[key]=(tuple(r),'Text: '+span['text']);self.native_types[key]='text'
            # Only expose independently removable, non-overlapping paint objects.
            for kind,rects in [('vector',[v['rect'] for v in d[0].get_drawings()]),('image',[v['bbox'] for v in d[0].get_image_info()])]:
                boxes=[fitz.Rect(v) for v in rects]
                for i,r in enumerate(boxes):
                    if r.is_empty or not d[0].rect.contains(r):continue
                    if any(i!=j and not (r & b).is_empty for j,b in enumerate(boxes)):continue
                    key='native-'+kind+'-'+str(i);self.native_items[key]=(tuple(r),'Image' if kind=='image' else 'Vector');self.native_types[key]=kind
    def clone(self):
        result=super().clone();result.deleted=set(self.deleted);result.native_history=[];return result
    def snapshot(self):
        super().snapshot();self.native_history.append(set(self.deleted));self.native_history=self.native_history[-20:]
    def restore(self):
        if self.undo:
            self.deleted=self.native_history.pop();super().restore()
    def bounds(self,key):
        if key in getattr(self,'native_items',{}):
            if key in self.deleted:return None
            return intersect(self.native_items[key][0],(self.x,self.y,self.x+self.width,self.y+self.height))
        return super().bounds(key)
    def objects(self):
        rows=super().objects()
        if not hasattr(self,'native_items'):return rows
        if not any(k==self.artwork for k,l in rows):return rows
        return rows+[(k,l) for k,(r,l) in self.native_items.items() if self.bounds(k) is not None]
    def remove(self,keys):
        keys=set(keys)
        if not keys:return
        self.snapshot();self.deleted.update(keys & self.native_items.keys());self._remove(keys);self._refresh()
    def move(self,keys,dx,dy):
        if set(keys)&self.native_items.keys():raise ValueError('Native elements can be removed, but moving them is not yet supported.')
        return super().move(keys,dx,dy)
    def keep(self,keys):
        if set(keys)&self.native_items.keys() and self.artwork not in keys:
            raise ValueError('Keep only native elements is not supported. Use Editable SVG.')
        super().keep(keys)
    def pdf_bytes(self,only=None):
        if only is not None and set(only)&self.native_items.keys():
            only=set(only)|{self.artwork}
        if not self.deleted:return super().pdf_bytes(only)
        with fitz.open(stream=self.native_data,filetype='pdf') as d:
            p=d[0]
            for k in self.deleted:
                r=fitz.Rect(self.native_items[k][0]);kind=self.native_types[k]
                if kind=='text':r.y0+=r.height*.15;r.y1-=r.height*.15
                p.add_redact_annot(r,fill=False,cross_out=False)
                p.apply_redactions(images=1 if kind=='image' else 0,graphics=2 if kind=='vector' else 0,text=0 if kind=='text' else 1)
            edited=d.tobytes(garbage=4,deflate=True)
        clone=copy.copy(self);clone.native_data=edited
        return NativeFigure.pdf_bytes(clone,only)
    def svg(self,only=None):
        import base64
        with fitz.open(stream=self.pdf_bytes(only),filetype='pdf') as d:
            p=d[0];scale=min(600/72,5000/max(p.rect.width,p.rect.height));png=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=True).tobytes('png')
        uri=base64.b64encode(png).decode('ascii')
        return f'<svg xmlns="{SVG}" xmlns:xlink="{XLINK}" width="{self.width}" height="{self.height}"><image width="{self.width}" height="{self.height}" xlink:href="data:image/png;base64,{uri}"/></svg>'.encode()

def figure_engine(doc,index,rect,mode='auto'):
    if mode=='svg':return Figure(extract_svg(doc,index,rect)),'svg','Editable SVG: individual elements can be removed.'
    data=native_region(doc,index,rect)
    if mode=='native':return EditableNativeFigure(data),'native','Native PDF: remove text and isolated vector/image elements; complex artwork remains grouped.'
    if mode=='raster':return NativeFigure(data,True),'raster','Raster: original artwork is one image; added elements remain editable.'
    try:
        from PIL import Image,ImageChops,ImageStat
        candidate=Figure(extract_svg(doc,index,rect))
        scale=min(3,1400/max(candidate.width,candidate.height))
        with fitz.open(stream=data,filetype='pdf') as d:a=d[0].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        with fitz.open(stream=candidate.svg(),filetype='svg') as d:b=d[0].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        if (a.width,a.height)==(b.width,b.height):
            diff=ImageChops.difference(Image.frombytes('RGB',(a.width,a.height),a.samples),Image.frombytes('RGB',(b.width,b.height),b.samples))
            gray=diff.convert('L');hist=gray.histogram();bad=sum(hist[48:])/max(1,a.width*a.height)
            # Local tiles catch small black artifacts even when global error is low.
            worst=max(ImageStat.Stat(gray.crop((x,y,min(x+32,a.width),min(y+32,a.height)))).mean[0] for y in range(0,a.height,32) for x in range(0,a.width,32))
            if bad<.008 and worst<18:return candidate,'svg','Auto: editable SVG passed appearance comparison.'
    except Exception:pass
    return EditableNativeFigure(data),'native','Auto: native PDF with text and isolated object removal.'
