# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Opt-in clipboard transformations; original text is never modified."""
import re
from pathlib import Path
from functools import lru_cache

MODES = (
    ('original', 'Original (keep line breaks)'),
    ('join', 'Remove line breaks'),
    ('space', 'Line breaks to spaces'),
    ('english_auto', 'English / paper - Auto'),
    ('english_aggressive', 'English / paper - Aggressive'),
    ('english_single', 'English / paper - Single paragraph'),
    ('english', 'English / paper - Conservative'),
    ('japanese', 'Japanese / patent (remove inter-character gaps)'),
    ('auto', 'Smart auto (English + Japanese)'),
)
LABELS = dict(MODES)
# Include kana, CJK unified/compatibility ideographs, common Japanese marks.
_CJK = r'\u3040-\u30ff\u31f0-\u31ff\u3400-\u9fff\uf900-\ufaff\U00020000-\U000323af\uff66-\uff9f々〆〇ー'
_JP = _CJK + r'、。・「」『』【】（）［］！？：；〈〉《》'
_JP_GAP = re.compile(r'(?<=['+_JP+r'])[ \t\u00a0\u2000-\u200b\u3000]+(?=['+_JP+r'])')
# Avoid joining conventional compounds with recognizable prefixes. This is a
# heuristic, not a dictionary or language-model correction.
_KEEP = {'anti','co','cross','double','ex','half','high','inter','intra','low','multi','non','one','post','pre','pro','re','self','single','sub','two','well','whole','long','short','real','time','cell','gene','protein','dose','site','patient','tissue','age','drug','genome','rna','dna'}
_WRAP = re.compile(r'(?P<left>[A-Za-z][A-Za-z0-9*]*)(?P<mark>[-\u2010\u00ad])[ \t]*\n[ \t]*(?P<right>[A-Za-z0-9][A-Za-z0-9*]*)')
# Small explicit vocabulary for common scientific line-break errors, not an online dictionary.
_JOIN_WORDS = {'protein','proteins','proteinaceous','proteome','proteomics','proliferation','proliferative','progenitor','progenitors','promoter','promoters','protocol','protocols','process','processing','production','productive','precursor','precursors','reaction','reactions','receptor','receptors','recombination','integration','differentiation','expression','inhibition','random','genome','genomic','sequence','sequencing','pluripotent','pluripotency'}

def _prefer_join(a,b,mark):
    if mark=='\u00ad':return True
    if (a+b).lower() in _JOIN_WORDS:return True
    if a.isupper() or b[0].isupper() or any(c.isdigit() or c=='*' for c in a+b):return False
    return a.lower() not in _KEEP and len(a)>=2

from dataclasses import dataclass
@dataclass(frozen=True)
class HyphenChoice:
    key: int
    start: int
    end: int
    joined: str
    retained: str
    join: bool
    hyphen: str = ''

@lru_cache(maxsize=1)
def _dictionary():
    path=Path(__file__).with_name('smart_copy_words.txt')
    return set(path.read_text(encoding='utf-8').splitlines()) | _JOIN_WORDS

def _normalize(text):
    text=re.sub(r'[^\S\n\r\u2028\u2029]+',' ',text)
    text=re.sub(r' +(?=[,.;:!?\)\]])','',text)
    return re.sub(r'(?<=[\n\u2028\u2029]) +| +(?=[\n\u2028\u2029])','',text).strip(' ')

def _missing_join(a,b):
    words=_dictionary();a=a.lower();b=b.lower()
    return len(a)>=2 and len(b)>=2 and a+b in words and (a not in words or b not in words)

def _join_lines(text,separator):
    # Only remove whitespace adjacent to line breaks; retain in-line spacing.
    return re.sub(r'[ \t\u00a0\u3000]*\n+[ \t\u00a0\u3000]*',separator,text)

def _mixed_join_safe(text):
    # Look at the untouched neighboring characters (no consumption of words).
    def fix(m):
        a=text[m.start()-1] if m.start()>0 else ''
        b=text[m.end()] if m.end()<len(text) else ''
        if not a or not b:return ''
        if re.fullmatch('['+_JP+']',a) or re.fullmatch('['+_JP+']',b):return ''
        return ' '
    return re.sub(r'[ \t\u00a0\u3000]*\n+[ \t\u00a0\u3000]*',fix,text)

