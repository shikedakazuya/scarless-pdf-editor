# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Deterministic application source archive, not an upstream source bundle."""
from pathlib import Path, PurePosixPath
import hashlib, re, zipfile, os, tempfile
from release_info import VERSION
ROOT=Path(__file__).resolve().parent

def digest(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def safe_name(name):
    p=PurePosixPath(name); parts=[v.lower() for v in p.parts]; base=p.name.lower()
    if not parts or p.is_absolute() or '..' in parts or ':' in name or '\\' in name: raise ValueError('Unsafe path: '+name)
    if any(x in ('.git','.venv','__pycache__','userdata','scarlesssigning','.aws','.ssh','build','dist','release-candidate') for x in parts) or base in ('config.ini','.env','credentials','id_rsa','id_ed25519','update-private.pem') or base.endswith(('.p12','.pfx','.key','.kdbx','.pem','.exe','.dll','.dylib','.pyc')) or (base.startswith('.env.') and not base.endswith(('.example','.sample','.template'))): raise ValueError('Private/local path: '+name)

def check_text(name,data):
    if re.search(rb'(?m)^-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----\s*$',data): raise ValueError('Possible private key: '+name)
    if re.search(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',data): raise ValueError('Possible access key: '+name)

def source_name(version=VERSION):return f'Scarless_PDF_Editor_{version}_Source.zip'

def app_source(out, freeze=None, root=ROOT):
    # Exact per-platform lock is exported in Licenses.json and BUILD_DEPENDENCIES.txt.
    # Reference locks are in the shared archive. No machine-local freeze in shared ZIP.
    root=Path(root);out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    entries=[]
    for name in (root/'SOURCE_FILES.txt').read_text(encoding='utf-8').splitlines():
        safe_name(name);p=root/name
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):raise ValueError('Missing or linked source: '+name)
        entries.append((name,p))
    if len({n for n,p in entries})!=len(entries):raise ValueError('Duplicate source paths')
    fd,tmp=tempfile.mkstemp(dir=out.parent,suffix='.tmp');os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as z:
            for name,p in sorted(entries):
                data=p.read_bytes();check_text(name,data)
                # Normalize CRLF only in text/script files for cross-OS reproducibility.
                if p.suffix.lower() in ('.py','.txt','.md','.json','.ini','.nsi','.svg','.command','.bat','.entitlements') or p.name in ('LICENSE','.gitignore'):
                    data=data.replace(b'\r\n',b'\n')
                if p.suffix.lower()=='.bat':data=data.replace(b'\n',b'\r\n')
                i=zipfile.ZipInfo('Scarless_PDF_Editor_v'+VERSION+'/'+name,(2026,1,1,0,0,0));i.create_system=3
                i.external_attr=((0o100755 if p.suffix=='.command' else 0o100644)<<16);i.compress_type=zipfile.ZIP_STORED
                z.writestr(i,data)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip():raise ValueError('Source ZIP CRC failure')
        os.replace(tmp,out);return out
    finally:Path(tmp).unlink(missing_ok=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'release-candidate'/source_name());args=parser.parse_args();print(app_source(args.output))
