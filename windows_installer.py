# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Compile a per-user Windows installer with NSIS 3.x."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path
from release_info import APP, VERSION
from sign_windows import signing_commands, sign_file
ROOT = Path(__file__).resolve().parent

def find_nsis():
    override = os.environ.get('BAYSPAIR_MAKENSIS')
    if override:
        p = shutil.which(override)
        if not p:
            raise FileNotFoundError('BAYSPAIR_MAKENSIS does not point to makensis.exe')
        return p
    for name in ('makensis.exe', 'makensis'):
        p = shutil.which(name)
        if p: return p
    for env in ('ProgramFiles(x86)', 'ProgramFiles', 'ProgramW6432'):
        if os.environ.get(env):
            p = Path(os.environ[env])/'NSIS'/'makensis.exe'
            if p.is_file(): return str(p)
    raise FileNotFoundError('Install NSIS 3.x (winget install -e --id NSIS.NSIS), then rerun Build_Windows.bat.')

def compile_installer(base, out, compiler=None):
    base, out = Path(base).resolve(), Path(out).resolve()
    compiler = compiler or find_nsis()
    if not (base/(APP+'.exe')).is_file():
        raise FileNotFoundError('Frozen application missing')
    if not (base/'_internal'/'ScarlessUpdater.exe').is_file():
        raise FileNotFoundError('Frozen startup-check helper missing')
    # NSIS on Windows may still use MAX_PATH-limited file APIs even when
    # Python can read the same long paths. Keep the entire compiler payload
    # and output in a short, private temporary directory. Preserve every
    # bundled notice and the original relative installation layout.
    flag = '/D' if sys.platform == 'win32' else '-D'
    signing = signing_commands() is not None
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists(): out.unlink()
    try:
        with tempfile.TemporaryDirectory(prefix='sc-nsis-') as work:
            work = Path(work).resolve()
            payload = work/'p'
            candidate = work/'ScarlessInstaller.exe'
            if sys.platform == 'win32':
                # Count UTF-16 code units, including the terminating NUL.
                # Fail with a useful message if even TEMP is too deeply nested.
                for path in base.rglob('*'):
                    rel = path.relative_to(base)
                    if any(part in ('UserData', 'portable.flag') for part in rel.parts):
                        continue
                    staged = payload/rel
                    if len(str(staged).encode('utf-16-le'))//2 >= 260:
                        raise RuntimeError('NSIS input path is too long even in TEMP: '
                                           f'{staged}. Set TEMP and TMP to a shorter directory.')
            shutil.copytree(base, payload, ignore=shutil.ignore_patterns('UserData', 'portable.flag'))
            (payload/'.bayspair-installed').write_text('Managed application payload.\n', encoding='utf-8')
            defines = {'APP_VERSION': VERSION, 'PAYLOAD': str(payload), 'OUTPUT_EXE': str(candidate)}
            if signing:
                defines.update(SIGN_PYTHON=sys.executable, SIGN_SCRIPT=str(ROOT/'sign_windows.py'))
            print(f'NSIS temporary payload: {payload}', flush=True)
            subprocess.run([compiler, *[f'{flag}{k}={v}' for k,v in defines.items()], str(ROOT/'installer.nsi')], cwd=ROOT, check=True)
            if not candidate.is_file() or candidate.stat().st_size == 0:
                raise RuntimeError('NSIS did not produce an installer.')
            shutil.copyfile(candidate, out)
            if signing: sign_file(out)
    except BaseException:
        out.unlink(missing_ok=True)
        raise
    return out
