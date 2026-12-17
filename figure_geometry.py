# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Conservative SVG paint bounds for the SVG subset emitted by MuPDF.
Bounds are in SVG user coordinates, not display pixels. Unsupported geometry
is retained and can still be selected through the object list.
"""
import math,re
from fontTools.misc.transform import Transform,Identity
from fontTools.pens.boundsPen import BoundsPen
from fontTools.svgLib.path import parse_path
import pymupdf as fitz

NUM=r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'
def numbers(s):return [float(v) for v in re.findall(NUM,s or '')]
def local(e):return e.tag.rsplit('}',1)[-1]
def matrix(s):
    result=Identity
    for name,args in re.findall(r'(\w+)\s*\(([^)]*)\)',s or ''):
        a=numbers(args)
        if name=='matrix' and len(a)==6:t=Transform(*a)
        elif name=='translate' and len(a) in (1,2):t=Identity.translate(a[0],a[1] if len(a)>1 else 0)
        elif name=='scale' and len(a) in (1,2):t=Identity.scale(a[0],a[-1])
        elif name=='rotate' and len(a) in (1,3):
            t=Identity.rotate(math.radians(a[0]))
            if len(a)==3:t=Identity.translate(*a[1:]).transform(t).translate(-a[1],-a[2])
        elif name=='skewX' and len(a)==1:t=Identity.skew(math.radians(a[0]),0)
        elif name=='skewY' and len(a)==1:t=Identity.skew(0,math.radians(a[0]))
        else:raise ValueError('Unsupported SVG transform')
        result=result.transform(t)
    return result

def union(a,b):
    if a is None:return b
    if b is None:return a
    return (min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3]))
def intersect(a,b):
    r=(max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3]))
    return r if r[0]<=r[2] and r[1]<=r[3] else None
def transform_box(r,t):
    pts=[t.transformPoint((x,y)) for x in (r[0],r[2]) for y in (r[1],r[3])]
    return (min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts),max(y for x,y in pts))
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and a[2]>=b[2] and a[3]>=b[3]
RESOURCE={'defs','clipPath','mask','pattern','symbol','marker','linearGradient','radialGradient','filter'}
XLINK='{http://www.w3.org/1999/xlink}href'
class Geometry:
    def __init__(self,root):
        self.ids={e.get('id'):e for e in root.iter() if e.get('id')};self.paths={};self.bounds={};self.unknown=set()
        self.view=tuple(numbers(root.get('viewBox')));x,y,w,h=self.view;self.view=(x,y,x+w,y+h)
        self.walk(root,Identity,{},self.view)
    def num(self,e,k,default=0):return float(e.get(k,default))
    def primitive(self,e):
        k=local(e);n=lambda x,d=0:self.num(e,x,d)
        if k=='path':
            d=e.get('d','')
            if d not in self.paths:
                p=BoundsPen(None);parse_path(d,p);self.paths[d]=p.bounds
            return self.paths[d]
        if k in ('rect','image'):
            x,y=n('x'),n('y');return x,y,x+n('width'),y+n('height')
        if k in ('circle','ellipse'):
            x,y=n('cx'),n('cy');rx,ry=n('r') if k=='circle' else n('rx'),n('r') if k=='circle' else n('ry');return x-rx,y-ry,x+rx,y+ry
        if k=='line':return min(n('x1'),n('x2')),min(n('y1'),n('y2')),max(n('x1'),n('x2')),max(n('y1'),n('y2'))
        if k in ('polyline','polygon'):
            p=numbers(e.get('points'));return min(p[::2]),min(p[1::2]),max(p[::2]),max(p[1::2])
        if k=='text':
            x,y=n('x'),n('y');size=n('font-size',10);family=e.get('font-family','sans-serif');style=e.get('font-style')=='italic';bold=e.get('font-weight')=='bold'
            prefix='ti' if family=='serif' else 'co' if family=='monospace' else 'he';font={'ti':('tiro','tiit','tibo','tibi'),'co':('cour','coit','cobo','cobi'),'he':('helv','heit','hebo','hebi')}[prefix][int(style)+2*int(bold)]
            width=fitz.get_text_length(''.join(e.itertext()),fontname=font,fontsize=size)*1.05
            if e.get('text-anchor')=='end':x-=width
            elif e.get('text-anchor')=='middle':x-=width/2
            return x,y-size,x+width,y+size*.3
        return None
    def paint(self,e,t,style,seen=()):
        if id(e) in seen:raise ValueError('recursive SVG reference')
        t=t.transform(matrix(e.get('transform')));k=local(e);style=dict(style)
        for a in ('stroke','stroke-width','stroke-linejoin','stroke-miterlimit','fill','display','visibility','opacity'):
            if a in e.attrib:style[a]=e.get(a)
        if style.get('display')=='none' or style.get('visibility')=='hidden' or style.get('opacity')=='0':return None
        if k=='use':
            ref=self.ids.get((e.get(XLINK) or e.get('href') or '').lstrip('#'))
            if ref is None:raise ValueError('missing SVG reference')
            return self.paint(ref,t.translate(self.num(e,'x'),self.num(e,'y')),style,seen+(id(e),))
        if k in ('g','svg','clipPath','symbol','a'):
            b=None
            for child in e:
                if local(child) not in RESOURCE:b=union(b,self.paint(child,t,style,seen+(id(e),)))
            return b
        b=self.primitive(e)
        if b is None:return None
        if style.get('stroke','none')!='none':
            pad=float(style.get('stroke-width','1'))/2
            # Miter joins can extend beyond the nominal stroke width.
            if style.get('stroke-linejoin')=='miter':pad*=min(10,float(style.get('stroke-miterlimit','4')))
            b=(b[0]-pad,b[1]-pad,b[2]+pad,b[3]+pad)
        return transform_box(b,t)
    def walk(self,e,t,style,clip):
        k=local(e)
        if k in RESOURCE:return
        try:
            tt=t.transform(matrix(e.get('transform')));st=dict(style)
            for a in ('stroke','stroke-width','stroke-linejoin','stroke-miterlimit','fill','display','visibility','opacity'):
                if a in e.attrib:st[a]=e.get(a)
            if clip is not None:
                match=re.fullmatch(r'url\(#([^)]*)\)',e.get('clip-path',''))
                if match and match[1] in self.ids:
                    c=self.paint(self.ids[match[1]],tt,{})
                    if c is not None:clip=intersect(clip,c)
            key=e.get('data-bp-object')
            if key:
                b=self.paint(e,t,style)
                self.bounds[key]=intersect(b,clip) if b is not None and clip is not None else None
            else:
                for child in e:self.walk(child,tt,st,clip)
        except (ValueError,TypeError,KeyError,IndexError,OverflowError,AssertionError):
            for child in e.iter():
                if child.get('data-bp-object'):self.unknown.add(child.get('data-bp-object'))
