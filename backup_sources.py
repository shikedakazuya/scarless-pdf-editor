# SPDX-License-Identifier: AGPL-3.0-only
"""Optional cache population; run after a native build, not required for binary generation."""
from pathlib import Path
import argparse,sys
from license_catalog import backup,dump,merge_catalog
from source_cache import cache_root
import json

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--catalog',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--merge-into',type=Path,help='Merge a generated fragment into an existing catalog, preserving history');a=p.parse_args()
    f=a.catalog
    if not f:
        files=list((Path(__file__).resolve().parent/'release-candidate').glob('*/*_Licenses.json'))
        files=[x for x in files if not x.parent.name.startswith('.')]
        if not files:p.error('Build the application first, or specify --catalog.')
        f=max(files,key=lambda x:x.stat().st_mtime)
    if a.merge_into:
        dump(a.merge_into,merge_catalog(json.loads(a.merge_into.read_text(encoding='utf-8')),json.loads(f.read_text(encoding='utf-8'))));return
    cache=a.cache or cache_root();print('Catalog:',f,'\nCache:',cache,flush=True)
    report=backup(f,cache);out=f.parent/'SOURCE_BACKUP_REPORT.json';dump(out,report);print('Report:',out,flush=True)
if __name__=='__main__':main()
