# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Resolve local font faces, including TTC/OTC, without downloading fonts."""
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
import io, os, re, sys, unicodedata
import pymupdf as f
from fontTools.ttLib import TTFont, TTCollection
from fontTools import subset

EXTENSIONS={'.ttf','.otf','.ttc','.otc'}

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC',s.split('+')[-1]).casefold() if c.isalnum())

def serif(font,flags=0):
    n=norm(font)
    if any(x in n for x in ('gothic','ゴシック','sans','hei','黑体','メイリオ','meiryo')):return False
    return bool(flags&4 or any(x in n for x in ('mincho','明朝','serif','ming','song','宋','times','ryumin','hiramin','hira明')))

def roots(extra=()):
    home=Path.home()
    if sys.platform=='win32':
        system=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts';paths=[system,Path(os.environ.get('LOCALAPPDATA',str(home)))/'Microsoft/Windows/Fonts']
        # Installed fonts can point outside the conventional font folders.
        try:
            import winreg
            for hive in (winreg.HKEY_LOCAL_MACHINE,winreg.HKEY_CURRENT_USER):
                try:
                    with winreg.OpenKey(hive,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts') as key:
                        for i in range(winreg.QueryInfoKey(key)[1]):
                            _,value,_=winreg.EnumValue(key,i)
                            if isinstance(value,str):
                                p=Path(os.path.expandvars(value));paths.append(p if p.is_absolute() else system/p)
                except OSError:continue
        except ImportError:pass
    elif sys.platform=='darwin':paths=[Path('/System/Library/Fonts'),Path('/Library/Fonts'),home/'Library/Fonts']
    else:paths=[Path('/usr/share/fonts'),Path('/usr/local/share/fonts'),home/'.local/share/fonts',home/'.fonts']
    return [Path(x) for x in extra]+paths

@dataclass(frozen=True)
class Face:
    path: Path
    index: int
    names: tuple
    label: str
    style: str
    fs_type: int | None = None

@lru_cache(maxsize=2048)
def _faces(path,mtime):
    out=[]
    try:
        if path.suffix.lower() in ('.ttc','.otc'):
            collection=TTCollection(path,lazy=True); count=len(collection.fonts); collection.close()
        else:count=1
        for i in range(count):
            with TTFont(path,fontNumber=i,lazy=True) as ft:
                ns=ft['name']; names=[]
                for n in ns.names:
                    if n.nameID in (1,4,6,16,21):
                        try:names.append(n.toUnicode())
                        except Exception:pass
                label=ns.getDebugName(4) or ns.getDebugName(1) or path.stem
                style=ns.getDebugName(2) or ''
                out.append(Face(path,i,tuple(dict.fromkeys(names)),label,style,int(ft['OS/2'].fsType) if 'OS/2' in ft else None))
    except Exception:pass
    return tuple(out)

def faces(path):
    path=Path(path)
    return _faces(path,path.stat().st_mtime_ns)

def editable_embedding(bits):
    # Conservative policy: only explicit editable/installable outline embedding.
    # Old fonts with multiple permission bits are excluded rather than guessed.
    return bits is not None and not bits & ~0x030E and (bits & 0x000F) in (0,8) and not bits & 0x0200

def embedding_label(bits):
    if bits is None:return 'Unknown permission'
    if editable_embedding(bits):return 'Editable embedding' + (' / no subset' if bits & 0x0100 else '')
    if bits & 0x0200:return 'Bitmap only'
    if bits & 0x0004:return 'Preview / print only'
    return 'Restricted / unsupported'

def buffer_embedding(data):
    try:
        with TTFont(io.BytesIO(data),lazy=True) as ft:
            return int(ft['OS/2'].fsType) if 'OS/2' in ft else None
    except Exception:return None

def face_bytes(face):
    # Extract a single face from a collection; a TTC is not directly usable as a PDF font.
    with TTFont(face.path,fontNumber=face.index) as ft:
        # Respect embedding restrictions in OS/2 fsType; never distribute the font file itself.
        if not editable_embedding(int(ft['OS/2'].fsType) if 'OS/2' in ft else None):raise ValueError('Font is not licensed for editable outline embedding, or permission is unknown.')
        if face.path.suffix.lower() not in ('.ttc','.otc'):return face.path.read_bytes()
        out=io.BytesIO(); ft.save(out); return out.getvalue()

def supports(buffer,text):
    try:
        ft=f.Font(fontbuffer=buffer)
        return all(ft.has_glyph(ord(c),fallback=False) for c in text)
    except Exception:return False

def local_faces(extra=()):
    seen=set()
    for root in roots(extra):
        if not root.exists():continue
        try: paths=[root] if root.is_file() else sorted(root.rglob('*'))
        except OSError:continue
        for p in paths:
            if p.suffix.lower() not in EXTENSIONS or not p.is_file():continue
            try:
                key=p.resolve()
                if key in seen:continue
                seen.add(key)
                yield from faces(p)
            except OSError:continue

def resolve_local(font,flags,text,extra=()):
    target=norm(font); is_serif=serif(font,flags); bold=bool(flags&16); italic=bool(flags&2)
    cjk=any(ord(c)>255 for c in text)
    ranked=[]
    for face in local_faces(extra):
        if not editable_embedding(face.fs_type):continue
        names=[norm(x) for x in face.names]; n=' '.join(names); sty=norm(face.style)
        exact=target in names; partial=bool(target and len(target)>4 and any(x.startswith(target) or target.startswith(x) for x in names if len(x)>4))
        if exact or partial:score=100 if exact else 80
        elif cjk and serif(n)==is_serif:
            if not any(x in n for x in ('mincho','明朝','serifcjk','gothic','ゴシック','sanscjk','meiryo','メイリオ','yumin','hiramin','hiragino','notoserifjp','notosansjp','ipam','ipag','sourcehan')):continue
            score=30
            if any(x in n for x in ('cjk jp','cjkjp','serifjp','sansjp','mincho','明朝','gothic','ゴシック','hiragino','meiryo')):score+=10
            if any(x in n for x in ('cjksc','cjktc','cjkhk','cjkkr')) and 'cjkjp' not in n:score-=15
        else:continue
        score+= 5 if bold==('bold' in sty or 'bold' in n) else -5
        score+= 3 if italic==('italic' in sty or 'oblique' in sty) else -3
        ranked.append((score,face))
    for _,face in sorted(ranked,key=lambda x:x[0],reverse=True):
        try:
            data=face_bytes(face)
            if supports(data,text):return data,face.label
        except Exception:continue
    return None


def subset_buffer(data,text):
    """Embed only needed glyphs, preserving requested Unicode cmap entries.

    This avoids megabyte-sized CJK font additions and removes unneeded cmap aliases.
    Fonts that explicitly forbid subsetting retain their original bytes.
    """
    if not editable_embedding(buffer_embedding(data)):raise ValueError('Font embedding permission is unavailable or restricted.')
    try:
        with TTFont(io.BytesIO(data)) as ft:
            if 'OS/2' in ft and ft['OS/2'].fsType & 0x0100:return data
            options=subset.Options(); options.name_IDs=['*']; options.name_languages=['*']
            # CID-keyed CFF glyph names carry the original CID. MuPDF's PDF
            # Identity-H embedding expects these IDs to agree with glyph IDs.
            # Renumbering makes perfectly valid Unicode cmap entries draw the
            # wrong glyph or nothing at all. Preserve the original CID/GID map.
            if 'CFF ' in ft and getattr(ft['CFF '].cff.topDictIndex[0],'ROS',None):
                options.retain_gids=True
            sub=subset.Subsetter(options=options);sub.populate(text=text);sub.subset(ft)
            out=io.BytesIO();ft.save(out);candidate=out.getvalue()
        return candidate if supports(candidate,text) else data
    except Exception:return data


def preview_print_fonts(doc):
    """Detect explicit Preview/Print-only flags in inspectable embedded fonts.

    Do not load them into the application font database or allow edited output.
    Unknown or stripped flags do not prove editable reuse rights.
    """
    seen=set(); blocked=[]
    for page in doc:
        for info in page.get_fonts(full=True):
            xref=info[0]
            if not xref or xref in seen:continue
            seen.add(xref)
            try:
                _,_,_,data=doc.extract_font(xref)
                bits=buffer_embedding(data) if data else None
                if bits is not None and bits & 4 and not bits & 8:blocked.append(info[3])
            except Exception:continue
    return tuple(dict.fromkeys(blocked))
