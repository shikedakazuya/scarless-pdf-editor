# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Offline catalog + build-time inventory. No publishing or automatic legal approval."""
from pathlib import Path
from datetime import datetime, timezone
from importlib import metadata
from concurrent.futures import ThreadPoolExecutor
import ast, hashlib, html, json, os, platform, re, sys, urllib.parse
from source_cache import cache_root, normalize, read_url, qt_hash, fetch
from source_release import source_name, digest
from release_info import VERSION, DISPLAY_NAME, COPYRIGHT, LICENSES_PAGE as PAGE, LICENSE_CATALOG_NAME as CATALOG_NAME
ROOT=Path(__file__).resolve().parent
QT_ROOT='https://download.qt.io/official_releases/'
PY_SIDE={'pyside6','pyside6-addons','pyside6-essentials','shiboken6'}
# Explicitly identified license metadata; native subcomponents still need review.
KNOWN={
 'pymupdf':('AGPL-3.0-only','https://pymupdf.io/licensing','https://pymupdf.io/'),
 'pypdf':('BSD-3-Clause','https://pypdf.readthedocs.io/en/stable/meta/license.html','https://github.com/py-pdf/pypdf'),
 'fonttools':('MIT','https://github.com/fonttools/fonttools/blob/main/LICENSE','https://github.com/fonttools/fonttools'),
 'pillow':('HPND','https://pillow.readthedocs.io/en/stable/about.html','https://python-pillow.org/'),
 'cryptography':('Apache-2.0 OR BSD-3-Clause','https://cryptography.io/en/latest/license/','https://cryptography.io/'),
 'pyinstaller':('GPL with PyInstaller bootloader distribution exception','https://pyinstaller.org/en/stable/license.html','https://pyinstaller.org/'),
}

