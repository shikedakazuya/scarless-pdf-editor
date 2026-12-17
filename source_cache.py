# SPDX-License-Identifier: AGPL-3.0-only
"""Collect upstream source candidates for an existing immutable native build.
Collection is not a finding of license compliance. Never executes downloaded code.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, shutil, ssl, sys, tempfile, urllib.request, urllib.parse, zipfile
from source_release import digest

ROOT = Path(__file__).resolve().parent
QT = 'https://download.qt.io/official_releases/'
QT_GROUP = {'pyside6','pyside6-addons','pyside6-essentials','pyside6-pdf','pyside6-webengine','shiboken6'}
# Verified upstream release mapping, not a guess based on version similarity.
MUPDF = {'1.26.7': '1.26.12'}
KNOWN_SHA = {
    'qt-everywhere-src-6.12.1.tar.xz': 'cedb7a6dd4aec5d1c9d03df46028a523c9a274869528a6f3041667f47d14966f',
    'pyside-setup-everywhere-src-6.12.1.tar.xz': '0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300',
}

def cache_root():
    if os.environ.get('SCARLESS_SOURCE_CACHE'):
        return Path(os.environ['SCARLESS_SOURCE_CACHE']).expanduser().resolve()
    if sys.platform == 'win32':
        return Path(os.environ.get('LOCALAPPDATA',Path.home()))/'Scarless'/'SourceCache'
    if sys.platform == 'darwin':
        return Path.home()/'Library'/'Caches'/'Scarless'/'SourceCache'
    return Path.home()/'.cache'/'scarless'/'SourceCache'

def normalize(s):return re.sub(r'[-_.]+','-',s).lower()

def parse_freeze(text):
    result={}; unsupported=[]
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        m=re.fullmatch(r'([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)',line)
        if not m:unsupported.append(line);continue
        result[normalize(m[1])]=m[2]
    return result,unsupported

def open_url(url):
    if urllib.parse.urlsplit(url).scheme!='https':raise ValueError('Only HTTPS source downloads are allowed')
    # certifi is bundled in the build venv; use it where available (e.g. Homebrew Python).
    try:
        import certifi
        ctx=ssl.create_default_context(cafile=certifi.where())
    except ImportError:ctx=ssl.create_default_context()
    r=urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Scarless-Source-Collector/1.0'}),timeout=20,context=ctx)
    if urllib.parse.urlsplit(r.geturl()).scheme!='https':
        r.close();raise ValueError('Source server redirected to insecure transport')
    return r

def read_url(url):
    with open_url(url) as r:
        data=r.read(16*1024*1024+1)
        if len(data)>16*1024*1024:raise ValueError('Metadata response too large')
        return data

def qt_hash(url):
    name=url.rsplit('/',1)[-1]
    if name in KNOWN_SHA:return KNOWN_SHA[name]
    page=read_url(url+'.mirrorlist').decode('utf-8','replace')
    m=re.search(r'SHA-256 Hash.{0,500}?\b([0-9a-fA-F]{64})\b',page,re.S)
    if not m:raise ValueError('Official Qt SHA-256 not found')
    return m[1].lower()

def pypi_spec(name,version):
    url='https://pypi.org/pypi/'+urllib.parse.quote(name,safe='')+'/'+urllib.parse.quote(version,safe='')+'/json'
    j=json.loads(read_url(url));files=[f for f in j.get('urls',[]) if f.get('packagetype')=='sdist']
    if not files:raise ValueError('No sdist available for exact version')
    f=sorted(files,key=lambda v:(not v['filename'].endswith('.tar.gz'),v['filename']))[0]
    if urllib.parse.urlsplit(f['url']).hostname!='files.pythonhosted.org':raise ValueError('Unexpected PyPI download host')
    return f['url'],f['filename'],f['digests']['sha256']

def archive_magic(path):
    with path.open('rb') as f:h=f.read(8)
    if not (h.startswith(b'\x1f\x8b') or h.startswith(b'\xfd7zXZ\x00') or h.startswith(b'PK\x03\x04') or h.startswith(b'BZh')):raise ValueError('Downloaded file is not a supported source archive')

def fetch(cache,key,url,name,expected=None):
    if not re.fullmatch(r'[A-Za-z0-9_.+-]+',name) or name in ('.','..'):raise ValueError('Unsafe archive filename')
    if expected and not re.fullmatch(r'[a-f0-9]{64}',expected):raise ValueError('Invalid SHA-256')
    folder=cache/'archives'/key;folder.mkdir(parents=True,exist_ok=True)
    target=folder/name; meta=folder/(name+'.json')
    if target.is_file() and meta.is_file():
        try:
            old=json.loads(meta.read_text(encoding='utf-8'))
            actual=digest(target);archive_magic(target)
            if old['url']==url and old['sha256']==actual and (not expected or expected==actual):
                print('CACHE',name,flush=True);return target,old
        except (OSError,ValueError,KeyError):pass
    # Reuse exact archives collected by earlier versions under different cache keys.
    for candidate in (cache/'archives').glob('*/'+name):
        if candidate==target:continue
        try:
            old=json.loads(candidate.with_name(name+'.json').read_text(encoding='utf-8'))
            actual=digest(candidate);archive_magic(candidate)
            if old['url']==url and old['sha256']==actual and (not expected or expected==actual):
                print('CACHE',name,flush=True);return candidate,old
        except (OSError,ValueError,KeyError):pass
    print('DOWNLOAD',name,flush=True)
    fd,tmp=tempfile.mkstemp(dir=folder,suffix='.part');os.close(fd);tmp=Path(tmp)
    try:
        count=0;last=0
        with open_url(url) as response,tmp.open('wb') as f:
            while True:
                data=response.read(1024*1024)
                if not data:break
                count+=len(data)
                if count>3*1024**3:raise ValueError('Single source archive exceeds 3 GiB')
                f.write(data)
                if count-last>=32*1024**2:
                    print('  '+str(count//1024**2)+' MiB',flush=True);last=count
        archive_magic(tmp);actual=digest(tmp)
        if expected and actual!=expected:raise ValueError('Upstream SHA-256 mismatch')
        info={'url':url,'filename':name,'sha256':actual,'upstream_sha256':expected,'bytes':count}
        os.replace(tmp,target);meta.write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
        return target,info
    finally:tmp.unlink(missing_ok=True)