# These markers deliberately occupy one code point, matching original LF offsets.
LINE_BREAKS={'\n':'Join lines','\u2028':'Keep line break','\u2029':'Keep paragraph break'}
ENGLISH_MODES=('english','english_auto','english_aggressive','english_single')
SMART_MODES=ENGLISH_MODES+('japanese','auto')

def mode_boundaries(text,mode):
    if mode=='english_single':return text.replace('\u2028','\n').replace('\u2029','\n')
    if mode=='english_aggressive':return text.replace('\u2028','\n')
    return text

@dataclass(frozen=True)
class BreakChoice:
    offset: int
    separator: str
    before: str
    after: str

def break_choices(text):
    """Stable source offsets (not result offsets) for all geometric boundaries."""
    matches=list(re.finditer(r'[\n\u2028\u2029]',text))
    result=[]
    for i,m in enumerate(matches):
        left=matches[i-1].end() if i else 0
        right=matches[i+1].start() if i+1<len(matches) else len(text)
        result.append(BreakChoice(m.start(),m.group(),text[left:m.start()],text[m.end():right]))
    return result

def apply_break_choices(text,decisions=None):
    if not decisions:return text
    return ''.join(decisions.get(i,c) if c in LINE_BREAKS and decisions.get(i,c) in LINE_BREAKS else c for i,c in enumerate(text))

def review_copy(text,mode='original',decisions=None,prepared=False):
    """Return clean text and offsets of reviewable line-end hyphens (Python indices).
    Hard hyphens are always reviewable; soft hyphens are unambiguous.
    Decisions are keyed by original match order, not by the changing result offset.
    """
    if mode not in LABELS:raise ValueError('Unknown copy mode: '+str(mode))
    if mode=='original':return text.replace('\u2029','\n').replace('\u2028','\n'),[]
    text=text.replace('\r\n','\n').replace('\r','\n')
    if mode=='join':return _normalize(_join_lines(text.replace('\u2029','\n').replace('\u2028','\n'),'')),[]
    if mode=='space':return _normalize(_join_lines(text.replace('\u2029','\n').replace('\u2028','\n'),' ')),[]
    if not prepared:text=mode_boundaries(text,mode)
    candidates=[]; decisions=decisions or {}
    # Mark candidates with a delimiter absent from the source, then locate them
    # after whitespace cleanup. The actual words remain in place during cleanup.
    marker='\ue000'
    while marker in text:marker+='\ue001'
    if mode in ENGLISH_MODES or mode=='auto':
        pattern=re.compile(r'(?P<left>[A-Za-z][A-Za-z0-9*]*)(?P<mark>[-\u2010\u00ad])?[ \t]*\n[ \t]*(?P<right>[A-Za-z0-9][A-Za-z0-9*]*)')
        def fix(m):
            a,b,mark=m['left'],m['right'],m['mark']
            if mark=='\u00ad':return a+b
            if not mark and not _missing_join(a,b):return m.group()
            key=len(candidates);join=decisions.get(key,_prefer_join(a,b,mark) if mark else True)
            retained=a+(mark or ' ')+b;hyphen=a+'-'+b if not mark else ''
            candidates.append((a+b,retained,join,hyphen))
            word=a+b if join is True else hyphen if join=='hyphen' else a+'\u2028'+b if join=='line' else retained
            return marker+word+marker
        text=pattern.sub(fix,text).replace('\u00ad','')
    text=_join_lines(text,' ') if mode in ENGLISH_MODES else _JP_GAP.sub('',_mixed_join_safe(text))
    text=_normalize(text).replace('\u2029','\n\n').replace('\u2028','\n')
    if not candidates:return text,[]
    parts=text.split(marker);out=parts[0];choices=[]
    for key,(joined,retained,join,hyphen) in enumerate(candidates):
        word=parts[2*key+1];start=len(out);out+=word
        choices.append(HyphenChoice(key,start,len(out),joined,retained,join,hyphen));out+=parts[2*key+2]
    return out,choices

def clean_copy(text,mode='original'):
    return review_copy(text,mode)[0]