def dump(path,obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf-8')

def platforms_for(os_name,arch):
    arch={'amd64':'x64','x86_64':'x64','aarch64':'arm64'}.get(arch.lower(),arch.lower())
    if arch not in ('x64','arm64'):raise ValueError('Unsupported arch: '+arch)
    if os_name=='windows':return arch,[f'windows-installer-{arch}',f'windows-portable-{arch}']
    if os_name=='macos':return arch,[f'macos-{arch}']
    raise ValueError('Unsupported OS: '+os_name)

def catalog(entry):
    return {'schema_version':1,'product':DISPLAY_NAME,'copyright':COPYRIGHT.replace('(c)','\u00a9'),
      'license':{'id':'AGPL-3.0-only','name':'GNU Affero General Public License v3.0','url':'https://www.gnu.org/licenses/agpl-3.0.html'},
      'source_request':{'email':'info@bayspair.com','subject':'Scarless PDF Editor source code request'},
      'founding_sponsor':'Bayspair Inc.','licenses_page':PAGE,'releases':[entry]}

def toc_rows(path):
    """PyInstaller TOC is a literal, never eval. Extract only real collected entries."""
    tree=ast.literal_eval(Path(path).read_text(encoding='utf-8'))
    def walk(x):
        if isinstance(x,(tuple,list)):
            if len(x)==3 and all(isinstance(v,str) for v in x) and x[2] in ('PYMODULE','PYMODULE-1','PYMODULE-2','EXTENSION','BINARY','DATA','ZIPFILE','EXECUTABLE','PYSOURCE'):
                yield tuple(x)
            else:
                for v in x:yield from walk(v)
        elif isinstance(x,dict):
            for v in x.values():yield from walk(v)
    return list(walk(tree))

def inventory(tocs,payload,distributions=None):
    ds=list(metadata.distributions() if distributions is None else distributions); owners={}; packages={}; evidence={}; warnings=[]; unresolved=[]
    for d in ds:
        name=d.metadata.get('Name');
        if not name:continue
        key=normalize(name);packages[key]=d
        for f in d.files or []:
            if any(str(p).endswith(('.dist-info','.egg-info')) for p in f.parts):continue
            try:owners.setdefault(os.path.normcase(str(Path(d.locate_file(f)).resolve())),set()).add(key)
            except OSError:pass
    native=[]
    for toc in tocs:
        try:rows=toc_rows(toc)
        except Exception as e:warnings.append(f'{Path(toc).parent.name}: TOC unreadable ({type(e).__name__})');continue
        for dest,src,kind in rows:
            if any(p.endswith(('.dist-info','.egg-info')) for p in dest.replace('\\','/').split('/')):continue
            try:ks=owners.get(os.path.normcase(str(Path(src).resolve())),set())
            except OSError:ks=set()
            for k in ks:evidence.setdefault(k,set()).add(Path(toc).parent.name+': '+dest)
            if kind in ('EXTENSION','BINARY','EXECUTABLE'):
                native.append({'path':dest,'type':kind,'owner':sorted(ks),'package':Path(toc).parent.name})
    if not evidence:warnings.append('No wheel ownership established from PyInstaller TOCs.')
    payload_native=[]
    for p in Path(payload).rglob('*'):
        if not p.is_file() or p.is_symlink():continue
        rel=p.relative_to(payload).as_posix()
        if re.search(r'\.(dll|pyd|so(?:\.\d+)*|dylib|exe)$|\.framework/|/MacOS/|ScarlessUpdater$',rel,re.I):payload_native.append(rel)
    return packages,evidence,{'native_toc':native,'native_payload':sorted(payload_native),'warnings':warnings,'not_detected':[{'name':d.metadata.get('Name'),'version':d.version} for k,d in sorted(packages.items()) if k not in evidence]}

def spec_url(url,sha=None):
    return {'source_url':url,'source_sha256':sha}

def pypi_metadata(name,version):
    key=normalize(name)+'-'+version
    if not re.fullmatch(r'[a-zA-Z0-9_.+!-]+',key):raise ValueError('Invalid package identifier')
    path=cache_root()/'license-metadata'/('pypi-'+key+'.json')
    if path.is_file():
        j=json.loads(path.read_text(encoding='utf-8'))
    else:
        j=json.loads(read_url('https://pypi.org/pypi/'+urllib.parse.quote(name,safe='')+'/'+urllib.parse.quote(version,safe='')+'/json'))
        path.parent.mkdir(parents=True,exist_ok=True);dump(path,j)
    if j.get('info',{}).get('version')!=version:raise ValueError('PyPI metadata version mismatch')
    files=[x for x in j.get('urls',[]) if x.get('packagetype')=='sdist' and urllib.parse.urlsplit(x.get('url','')).hostname=='files.pythonhosted.org' and re.fullmatch(r'[a-f0-9]{64}',x.get('digests',{}).get('sha256',''))]
    f=sorted(files,key=lambda x:(not x['filename'].endswith('.tar.gz'),x['filename']))[0] if files else None
    return j['info'],spec_url(f['url'],f['digests']['sha256']) if f else spec_url(None)

def qt_spec(version,bindings=False):
    if not re.fullmatch(r'\d+\.\d+\.\d+',version):raise ValueError('Nonstandard Qt version; verify exact source')
    if bindings:url=QT_ROOT+f'QtForPython/pyside6/PySide6-{version}-src/pyside-setup-everywhere-src-{version}.tar.xz'
    else:url=QT_ROOT+f'qt/{version.rsplit(".",1)[0]}/{version}/single/qt-everywhere-src-{version}.tar.xz'
    return spec_url(url,qt_hash(url)) # official mirror metadata or verified pinned hash

def wheel_record(d,seen):
    name=d.metadata['Name'];key=normalize(name);v=d.version
    r={'name':name,'version':v,'license':None,'license_url':None,'project_url':None,'source_url':None,'fallback_source_url':None,'evidence':sorted(seen)[:12]}
    known=KNOWN.get(key)
    if known:
        baseline={'pymupdf':'1.26.7','pypdf':'5.9.0','fonttools':'4.69.1','pillow':'12.3.0','cryptography':'47.0.0','pyinstaller':'6.22.3'}
        r.update(license=known[0] if baseline.get(key)==v else None,license_url=known[1],project_url=known[2])
    if d.metadata.get('License-Expression'):r['license']=d.metadata['License-Expression']
    # Wheel project links are metadata, not asserted proof of source correspondence.
    urls={k.strip().lower():u.strip() for x in d.metadata.get_all('Project-URL') or [] if ',' in x for k,u in [x.split(',',1)] if u.strip().startswith('https://')}
    r['project_url']=r['project_url'] or urls.get('homepage') or urls.get('repository') or urls.get('source')
    r['license_url']=r['license_url'] or urls.get('license')
    try:
        if key in PY_SIDE:
            r.update(qt_spec(v,True));r['license_url']='https://doc.qt.io/qtforpython-6/licenses.html';r['project_url']='https://wiki.qt.io/Qt_for_Python'
            # Distribution metadata describes binding license alternatives, not native Qt modules.
        elif key in ('pyside6-pdf','pyside6-webengine'):
            raise ValueError('Split wheel version requires exact source/build mapping')
        else:
            info,src=pypi_metadata(name,v);r.update(src)
            r['license']=r['license'] or info.get('license_expression')
            r['project_url']=r['project_url'] or next((u for u in (info.get('project_urls') or {}).values() if isinstance(u,str) and u.startswith('https://')),None)
        if not r['source_url']:raise ValueError('Exact source archive not identified')
        if not r['license']:raise ValueError('License expression not confirmed')
    except Exception as e:r['unverified_reason']=str(e)[:300] if isinstance(e,ValueError) else type(e).__name__+': source or metadata lookup unsuccessful'
    return r

def direct_archive(url):
    # Check actual archive magic from a bounded prefix, without retrieving the whole file.
    from source_cache import open_url
    with open_url(url) as f:magic=f.read(8)
    if not magic.startswith((b'\x1f\x8b',b'\xfd7zXZ\x00',b'PK\x03\x04',b'BZh')):raise ValueError('Source URL did not return an archive')
    return spec_url(url)

def native_records():
    records=[]
    for name,v,license,license_url,project_url,resolver in [
      ('CPython',platform.python_version(),'PSF-2.0','https://docs.python.org/3/license.html','https://www.python.org/',lambda v:direct_archive(f'https://www.python.org/ftp/python/{v}/Python-{v}.tar.xz')),
      ('MuPDF',None,'AGPL-3.0-only','https://mupdf.com/licensing','https://mupdf.com/',lambda v:direct_archive(f'https://www.mupdf.com/downloads/archive/mupdf-{v}-source.tar.gz')),
      ('Qt',None,None,'https://doc.qt.io/qt-6/licensing.html','https://www.qt.io/',qt_spec)]:
        r={'name':name,'version':v,'license':license,'license_url':license_url,'project_url':project_url,'source_url':None,'fallback_source_url':None}
        try:
            if name=='MuPDF':
                import fitz
                r['version']=fitz.VersionFitz
            if name=='Qt':
                from PySide6.QtCore import qVersion
                r['version']=qVersion()
            r.update(resolver(r['version']))
            if name=='Qt':r['unverified_reason']='Module-specific Qt/third-party licenses and wheel build configuration require review.'
        except Exception as e:r['unverified_reason']=str(e)[:300] if isinstance(e,ValueError) else type(e).__name__+': source or metadata lookup unsuccessful'
        records.append(r)
    return records

def public_lock(freeze):
    # Direct/VCS install lines may contain local paths or credentials. Never publish them.
    return [x.strip() for x in freeze.splitlines() if re.fullmatch(r'[A-Za-z0-9_.-]+==[A-Za-z0-9_.+!-]+',x.strip())]

def build_catalog(stage,payload,tocs,os_name,arch,source_path=None,freeze=''):
    stage=Path(stage);arch,platforms=platforms_for(os_name,arch)
    packages,evidence,inv=inventory(tocs,payload)
    # Bootloader is shipped even if the Python PyInstaller package is not imported.
    if 'pyinstaller' in packages:
        evidence.setdefault('pyinstaller',set()).add('Native bootloader in main application and updater')
        inv['not_detected']=[x for x in inv['not_detected'] if normalize(x['name'])!='pyinstaller']
    with ThreadPoolExecutor(max_workers=8) as pool:
        records=list(pool.map(lambda k:wheel_record(packages[k],evidence[k]),sorted(evidence)))
    records+=native_records()
    markers={'FFmpeg':r'(avcodec|avformat|avutil|swresample|swscale)','OpenSSL':r'(libssl|libcrypto|_rust\.)','Pillow codecs':r'(pillow\.libs|libjpeg|libtiff|libwebp|libopenjp2)','Qt WebEngine / Chromium':r'(qt6?webengine|qtwebengineprocess)','Qt PDF / PDFium':r'(qt6?pdf|pdfium)'}
    native_names=inv['native_payload']+[x['path'] for x in inv['native_toc']]
    for name,pattern in markers.items():
        found=sorted(set(p for p in native_names if re.search(pattern,p,re.I)))
        if found:records.append({'name':name,'version':None,'license':None,'source_url':None,'evidence':found[:15],'unverified_reason':'Exact native version, build options, patches and licenses not established.'})
    # Statically linked codecs and embedded dependencies are not reliably identifiable by filename.
    inv['warnings'].append('Native and statically linked third-party components require provenance review; inventory is not a completeness attestation.')
    pending=[r for r in records if r.get('unverified_reason') or not r.get('source_url') or not r.get('license') or not r.get('version')]
    verified=[r for r in records if r not in pending]
    entry={'version':VERSION,'platforms':platforms,'os':os_name,'arch':arch,'build_datetime':datetime.now(timezone.utc).isoformat(),'python_version':platform.python_version(),
      'source_url':None,'build_scripts_url':None,'build_instructions_url':None,'source_archive':source_name(),
      'planned_source_url':'https://update.scarlessediting.com/'+source_name(),
      'source_archive_sha256':digest(source_path) if source_path and Path(source_path).is_file() else None,
      'dependencies_complete':False,'dependencies':verified,'unverified_dependencies':pending,
      'build_only_or_not_detected':inv['not_detected'],'build_dependencies':public_lock(freeze),
      'review_notes':inv['warnings']+['Publish source archive, set verified URLs, and retain exact upstream sources and patches.']+(['Nonstandard dependency lines omitted from public lock; manually review custom distributions.'] if len(public_lock(freeze))!=len([x for x in freeze.splitlines() if x.strip()]) else [])}
    result=catalog(entry);out=stage/f'Scarless_PDF_Editor_{VERSION}-{os_name}-{arch}_Licenses.json';dump(out,result)
    dump(stage/'SOURCE_NATIVE_INVENTORY.json',inv)
    return out,result

def fallback_catalog(stage,os_name,arch,source_path,freeze):
    arch,plats=platforms_for(os_name,arch)
    r=catalog({'version':VERSION,'platforms':plats,'os':os_name,'arch':arch,'build_datetime':datetime.now(timezone.utc).isoformat(),'source_url':None,'build_scripts_url':None,'build_instructions_url':None,'source_archive':source_name(),'planned_source_url':'https://update.scarlessediting.com/'+source_name(),'source_archive_sha256':digest(source_path) if source_path and Path(source_path).is_file() else None,'dependencies_complete':False,'dependencies':[],'unverified_dependencies':[],'build_dependencies':public_lock(freeze),'review_notes':['Automatic catalog generation failed. Review build log before publication.']})
    out=Path(stage)/f'Scarless_PDF_Editor_{VERSION}-{os_name}-{arch}_Licenses.json';dump(out,r);return out,r

def merge_catalog(existing,incoming):
    """Preserve older entries; replace only explicitly supplied version/platform pairs."""
    if existing.get('schema_version')!=1 or incoming.get('schema_version')!=1 or existing.get('product')!=incoming.get('product'):raise ValueError('Incompatible catalog')
    new=incoming['releases'];occupied=set()
    for r in new:
        for p in r['platforms']:
            k=(r['version'],p)
            if k in occupied:raise ValueError('Duplicate release platform')
            occupied.add(k)
    retained=[]
    for r in existing['releases']:
        rest=[p for p in r['platforms'] if (r['version'],p) not in occupied]
        if rest:retained.append(dict(r,platforms=rest))
    return dict(existing,releases=retained+new)

def backup(catalog_path,cache=None):
    cache=Path(cache or cache_root());j=json.loads(Path(catalog_path).read_text(encoding='utf-8'));report=[];seen=set()
    for release in j['releases']:
        for r in release['dependencies']+release.get('unverified_dependencies',[]):
            url=r.get('source_url');v=r.get('version');name=r['name'];h=r.get('source_sha256')
            if not url or not v:report.append({'name':name,'version':v,'status':'unverified'});continue
            if url in seen:continue
            seen.add(url)
            filename=urllib.parse.urlsplit(url).path.rsplit('/',1)[-1]
            key=(h if h and re.fullmatch(r'[a-f0-9]{64}',h) else hashlib.sha256(url.encode()).hexdigest())+'-'+v
            if not re.fullmatch(r'[A-Za-z0-9_.+-]+',key):key=hashlib.sha256(key.encode()).hexdigest()
            try:
                path,info=fetch(cache,key,url,filename,h);report.append({'name':name,'version':v,'status':'cached','file':str(path),'sha256':info['sha256'],'upstream_sha256':h})
            except Exception as e:report.append({'name':name,'version':v,'status':'failed','reason':str(e)})
    return report
