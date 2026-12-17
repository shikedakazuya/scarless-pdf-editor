import json, hashlib
from pathlib import Path

def digest(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def write_result(stage, version, platform, arch, signed, source, catalog):
    stage=Path(stage)
    artifacts={}
    for role,path in [('source',source),('license',catalog)]:
        artifacts[role]={'path':Path(path).name,'sha256':digest(path)}
    for role,pattern in [('portable','*_Portable.zip'),('installer','*_Setup.exe'),('update','*_Update.zip'),('dmg','*.dmg')]:
        matches=list(stage.glob(pattern))
        if len(matches)>1: raise ValueError('Ambiguous '+role)
        if matches: artifacts[role]={'path':matches[0].name,'sha256':digest(matches[0])}
    required={'portable','installer'} if platform=='win32' else {'update','dmg'}
    if not required <= artifacts.keys(): raise ValueError('Missing binary artifacts')
    result={'schema_version':1,'project':'Scarless PDF Editor','version':version,'platform':platform,'architecture':arch,'artifacts':artifacts,'verification':{'source':True,'signature':bool(signed),'license':True}}
    (stage/'release-result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')

def read_result(path,version):
    path=Path(path); d=json.loads(path.read_text(encoding='utf-8'))
    if d.get('schema_version')!=1 or d.get('version')!=version: raise ValueError('Release result version mismatch')
    for role,a in d['artifacts'].items():
        name=a['path']; f=path.parent/name
        if Path(name).name!=name or '/' in name or '\\' in name or ':' in name or f.is_symlink() or not f.is_file() or digest(f)!=a['sha256']: raise ValueError('Invalid artifact: '+role)
    if not {'source','license'} <= d['artifacts'].keys(): raise ValueError('Missing source/license')
    return d
