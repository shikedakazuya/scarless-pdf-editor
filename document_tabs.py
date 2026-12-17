# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Independent per-document editor state and smart selection hit routing."""
from dataclasses import dataclass, field
from pathlib import Path
import re
from urllib.parse import urlsplit
import pymupdf as fitz
from text_layer import hit

@dataclass(eq=False)
class DocumentTab:
    pdf: object
    index: int = 0
    scale: float = 1.0
    fit: bool = True
    mode: str = 'view'
    layer_cache: dict = field(default_factory=dict)
    selection: set = field(default_factory=set)
    object_key: object = None
    scroll: tuple = (0, 0)
    pages: tuple = ()
    read_layout: str = 'continuous'
    workspace: str = 'view'
    @property
    def label(self):
        return (self.pdf.path.name if self.pdf.path else 'Untitled') + (' *' if self.pdf.dirty else '') + (' [Read-only]' if self.pdf.read_only_fonts else '')

def same_path(a,b):
    if not a or not b:return False
    try:return Path(a).samefile(b)
    except OSError:return Path(a).resolve()==Path(b).resolve()

def smart_target(page,items,point,ocr=False):
    """Return edit/add/blocked. Do not mistake images, stamps or links for blank paper."""
    point=fitz.Point(point)
    if not (page.rect*page.derotation_matrix).contains(point):return 'blocked',None
    for a in page.annots() or ():
        # Text markup lies over the very text we want to edit; stamps and notes do not.
        if a.type[0] not in (8,9,10,11) and a.rect.contains(point):return 'blocked',None
    for w in page.widgets() or ():
        if w.rect.contains(point):return 'blocked',None
    for link in page.get_links():
        if link['from'].contains(point):return 'blocked',None
    k=hit(items,point,2)
    if k is not None:return ('blocked',None) if ocr else ('edit',k)
    for image in page.get_image_info():
        if fitz.Rect(image['bbox']).contains(point):return 'blocked',None
    return 'add',None

# External link targets are restricted to web URLs; never launch embedded
# files or arbitrary executable protocols from a PDF.
_WEB=re.compile(r'(?:https?://|www\.)[^\s<>"\u3000]+',re.I)
def web_url(text,exact=False):
    m=_WEB.fullmatch(text.strip())
    if not m:return None
    url=m.group()
    if not exact:
        url=url.rstrip('.,;:!?\u3002\u3001')
        while url.endswith(')') and url.count(')')>url.count('('):url=url[:-1]
    if url.lower().startswith('www.'):url='https://'+url
    try:
        parsed=urlsplit(url)
        return url if parsed.scheme.lower() in ('http','https') and parsed.hostname else None
    except ValueError:return None

def page_web_links(page):
    """Unrotated page coordinates. Explicit PDF URI links beat detected text."""
    links=[]
    for link in page.get_links():
        if link.get('kind')==fitz.LINK_URI:
            url=web_url(link.get('uri',''),exact=True)
            if url:links.append((fitz.Rect(link['from'])*page.derotation_matrix,url))
    for word in page.get_text('words'):
        url=web_url(word[4]);r=fitz.Rect(word[:4])
        if url and not any(r.intersects(box) for box,_ in links):links.append((r,url))
    return links

def web_link_at(links,point):
    return next((url for box,url in links if box.contains(point)),None)
