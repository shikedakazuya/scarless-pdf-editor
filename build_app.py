# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Native build, with a private staging area for release review."""
import os, plistlib, subprocess, sys, platform, shutil, zipfile, hashlib, re, json, tempfile
from pathlib import Path
from importlib import metadata
from release_info import APP as NAME, VERSION, DOWNLOAD_PAGE
from windows_installer import find_nsis, compile_installer
from startup_health import launch_editor
from sign_windows import signing_commands, sign_file
ROOT=Path(__file__).resolve().parent
STAGE=ROOT/'dist'/'release-candidate'
DOCS=('LICENSE','README.md','README_ja.md','THIRD_PARTY_NOTICES.md','TRADEMARKS.md','RELEASE_CHECKLIST.md','OCR_APACHE_LICENSE.txt','WINDOWS_SIGNING.md','COPYRIGHT.md','UPDATE_GUIDE.md','PRIVACY.md','MAC_BUILD_GUIDE.md')

def run(*args): subprocess.run([str(a) for a in args],check=True,cwd=ROOT)

def copy_notices(target):
    target.mkdir(parents=True,exist_ok=True)
    for dist in metadata.distributions():
        name=dist.metadata.get('Name','unknown'); safe=re.sub(r'[^a-zA-Z0-9_.-]','_',name)
        for f in dist.files or []:
            if any(re.match(r'^(license|licence|copying|notice|copyright)',part,re.I) for part in f.parts):
                src=Path(dist.locate_file(f))
                if src.is_file() and src.stat().st_size<20_000_000:
                    dest=target/safe/Path(*f.parts[-3:]); dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,dest)
    # Wheels may omit upstream notices or source; this is not a completed audit.

def zip_tree(root,out):
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in sorted(root.rglob('*')):
            if p.is_file(): z.write(p,p.relative_to(root.parent))

from source_release import app_source, source_name
from license_catalog import build_catalog, fallback_catalog, CATALOG_NAME

