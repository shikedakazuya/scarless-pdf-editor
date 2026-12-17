# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Conservative citation candidate review; no candidate is removed by default."""
import re
from dataclasses import dataclass

@dataclass(frozen=True)
class Citation:
    start: int
    end: int
    text: str
    kind: str

_NUM=r'\d{1,4}(?:\s*[-\u2013\u2014,;]\s*\d{1,4})*'
_BRACKET=re.compile(r'\[\s*'+_NUM+r'\s*\]|\(\s*'+_NUM+r'\s*\)')
_SUP=re.compile(r'[\u2070\u00b9\u00b2\u00b3\u2074-\u2079]+(?:[\s,\-\u2013]+[\u2070\u00b9\u00b2\u00b3\u2074-\u2079]+)*')

def candidates(raw, raised=()):
    found=[]
    def add(a,b,kind):
        if a==b or any(a<c.end and b>c.start for c in found):return
        found.append(Citation(a,b,raw[a:b],kind))
    for m in _BRACKET.finditer(raw):
        if re.fullmatch(r'\[\d{4}\]',m.group()) and not raw[:m.start()].split('\n')[-1].strip():continue
        if re.fullmatch(r'\(\d{2}\)',m.group()) and re.match(r'\s*(?:Abstract|Title|Applicant|Inventors?|International|Publication|Priority|Designated|Agent|Filing)\b',raw[m.end():],re.I):continue
        add(*m.span(),'Bracketed number (review)')
    def plausible(a,b):
        before=raw[:a].rstrip(); after=raw[b:]
        # Preserve numeric exponents, charged ions and obvious notation.
        if not before or before[-1].isdigit() or before[-1] in '+-^=×·':return False
        if after.startswith(('+','−','⁺','⁻','/')):return False
        if re.search(r'\b(?:Fig|Figure|Table|Eq|Equation|Scheme|Supplementary)\.?$',before,re.I):return False
        return True
    for m in _SUP.finditer(raw):
        if plausible(*m.span()):add(*m.span(),'Unicode superscript (review)')
    for a,b in raised:
        if re.fullmatch(_NUM,raw[a:b]) and plausible(a,b):add(a,b,'Raised number (review)')
    return sorted(found,key=lambda c:c.start)

def raised_ranges(runs,items):
    """Map MuPDF superscript-span flag to the same offsets as selection_text."""
    out=[];pos=0;prev=None;start=None
    for i,j,c in items:
        run=runs[i];line=run['line_key']
        if prev is not None and line!=prev:
            if start is not None:out.append((start,pos));start=None
            pos+=1
        raised=bool(run['flags']&1) and bool(re.fullmatch(r'[0-9,;\-\u2013\u2014 ]+',c['c']))
        if raised and start is None:start=pos
        if not raised and start is not None:out.append((start,pos));start=None
        pos+=len(c['c']);prev=line
    if start is not None:out.append((start,pos))
    return out

def remove_selected(raw,chosen):
    for c in sorted(chosen,key=lambda c:c.start,reverse=True):
        a=c.start;b=c.end
        if a and raw[a-1]==' ' and (b==len(raw) or raw[b:b+1] in ' .,;:!?)\n\u2028\u2029'):a-=1
        raw=raw[:a]+raw[b:]
    return raw
