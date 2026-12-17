# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Selection helpers independent of Qt."""
import unicodedata

def line_indices(runs,items,k):
    key=runs[items[k][0]]['line_key']
    return [i for i,item in enumerate(items) if runs[item[0]]['line_key']==key]

def word_indices(runs,items,k):
    line=line_indices(runs,items,k)
    def cls(i):
        c=items[i][2]['c']
        if c.isspace():return 'space'
        # Japanese has no obligatory word separators; use script runs, not an entire mixed line.
        cp=ord(c[0]);
        if 0x3040<=cp<=0x309f:return 'hiragana'
        if 0x30a0<=cp<=0x30ff or 0xff66<=cp<=0xff9f:return 'katakana'
        if 0x3400<=cp<=0x9fff:return 'han'
        if c.isalnum() or c=='_' or unicodedata.category(c[0]).startswith('M'):return 'word'
        return 'punct'
    t=cls(k)
    if t=='punct':return [k]
    j=line.index(k);a=b=j
    while a>0 and line[a-1]==line[a]-1 and cls(line[a-1])==t:a-=1
    while b+1<len(line) and line[b+1]==line[b]+1 and cls(line[b+1])==t:b+=1
    return line[a:b+1]

def full_run(runs,selection):
    if not selection or len({i for i,j,c in selection})!=1:return None
    i=selection[0][0]
    if {j for _,j,c in selection}!=set(range(len(runs[i]['chars']))):return None
    return runs[i]

def short_tab(label,n=6):
    # Preserve dirty state even when the filename is abbreviated.
    dirty=' *' in label; name=label.split(' [Read-only]')[0].removesuffix(' *')
    return ('*' if dirty else '')+(name if len(name)<=n else name[:n-1]+'…')


def movable_run(runs,selection):
    """A contiguous selection within one native style run, not necessarily the whole run."""
    import pymupdf as f
    if not selection or len({i for i,j,c in selection})!=1:return None
    i=selection[0][0];indices=sorted({j for _,j,c in selection})
    if indices!=list(range(indices[0],indices[-1]+1)):return None
    r=runs[i]
    if len(indices)==len(r['chars']):return r
    chars=r['chars'][indices[0]:indices[-1]+1]
    if not chars or not any(not c.get('synthetic') and not c['c'].isspace() for c in chars):return None
    box=f.Rect(chars[0]['box'])
    for c in chars[1:]:box|=c['box']
    return dict(r,chars=chars,box=box,origin=f.Point(chars[0]['origin']))


def smart_gesture(control, shift, native_hit, within_selection=False):
    """Resolve modifiers at press time; ordinary selection never changes PDF content."""
    if control and shift:
        return 'move_partial' if native_hit and within_selection else 'select'
    if shift:
        return 'move_unit' if native_hit else 'select'
    if control:
        return 'edit_unit' if native_hit else 'blank_check'
    return 'select'


def unit_selection(items, k):
    """Choose just the clicked style run, not adjacent superscripts or other runs."""
    if k is None:return []
    return [item for item in items if item[0] == items[k][0]]