def main():
    if sys.platform not in ('win32','darwin'):raise SystemExit('Build on Windows or macOS.')
    from update_public_key import PUBLIC_KEY
    supplied=os.environ.get('SCARLESS_UPDATE_PUBLIC_KEY','').strip()
    if supplied:
        if not re.fullmatch(r'[0-9a-fA-F]{64}',supplied):raise ValueError('Invalid update public key')
        (ROOT/'update_public_key.py').write_text('# SPDX-License-Identifier: AGPL-3.0-only\nPUBLIC_KEY = '+repr(supplied.lower())+'\n',encoding='utf-8')
        PUBLIC_KEY=supplied
    if not PUBLIC_KEY:print('WARNING: no update public key. This build cannot be activated remotely.')
    from build_policy import signing_enabled
    requested=signing_enabled()
    mac_credentials=None
    if sys.platform=='darwin':
        from mac_release import preflight
        mac_credentials=preflight() if requested else ('','')
        from mac_pdf_default import check_api,current_default
        check_api();print('PDF association API available; current default:',current_default(),flush=True)
    os.environ.pop('SCARLESS_BUILD_SIGNING',None)
    if sys.platform=='win32' and requested:
        from sign_windows import require_release_signing
        require_release_signing()
    compiler=find_nsis() if sys.platform=='win32' else None
    signing=requested and sys.platform=='win32'
    run(sys.executable,'-m','unittest','-v','test_engine','test_text_layer','test_image_objects','test_release','test_toolbar_assets','test_smart_copy','test_inline_text','test_layout_tools','test_document_tabs','test_reading_and_erase','test_secure_export','test_citation_copy','test_selection_tools','test_ocr_tools','test_windows_installer','test_preferences','test_added_text','test_comments','test_display_quality','test_mouse_controls','test_figure_copy','test_update','test_release_manager','test_r2_publish','test_startup_health','test_release_config','test_update_experience','test_windows_pdf_default','test_mac_release','test_v455','test_v458','test_signature_vector','test_source_release','test_v461','test_signature_photo','test_license_catalog','test_v462_signature','test_dev_build')
    run(sys.executable,'test_gui_smoke.py')
    run(sys.executable,'test_signature_dialog_gui.py')
    run(sys.executable,'test_release_manager_gui.py')
    run(sys.executable,'test_update_progress_gui.py')
    os.environ['SCARLESS_BUILD_SIGNING']='1' if requested else '0'
    icon=ROOT/('icon.ico' if sys.platform=='win32' else 'icon.icns')
    identity,profile=mac_credentials if sys.platform=='darwin' else ('','')
    helper_name='ScarlessUpdater.exe' if sys.platform=='win32' else 'ScarlessUpdater'
    helper_cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed' if sys.platform=='win32' else '--console','--name','ScarlessUpdater']
    if sys.platform=='win32':helper_cmd+=['--icon',str(icon),'--hidden-import','PySide6.QtWidgets','--exclude-module','tkinter']
    else:helper_cmd+=['--hidden-import','PySide6.QtWidgets','--exclude-module','tkinter','--target-architecture','arm64','--collect-data','certifi']
    if identity:helper_cmd+=['--codesign-identity',identity]
    run(*helper_cmd,ROOT/'update_apply.py')
    helper=ROOT/'dist'/helper_name
    if signing:sign_file(helper)
    if identity:run('/usr/bin/codesign','--force','--options','runtime','--timestamp','--sign',identity,helper)
    cmd=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir','--name',NAME,'--icon',icon,'--add-binary',str(helper)+':.','--add-data','icon.svg:.','--add-data','icon.png:.','--add-data','toolbar_assets:toolbar_assets','--add-data','smart_copy_words.txt:.','--add-data','SMART_COPY_WORDS_LICENSE.txt:.','--add-data','LICENSE:.','--add-data','OCR_APACHE_LICENSE.txt:.','--hidden-import','PySide6.QtSvg','--hidden-import','PySide6.QtMultimedia','--collect-all','pymupdf','--collect-submodules','fontTools']
    if sys.platform=='darwin':
        cmd+=['--osx-bundle-identifier','com.bayspair.pdfeditor','--hidden-import','AppKit','--hidden-import','Foundation','--hidden-import','UniformTypeIdentifiers','--collect-submodules','AppKit','--collect-submodules','Foundation','--collect-submodules','UniformTypeIdentifiers']
        cmd+=['--target-architecture','arm64','--collect-data','certifi']
        if identity:cmd+=['--codesign-identity',identity]
        from PyInstaller.utils.hooks.qt import pyside6_library_info
        for src,dest in pyside6_library_info.collect_plugins('permissions'):
            if 'camera' in Path(src).name.lower():cmd+=['--add-binary',str(src)+':'+str(dest)]
    else: cmd+=['--version-file',ROOT/'version_windows.txt']
    run(*cmd,ROOT/'app.py')
    arch=platform.machine().lower(); tag=f'{VERSION}-{sys.platform}-{arch}'
    final_stage=STAGE/tag
    if final_stage.exists():raise RuntimeError(f'Release candidate already exists: {final_stage}. Archive it before rebuilding this version.')
    stage=STAGE/('.'+tag+'.incomplete')
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir(parents=True)
    freeze=subprocess.check_output([sys.executable,'-m','pip','freeze','--all'],text=True)
    (stage/'BUILD_DEPENDENCIES.txt').write_text(freeze,encoding='utf-8')
    (stage/'BUILD_ENVIRONMENT.json').write_text(json.dumps({'python':sys.version,'platform':platform.platform(),'arch':arch,'download_page':DOWNLOAD_PAGE},indent=2),encoding='utf-8')
    notices=stage/'wheel-notices';copy_notices(notices)
    snapshot=stage/source_name()
    try: app_source(snapshot,freeze)
    except Exception as e: raise RuntimeError('Source ZIP generation failed') from e
    os_name='macos' if sys.platform=='darwin' else 'windows'
    payload=ROOT/'dist'/(f'{NAME}.app' if sys.platform=='darwin' else NAME)
    tocs=[ROOT/'build'/n/'Analysis-00.toc' for n in ('ScarlessUpdater',NAME)]
    catalog_path=None
    try:
        catalog_path,_=build_catalog(stage,payload,tocs,os_name,arch,snapshot,freeze)
    except Exception as e:
        print('LICENSE INVENTORY WARNING:',type(e).__name__,str(e),flush=True)
        try: catalog_path,_=fallback_catalog(stage,os_name,arch,snapshot,freeze)
        except Exception as e: print('LICENSE JSON WARNING:',type(e).__name__,str(e),flush=True)
    def install_catalog(target):
        if catalog_path:
            try: shutil.copy2(catalog_path,target/CATALOG_NAME)
            except OSError as e: print('LICENSE EMBEDDING WARNING:',str(e),flush=True)
    if sys.platform=='darwin':
        from mac_release import notarize
        bundle=ROOT/'dist'/'Scarless PDF Editor.app'
        if bundle.exists():shutil.rmtree(bundle)
        (ROOT/'dist'/f'{NAME}.app').rename(bundle)
        info=bundle/'Contents'/'Info.plist'
        with info.open('rb') as f: data=plistlib.load(f)
        data.update(CFBundleShortVersionString=VERSION,CFBundleVersion=VERSION,CFBundleDisplayName='Scarless PDF Editor',CFBundleDocumentTypes=[{'CFBundleTypeName':'PDF Document','CFBundleTypeRole':'Editor','LSHandlerRank':'Alternate','LSItemContentTypes':['com.adobe.pdf'],'CFBundleTypeExtensions':['pdf']}],NSHighResolutionCapable=True,NSCameraUsageDescription="Capture signature photos only when you choose Take photo.",NSCameraUseContinuityCameraDeviceType=True)
        with info.open('wb') as f: plistlib.dump(data,f)
        resources=bundle/'Contents'/'Resources'; resources.mkdir(exist_ok=True)
        for n in DOCS: shutil.copy2(ROOT/n,resources/n)
        shutil.copytree(notices,resources/'ThirdPartyNotices',dirs_exist_ok=True)
        install_catalog(resources)
        if requested:run('/usr/bin/codesign','--force','--options','runtime','--timestamp','--entitlements',ROOT/'mac_camera.entitlements','--sign',identity,bundle)
        else:run('/usr/bin/codesign','--force','--sign','-','--entitlements',ROOT/'mac_camera.entitlements',bundle)
        run('/usr/bin/codesign','--verify','--deep','--strict',bundle)
        exe=bundle/'Contents'/'MacOS'/data['CFBundleExecutable']
        launch_editor(exe,VERSION,restart=False)
        # Run the copied standalone helper, as the actual updater will do.
        frozen_helpers=[p for p in (bundle/'Contents'/'Frameworks',bundle/'Contents'/'Resources',bundle/'Contents'/'MacOS') if (p/'ScarlessUpdater').is_file()]
        if not frozen_helpers:raise RuntimeError('Frozen update helper missing from app bundle.')
        with tempfile.TemporaryDirectory(prefix='scarless-mac-helper-') as tmp:
            copied=Path(tmp)/'ScarlessUpdater';shutil.copy2(frozen_helpers[0]/'ScarlessUpdater',copied)
            subprocess.run([str(copied),'--check-ui'],check=True,timeout=120)
        if requested:
            archive=ROOT/'build'/'notary.zip';archive.unlink(missing_ok=True)
            logs=ROOT/'build'/'mac-notary'/VERSION
            run('/usr/bin/ditto','-c','-k','--keepParent',bundle,archive)
            notarize(archive,profile,logs,'app')
            run('/usr/bin/xcrun','stapler','staple',bundle)
            run('/usr/bin/xcrun','stapler','validate',bundle)
            run('/usr/bin/codesign','--verify','--deep','--strict',bundle)
            run('/usr/sbin/spctl','--assess','--type','execute',bundle)
        update_zip=stage/f'Scarless_PDF_Editor_{tag}_Update.zip'
        run('/usr/bin/ditto','-c','-k','--keepParent',bundle,update_zip)
        from update_apply import validate_zip
        with zipfile.ZipFile(update_zip) as z:validate_zip(z,True)
        with tempfile.TemporaryDirectory(prefix='scarless-mac-zip-') as tmp:
            run('/usr/bin/ditto','-x','-k',update_zip,tmp)
            extracted=Path(tmp)/bundle.name
            run('/usr/bin/codesign','--verify','--deep','--strict',extracted)
            if requested:run('/usr/bin/xcrun','stapler','validate',extracted)
        dmgroot=ROOT/'build'/'dmg-stage'
        if dmgroot.exists():shutil.rmtree(dmgroot)
        dmgroot.mkdir(); run('/usr/bin/ditto',bundle,dmgroot/bundle.name)
        (dmgroot/'Applications').symlink_to('/Applications')
        dmg=stage/f'Scarless_PDF_Editor_{tag}.dmg'
        run('/usr/bin/hdiutil','create','-ov','-volname','Scarless PDF Editor','-srcfolder',dmgroot,'-format','UDZO',dmg)
        if requested:
            run('/usr/bin/codesign','--force','--timestamp','--sign',identity,dmg)
            notarize(dmg,profile,logs,'dmg')
            run('/usr/bin/xcrun','stapler','staple',dmg)
            run('/usr/bin/xcrun','stapler','validate',dmg)
            run('/usr/bin/codesign','--verify',dmg)
            (stage/'MAC_SIGNING.txt').write_text('Developer ID signed; Apple accepted app and DMG; both stapled and validated. Native startup probe passed.\n')
        else:(stage/'MAC_SIGNING.txt').write_text('Local ad-hoc build; not notarized.\n')
    else:
        base=ROOT/'dist'/NAME
        for n in DOCS: shutil.copy2(ROOT/n,base/n)
        shutil.copytree(notices,base/'ThirdPartyNotices',dirs_exist_ok=True)
        install_catalog(base)
        if signing: sign_file(base/(NAME+'.exe'))
        compile_installer(base,stage/f'Bayspair_PDF_Editor_{tag}_Setup.exe',compiler)
        (stage/'WINDOWS_SIGNING.txt').write_text('Application, uninstaller and setup signed and verified.\n' if signing else 'Unsigned internal candidate.\n',encoding='utf-8')
        # A clean copy of the frozen application; no templates or settings from this machine.
        portable=ROOT/'build'/'portable-stage'/NAME
        if portable.exists():shutil.rmtree(portable)
        shutil.copytree(base,portable,ignore=shutil.ignore_patterns('UserData','portable.flag'))
        (portable/'portable.flag').write_text('Store settings and templates in UserData next to the application.\n')
        # Test the frozen binary in a clean portable folder before creating the release ZIP.
        # The probe writes real settings into this temporary copy only.
        launch_editor(portable/(NAME+'.exe'),VERSION,restart=False)
        shutil.rmtree(portable/'UserData',ignore_errors=True)
        zip_tree(portable,stage/f'Bayspair_PDF_Editor_{tag}_Portable.zip')
        shutil.rmtree(ROOT/'build'/'portable-stage',ignore_errors=True)
        shutil.rmtree(ROOT/'build'/'installer-payload',ignore_errors=True)
    (stage/'NOT_READY_FOR_PUBLICATION.txt').write_text('Internal candidate. Review RELEASE_CHECKLIST.md and SOURCE_BUILD_GUIDE.md. Application Source ZIP and catalog are generated independently of binary success. Check exact dependency source, notices and public links before distribution.\n',encoding='utf-8')
    if not catalog_path or not catalog_path.is_file():
        raise RuntimeError('License catalog missing')
    from release_result import write_result
    write_result(stage, VERSION, sys.platform, arch, requested, snapshot, catalog_path)
    lines=[]
    for p in sorted(stage.iterdir()):
        if p.is_file() and p.name!='SHA256SUMS.txt':
            with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
            lines.append(f'{digest}  {p.name}\n')
    (stage/'SHA256SUMS.txt').write_text(''.join(lines))
    # Leave earlier successful releases untouched; never publish partial builds.
    if final_stage.exists():raise RuntimeError(f'Release candidate already exists: {final_stage}')
    stage.rename(final_stage);stage=final_stage
    print('Built private release candidate:',stage)
    print('Do not publish until the corresponding-source and platform checks are complete.')

if __name__=='__main__':main()
