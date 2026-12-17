# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Local-only frozen editor. No installer, release candidate, or notarization."""
import os, platform, plistlib, shutil, subprocess, sys
from pathlib import Path
from dev_mode import DEV_NAME, DEV_BUNDLE_ID
from release_info import VERSION
from startup_health import launch_editor
ROOT=Path(__file__).resolve().parent
WORK=ROOT/'build'/'dev'
OUTPUT=ROOT/'dist'/'dev'

def command(*args):
    subprocess.run([str(a) for a in args],cwd=ROOT,check=True)

def build_command(root,work,system):
    root=Path(root).resolve()
    work=Path(work).resolve()
    # PyInstaller resolves relative data sources against the generated spec's
    # directory, not the subprocess working directory. Keep assets absolute.
    assets=(('icon.svg','.'),('icon.png','.'),('toolbar_assets','toolbar_assets'),
            ('LICENSE','.'),('OCR_APACHE_LICENSE.txt','.'),('smart_copy_words.txt','.'),('SMART_COPY_WORDS_LICENSE.txt','.'))
    data_args=[]
    for source,dest in assets:
        path=root/source
        if not (path.is_dir() if source=='toolbar_assets' else path.is_file()):
            raise FileNotFoundError(f'Missing build asset: {path}')
        data_args.extend(['--add-data',f'{path}:{dest}'])
    args=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name',DEV_NAME,
          '--workpath',str(work/'work'),'--distpath',str(work/'dist'),'--specpath',str(work),
          '--runtime-hook',str(root/'dev_runtime_hook.py'),'--icon',str(root/('icon.icns' if system=='darwin' else 'icon.ico')),
          *data_args,
          '--hidden-import','PySide6.QtSvg','--hidden-import','PySide6.QtMultimedia','--collect-all','pymupdf','--collect-submodules','fontTools','--collect-data','certifi']
    if system=='darwin':
        args+=['--osx-bundle-identifier',DEV_BUNDLE_ID,'--target-architecture','arm64',
               '--hidden-import','AppKit','--hidden-import','Foundation','--hidden-import','UniformTypeIdentifiers',
               '--collect-submodules','AppKit','--collect-submodules','Foundation','--collect-submodules','UniformTypeIdentifiers']
    return args

def update_plist(path):
    with path.open('rb') as f:info=plistlib.load(f)
    info.update(CFBundleIdentifier=DEV_BUNDLE_ID,CFBundleName=DEV_NAME,CFBundleDisplayName=DEV_NAME,
                CFBundleShortVersionString=VERSION,CFBundleVersion=VERSION,NSHighResolutionCapable=True,
                NSCameraUsageDescription='Capture signature photos only when you choose Take photo.',
                NSCameraUseContinuityCameraDeviceType=True)
    # Development copies must not register as PDF handlers or claim exported types.
    for k in ('CFBundleDocumentTypes','UTExportedTypeDeclarations','UTImportedTypeDeclarations','CFBundleURLTypes'):
        info.pop(k,None)
    with path.open('wb') as f:plistlib.dump(info,f)
    return info['CFBundleExecutable']

def replace_output(candidate,target):
    """Swap only a verified candidate; keep previous build if replacement fails."""
    backup=target.with_name('.previous-'+target.name)
    if backup.exists():
        if target.exists():shutil.rmtree(backup)
        else:backup.rename(target)
    if target.exists():target.rename(backup)
    try:candidate.rename(target)
    except BaseException:
        if backup.exists():backup.rename(target)
        raise
    if backup.exists():shutil.rmtree(backup)

def main():
    if sys.platform not in ('darwin','win32'):raise SystemExit('Use macOS or Windows.')
    if sys.platform=='darwin' and platform.machine()!='arm64':raise SystemExit('Use native Apple Silicon Python.')
    # This directory is distinct from production build/, dist/, release-candidate/.
    OUTPUT.mkdir(parents=True,exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
    args=build_command(ROOT,WORK,sys.platform)
    if sys.platform=='darwin':
        from PyInstaller.utils.hooks.qt import pyside6_library_info
        for src,dest in pyside6_library_info.collect_plugins('permissions'):
            if 'camera' in Path(src).name.lower():args+=['--add-binary',str(src)+':'+str(dest)]
    command(*args,ROOT/'app.py')
    if sys.platform=='darwin':
        candidate=WORK/'dist'/(DEV_NAME+'.app')
        executable=update_plist(candidate/'Contents'/'Info.plist')
        # PyInstaller already ad-hoc signs collected Mach-O files. Re-sign the
        # outer bundle after editing its plist; no Developer ID or notarization.
        command('/usr/bin/codesign','--force','--sign','-','--entitlements',ROOT/'mac_camera.entitlements',candidate)
        command('/usr/bin/codesign','--verify','--deep','--strict',candidate)
        exe=candidate/'Contents'/'MacOS'/executable
    else:
        candidate=WORK/'dist'/DEV_NAME;exe=candidate/(DEV_NAME+'.exe')
    launch_editor(exe,VERSION,restart=False,timeout=90)
    target=OUTPUT/candidate.name
    replace_output(candidate,target)
    # The output is the only retained runnable copy; the venv remains reusable.
    shutil.rmtree(WORK,ignore_errors=True)
    print('Local development build (not for distribution):',target,flush=True)

if __name__=='__main__':main()
