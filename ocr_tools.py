# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Optional Tesseract language data and non-destructive searchable PDF layers."""
import hashlib, os, shutil, tempfile, urllib.request
from pathlib import Path
import pymupdf as fitz

MODELS = {
    'eng': ('English', '7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2'),
    'jpn': ('Japanese', '1f5de9236d2e85f5fdf4b3c500f2d4926f8d9449f28f5394472d9e8d83b91b4d'),
    'jpn_vert': ('Japanese vertical', 'bf1e2640954691797e2dc14f38533e601b59ee37958698ae0f0b81dc6f09c71b'),
}
BASE_URL = 'https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/'
class Cancelled(Exception): pass

def languages(language):
    result=tuple(dict.fromkeys(language.split('+')))
    if not result or any(x not in MODELS for x in result): raise ValueError('Unsupported OCR language')
    return result

def system_paths():
    env=os.environ.get('TESSDATA_PREFIX'); paths=[Path(env)] if env else []
    exe=shutil.which('tesseract')
    if exe: paths.extend([Path(exe).parent/'tessdata',Path(exe).resolve().parent.parent/'share'/'tessdata'])
    paths.extend(map(Path,['/opt/homebrew/share/tessdata','/usr/local/share/tessdata','/usr/share/tesseract-ocr/5/tessdata','/usr/share/tessdata','C:/Program Files/Tesseract-OCR/tessdata']))
    return paths

def find_data(language,local=None):
    langs=languages(language)
    paths=([Path(local)] if local else [])+system_paths()
    return next((str(p) for p in paths if all((p/(l+'.traineddata')).is_file() for l in langs)),None)

def missing_models(language,local):
    return [l for l in languages(language) if not (Path(local)/(l+'.traineddata')).is_file()]

def install_model(lang,local,source=None,progress=None):
    """Atomic installation; official downloads checked against release model digests.
    Explicit local import permits other compatible versions; never executes input."""
    if lang not in MODELS:raise ValueError('Unsupported OCR language')
    local=Path(local);local.mkdir(parents=True,exist_ok=True)
    dest=local/(lang+'.traineddata'); fd,tmp=tempfile.mkstemp(dir=local,prefix='.ocr-');os.close(fd)
    try:
        if source is not None and Path(source).name!=dest.name:raise ValueError('Select '+dest.name)
        digest=hashlib.sha256();count=0
        inp=open(source,'rb') if source is not None else urllib.request.urlopen(BASE_URL+dest.name,timeout=25)
        with inp,open(tmp,'wb') as out:
            while True:
                chunk=inp.read(65536)
                if not chunk:break
                count+=len(chunk)
                if count>100_000_000:raise ValueError('OCR model exceeds 100 MB')
                digest.update(chunk);out.write(chunk)
                if progress and not progress(count):raise Cancelled()
        if count<100_000:raise ValueError('Invalid or truncated OCR model')
        if source is None and digest.hexdigest()!=MODELS[lang][1]:raise ValueError('OCR model checksum mismatch. No file was installed. Use manual import if needed.')
        os.replace(tmp,dest)
        notice=Path(__file__).with_name('OCR_APACHE_LICENSE.txt')
        if notice.is_file():shutil.copyfile(notice,local/'LICENSE.txt')
        return dest
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def has_text(page):
    return bool(page.get_text().strip())

def is_ocr_layer(layer):
    return any('glyphlessfont' in r['font'].lower() for r in layer)

def searchable_layer(page,language,path,dpi=250):
    """Overlay only invisible OCR text. No copied raster, original artwork retained.
    Refuse unexpected OCR stream layouts rather than copying visible operations."""
    if has_text(page):return False
    from secure_export import MASK_SUBJECT
    if any(a.info.get('subject')==MASK_SUBJECT for a in page.annots() or []):
        raise ValueError('Remove reversible black masks or use Confidential Export before OCR.')
    rotation=page.rotation
    try:
        page.set_rotation(0)
        if page.rect.width*page.rect.height*(dpi/72)**2>60_000_000:raise ValueError('Page too large for OCR at this resolution. Choose lower DPI.')
        pix=page.get_pixmap(dpi=dpi,alpha=False,colorspace=fitz.csRGB,annots=False)
        with fitz.open('pdf',pix.pdfocr_tobytes(language=language,tessdata=str(path))) as layer:
            lp=layer[0]
            if not has_text(lp):return False
            streams=lp.get_contents()
            if len(streams)!=1:raise ValueError('Unexpected OCR content format')
            data=layer.xref_stream(streams[0]); start=data.find(b'BT\n')
            if start<0 or b'Do' in data[start:] or b'3 Tr' not in data[start:]:raise ValueError('Unexpected OCR text layer format')
            layer.update_stream(streams[0],data[start:]);lp.clean_contents(sanitize=True)
            if lp.get_images() or any(t['type']!=3 for t in lp.get_texttrace()):raise ValueError('OCR layer is not invisible text only')
            # The cleaned stream no longer references the raster resource.
            page.show_pdf_page(page.rect,layer,0,keep_proportion=False,overlay=True)
        return True
    finally:page.set_rotation(rotation)

def batch_searchable(pdf,indices,language,path,dpi=250,progress=None):
    indices=sorted(set(indices));done=[];skipped=[];empty=[]
    eligible=[]
    for i in indices:
        if has_text(pdf.doc[i]):skipped.append(i)
        else:eligible.append(i)
    if not eligible:return done,skipped,empty
    def op(doc):
        for n,i in enumerate(eligible):
            if progress and not progress(n,len(eligible),i):raise Cancelled()
            (done if searchable_layer(doc[i],language,path,dpi) else empty).append(i)
        if progress and not progress(len(eligible),len(eligible),None):raise Cancelled()
        if not done:raise _NoText()
    try:pdf.change(op)
    except _NoText:pass
    return done,skipped,empty
class _NoText(Exception):pass
