# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Trace photographed ink into transparent, closed SVG Bezier outlines.
No network, no learned signature or invented strokes. Coordinates are photo-derived.
"""
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass
import re
import math
from PIL import Image, ImageOps, ImageFilter

MARKER = b'<!-- Scarless vector signature v1 -->'
MAX_SIDE = 1400

def load_photo(path):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
        return im

def ink_mask(im, threshold=38):
    if not 5 <= threshold <= 200: raise ValueError('Invalid ink threshold.')
    gray = ImageOps.grayscale(im)
    # Estimate local paper brightness using a reduced maximum-filtered image.
    # This suppresses broad illumination gradients while retaining pen-width variation.
    w,h=gray.size
    small=gray.resize((max(1,w//8),max(1,h//8)), Image.Resampling.BILINEAR)
    bg=small.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(2)).resize((w,h),Image.Resampling.BILINEAR)
    return Image.frombytes('L',(w,h),bytes(255 if (b-g)*255/max(b,1)>=threshold and g<246 else 0 for g,b in zip(gray.tobytes(),bg.tobytes())))

def outlines(mask):
    w,h=mask.size; data=mask.tobytes(); edges=defaultdict(set)
    for y in range(h):
        for x in range(w):
            i=y*w+x
            if not data[i]: continue
            if y==0 or not data[i-w]:edges[x,y].add((x+1,y))
            if x==w-1 or not data[i+1]:edges[x+1,y].add((x+1,y+1))
            if y==h-1 or not data[i+w]:edges[x+1,y+1].add((x,y+1))
            if x==0 or not data[i-1]:edges[x,y+1].add((x,y))
        if y%32==0 and len(edges)>200000:raise ValueError("Too much texture. Increase the ink threshold or crop the photograph.")
    if sum(map(len,edges.values()))>200000:raise ValueError('Too much texture. Increase the ink threshold or crop the photograph.')
    loops=[]
    while edges:
        start=next(iter(edges)); p=start; loop=[p]; prev=None
        while True:
            options=edges[p]
            if prev is None or len(options)==1:q=min(options)
            else:
                # Keep the ink on the right at diagonal contacts.
                dx,dy=p[0]-prev[0],p[1]-prev[1]
                q=max(options,key=lambda a: dx*(a[1]-p[1])-dy*(a[0]-p[0]))
            options.remove(q)
            if not options:del edges[p]
            if q==start:break
            loop.append(q);prev,p=p,q
        loops.append(loop)
    return loops

def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2

def simplify(points, eps):
    # Iterative Ramer-Douglas-Peucker, distance to segment, not infinite line.
    keep={0,len(points)-1};stack=[(0,len(points)-1)]
    while stack:
        i,j=stack.pop();a,b=points[i],points[j];dx=b[0]-a[0];dy=b[1]-a[1];den=dx*dx+dy*dy
        best=eps*eps;idx=None
        for k in range(i+1,j):
            x,y=points[k];t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/den)) if den else 0
            d=(x-a[0]-t*dx)**2+(y-a[1]-t*dy)**2
            if d>best:best=d;idx=k
        if idx is not None:keep.add(idx);stack.extend(((i,idx),(idx,j)))
    return [points[i] for i in sorted(keep)]

def orient_photo(im, degrees=0, flip=False):
    """Clockwise rotation from the original; quarter turns stay lossless."""
    degrees=degrees%360
    if degrees==0:out=im.copy()
    elif degrees==90:out=im.transpose(Image.Transpose.ROTATE_270)
    elif degrees==180:out=im.transpose(Image.Transpose.ROTATE_180)
    elif degrees==270:out=im.transpose(Image.Transpose.ROTATE_90)
    else:out=im.rotate(-degrees, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=(255,255,255))
    return ImageOps.mirror(out) if flip else out


def contains(poly,x,y):
    inside=False
    for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
        if (ay>y)!=(by>y) and x < (bx-ax)*(y-ay)/(by-ay)+ax:inside=not inside
    return inside


@dataclass(frozen=True)
class Element:
    # Each component has one outer contour and its own holes.
    contours: tuple
    bounds: tuple


def trace_elements(im, threshold=38, smoothing=0.8, min_area=5):
    if not 0<=smoothing<=3 or not 0<=min_area<=100:raise ValueError('Invalid tracing parameters.')
    loops=[p for p in outlines(ink_mask(im,threshold)) if len(p)>=4 and abs(area(p))>=min_area]
    if not loops:raise ValueError('No ink detected. Lower the threshold or choose another photo.')
    def bounds(p):return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)
    outer=[(p,bounds(p),area(p),[]) for p in loops if area(p)>0]
    outer.sort(key=lambda e:(e[1][1],e[1][0],e[2]))
    for p in loops:
        if area(p)>=0:continue
        # A hole belongs to the smallest surrounding positive contour.
        x,y=p[0]; candidates=[e for e in outer if e[1][0]<=x<=e[1][2] and e[1][1]<=y<=e[1][3] and contains(e[0],x+.01,y+.01)]
        if candidates:min(candidates,key=lambda e:e[2])[3].append(p)
    def smooth(p):
        if not smoothing:return tuple(p)
        k=max(range(1,len(p)),key=lambda i:(p[i][0]-p[0][0])**2+(p[i][1]-p[0][1])**2)
        q=simplify(p[:k+1],smoothing)+simplify(p[k:]+p[:1],smoothing)[1:-1]
        return tuple(q if len(q)>=3 else p)
    if not outer:raise ValueError('No ink detected.')
    return [Element(tuple((smooth(p),bool(smoothing)) for p in [o,*holes]),b) for o,b,_,holes in outer]


def element_path(element,x0=0,y0=0):
    def pt(p):return f'{p[0]-x0:.2f} {p[1]-y0:.2f}'
    def mid(a,b):return ((a[0]+b[0])/2,(a[1]+b[1])/2)
    paths=[]
    for p,rounded in element.contours:
        if not rounded:paths.append('M '+pt(p[0])+' L '+' '.join(map(pt,p[1:]))+' Z');continue
        parts=['M '+pt(mid(p[-1],p[0]))]
        for i,a in enumerate(p):parts.append('Q '+pt(a)+' '+pt(mid(a,p[(i+1)%len(p)])))
        paths.append(' '.join(parts)+' Z')
    return ' '.join(paths)


def elements_svg(elements,color='#161616'):
    if not re.fullmatch(r'#[0-9a-fA-F]{6}',color):raise ValueError('Invalid ink color.')
    if not elements:raise ValueError('No vector elements remain. Undo deletion or restore all.')
    x0=min(e.bounds[0] for e in elements)-2;y0=min(e.bounds[1] for e in elements)-2
    w=max(e.bounds[2] for e in elements)+2-x0;h=max(e.bounds[3] for e in elements)+2-y0
    # Keep v1 compatibility with saved signatures while exporting independent paths.
    paths=[element_path(e,x0,y0) for e in elements]
    if sum(map(len,paths))>2_000_000:raise ValueError('Trace too complex; adjust threshold or crop.')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'+MARKER.decode()+'\n'+''.join(f'<path fill="{color}" fill-rule="evenodd" d="{path}"/>\n' for path in paths)+'</svg>\n').encode('ascii')


def vectorize(im, threshold=38, smoothing=0.8, min_area=5, color='#161616'):
    return elements_svg(trace_elements(im,threshold,smoothing,min_area),color)


def is_vector_signature(data):
    if MARKER not in data[:512] or len(data)>=2_100_000:return False
    return bool(re.fullmatch(rb'<svg xmlns="http://www.w3.org/2000/svg" width="[0-9]+" height="[0-9]+" viewBox="0 0 [0-9]+ [0-9]+">\n<!-- Scarless vector signature v1 -->\n(?:<path fill="#[0-9a-fA-F]{6}" fill-rule="evenodd" d="[MQLZ0-9. -]+"/>\n)+</svg>\n',data))

class SignaturePhoto:
    """Working crop and orientation, with an untouched reset source."""
    def __init__(self, image):
        self.source=image.convert('RGB')
        self.source.thumbnail((MAX_SIDE,MAX_SIDE),Image.Resampling.LANCZOS)
        self.reset()

    def reset(self):
        self.base=self.source.copy();self.angle=0.0;self.flipped=False;self.is_cropped=False

    def render(self):
        image=ImageOps.mirror(self.base) if self.flipped else self.base
        if not self.angle%360:return image.copy()
        return image.rotate(-self.angle,Image.Resampling.BICUBIC,expand=True,fillcolor='white')

    def crop(self, box):
        image=self.render();w,h=image.size;a,b,c,d=box
        bounds=(max(0,min(w,math.floor(a*w))),max(0,min(h,math.floor(b*h))),max(0,min(w,math.ceil(c*w))),max(0,min(h,math.ceil(d*h))))
        if bounds[2]<=bounds[0] or bounds[3]<=bounds[1]:return False
        self.base=image.crop(bounds);self.angle=0.0;self.flipped=False;self.is_cropped=True
        return True
