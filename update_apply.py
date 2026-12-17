# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""External updater; re-verifies signed feed and package after editor exits."""
import argparse, csv, io, json, os, re, shutil, stat, subprocess, sys, tempfile, time, zipfile
from pathlib import Path, PurePosixPath
from update_core import APP, VERSION, architecture, verify_manifest, select_release, verify_package, fetch
from startup_health import clean_child_environment, launch_editor

EXE=APP+'.exe'

def validate_zip(archive,allow_symlinks=False):
    seen=set(); total=0
    for item in archive.infolist():
        name=item.filename; p=PurePosixPath(name); mode=item.external_attr>>16
        if not name or '\\' in name or ':' in name or p.is_absolute() or '..' in p.parts or not p.parts: raise ValueError('Unsafe archive path')
        if any(part.endswith(('.', ' ')) or part.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]} for part in p.parts): raise ValueError('Unsafe archive name')
        normalized='/'.join(p.parts).casefold()
        if normalized in seen: raise ValueError('Duplicate archive entry')
        seen.add(normalized);total+=item.file_size
        if total>6*1024**3: raise ValueError('Uncompressed update too large')
        if stat.S_ISLNK(mode):
            if not allow_symlinks: raise ValueError('Unexpected symlink')
            target=archive.read(item).decode('utf-8'); q=PurePosixPath(target)
            if q.is_absolute() or '\\' in target: raise ValueError('Unsafe link')
            depth=len(p.parts)-1
            for part in q.parts:
                depth += -1 if part=='..' else (0 if part=='.' else 1)
                if depth<1: raise ValueError('Link escapes bundle')
        elif stat.S_IFMT(mode) not in (0,stat.S_IFREG,stat.S_IFDIR): raise ValueError('Unsupported archive member')
    return seen

class UpdateCancelled(Exception):pass

def wait_for_exit(pid,timeout=120,cancel=lambda:False):
    if sys.platform=='win32':
        import ctypes
        k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];k.OpenProcess.restype=ctypes.c_void_p;k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32];k.CloseHandle.argtypes=[ctypes.c_void_p]
        h=k.OpenProcess(0x100000,False,pid)
        if not h:
            if ctypes.get_last_error()==87:return
            raise OSError('Unable to check editor process')
        try:
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                if cancel():raise UpdateCancelled('Update cancelled')
                result=k.WaitForSingleObject(h,250)
                if result==0:return
                if result!=258:raise OSError('Unable to wait for editor exit')
            raise TimeoutError('Editor still running')
        finally:k.CloseHandle(h)
    else:
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if cancel():raise UpdateCancelled('Update cancelled')
            try:os.kill(pid,0)
            except ProcessLookupError:return
            time.sleep(.3)
        raise TimeoutError('Editor still running')

def no_other_windows(root=None):
    result=subprocess.run(['tasklist','/FI','IMAGENAME eq '+EXE,'/FO','CSV','/NH'],capture_output=True,text=True,errors='replace',check=True,creationflags=0x08000000)
    for row in csv.reader(io.StringIO(result.stdout)):
        if not row or row[0].casefold()!=EXE.casefold():continue
        if root is None:raise RuntimeError('Close other editor instances and retry')
        import ctypes
        k=ctypes.WinDLL('kernel32',use_last_error=True)
        k.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];k.OpenProcess.restype=ctypes.c_void_p
        k.QueryFullProcessImageNameW.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_uint32)];k.QueryFullProcessImageNameW.restype=ctypes.c_int
        k.CloseHandle.argtypes=[ctypes.c_void_p]
        handle=k.OpenProcess(0x1000,False,int(row[1]))
        if not handle:
            if ctypes.get_last_error()==87:continue
            raise RuntimeError('Unable to verify whether another editor is running. Close it and retry.')
        try:
            buf=ctypes.create_unicode_buffer(32768);n=ctypes.c_uint32(len(buf))
            if not k.QueryFullProcessImageNameW(handle,0,buf,ctypes.byref(n)):
                raise RuntimeError('Unable to verify another editor process. Close it and retry.')
            if os.path.normcase(str(Path(buf.value).resolve()))==os.path.normcase(str((Path(root)/EXE).resolve())):
                raise RuntimeError('Another instance of this installation is still open. Close it and retry.')
        finally:k.CloseHandle(handle)

def replace_portable(root,package,health_check=None):
    if not (root/'portable.flag').is_file() or not (root/EXE).is_file() or not (root/'_internal').is_dir():raise ValueError('Not a supported portable layout')
    # Keep arbitrary documents, portable.flag and UserData untouched. Only owned entries are replaced.
    work=Path(tempfile.mkdtemp(prefix='.scarless-update-',dir=root)); backup=work/'backup'; backup.mkdir(); extracted=work/'new';extracted.mkdir()
    installed=[]; moved=[]; committed=False
    try:
        with zipfile.ZipFile(package) as z: validate_zip(z);z.extractall(extracted)
        new=extracted/APP
        if not (new/EXE).is_file() or not (new/'_internal').is_dir() or not (new/'portable.flag').is_file() or (new/'UserData').exists():raise ValueError('Invalid portable package')
        # The legacy root docs are also release-managed; do not touch arbitrary user files.
        names=[EXE,'_internal','LICENSE','README.md','README_ja.md','THIRD_PARTY_NOTICES.md','TRADEMARKS.md','RELEASE_CHECKLIST.md','OCR_APACHE_LICENSE.txt','WINDOWS_SIGNING.md','UPDATE_GUIDE.md','COPYRIGHT.md','PRIVACY.md','ThirdPartyNotices']
        for name in names:
            if not (new/name).exists():continue
            dest=root/name
            if dest.is_symlink():raise ValueError('Unexpected symlink in install')
            if dest.exists():dest.rename(backup/name);moved.append(name)
            (new/name).rename(dest);installed.append(name)
        if health_check is not None:health_check()
        committed=True
    except BaseException:
        for name in reversed(installed): (root/name).rename(new/name)
        for name in reversed(moved): (backup/name).rename(root/name)
        raise
    finally:
        if committed:shutil.rmtree(work,ignore_errors=True)
        elif not any(backup.iterdir()):shutil.rmtree(work,ignore_errors=True)

def mac_identity(bundle):
    subprocess.run(['/usr/bin/codesign','--verify','--deep','--strict',str(bundle)],check=True,capture_output=True)
    info=subprocess.run(['/usr/bin/codesign','-dv','--verbose=4',str(bundle)],capture_output=True,text=True,check=True).stderr
    team=re.search(r'^TeamIdentifier=([A-Z0-9]{10})$',info,re.M); ident=re.search(r'^Identifier=(.+)$',info,re.M)
    if not team or not ident:raise ValueError('Developer ID signing required for macOS update')
    return team.group(1),ident.group(1)

def replace_mac(bundle,package,health_check=None):
    if bundle.suffix!='.app' or not (bundle/'Contents'/'Info.plist').is_file():raise ValueError('Not an app bundle')
    identity=mac_identity(bundle)
    work=Path(tempfile.mkdtemp(prefix='.scarless-update-',dir=bundle.parent));old=work/'previous.app';new=work/'new';new.mkdir()
    committed=False
    try:
        with zipfile.ZipFile(package) as z:validate_zip(z,True)
        subprocess.run(['/usr/bin/ditto','-x','-k',str(package),str(new)],check=True)
        candidates=[p for p in new.iterdir() if p.suffix=='.app' and p.is_dir() and not p.is_symlink()]
        if len(candidates)!=1:raise ValueError('Expected exactly one app bundle')
        candidate=candidates[0]
        if mac_identity(candidate)!=identity:raise ValueError('App identity changed')
        subprocess.run(['/usr/sbin/spctl','--assess','--type','execute',str(candidate)],check=True,capture_output=True)
        bundle.rename(old)
        try:
            candidate.rename(bundle)
            if health_check:health_check()
            committed=True
        except BaseException:
            if bundle.exists():bundle.rename(work/'failed.app')
            old.rename(bundle)
            raise
    finally:
        # If rollback itself fails, retain the previous bundle for manual recovery.
        if committed or not old.exists():shutil.rmtree(work,ignore_errors=True)

def run_installer_update(root, package, version, restart, paths=()):
    """Use the per-user NSIS transaction; its startup probe precedes commit."""
    root=Path(root).resolve()
    local=os.environ.get('LOCALAPPDATA')
    if not local or root != (Path(local)/'Bayspair'/'PDF Editor'/'app').resolve():
        raise ValueError('Installer update requires the managed per-user installation.')
    if not (root/'.bayspair-installed').is_file() or not (root/EXE).is_file() or (root/'portable.flag').exists():
        raise ValueError('Not a supported installed application.')
    setup=package.with_name('Setup.exe')
    package.rename(setup)
    result=subprocess.run([str(setup),'/S'],cwd=str(setup.parent),env=clean_child_environment(),check=False)
    if result.returncode:
        raise RuntimeError(f'Installer update failed (exit {result.returncode}). The installer attempted to preserve the previous version.')
    # NSIS has already probed the new binary before discarding its backup.
    if restart or paths:
        if paths:launch_editor(root/EXE,version,True,paths=paths)
        else:launch_editor(root/EXE,version,True)
    setup.unlink(missing_ok=True)

def apply_job(job,progress=lambda text:None):
    folder=job.parent
    d=json.loads(job.read_text(encoding='utf-8'));kind=d['kind'];root=Path(d['root']).resolve();pkg=folder/'package.bin'
    progress('Verifying update signature...')
    manifest=verify_manifest((folder/'manifest.json').read_bytes());release=select_release(manifest,kind,architecture())
    if not release:raise ValueError('No approved newer release')
    cancelled=lambda:(folder/'cancel').exists()
    if cancelled():raise UpdateCancelled('Update cancelled')
    verify_package(pkg,release)
    progress('Waiting for the editor to close...')
    wait_for_exit(d['pid'],cancel=cancelled)
    if cancelled():raise UpdateCancelled('Update cancelled')
    progress('Checking that the release is still available...')
    _,approved=fetch(kind,architecture())
    if not approved or any(approved[k]!=release[k] for k in ('version','sha256','size')):raise ValueError('Update withdrawn or superseded; check again')
    if cancelled():raise UpdateCancelled('Update cancelled')
    paths=d.get('open_paths',[])
    if not isinstance(paths,list) or not all(isinstance(path,str) and path.lower().endswith('.pdf') for path in paths):raise ValueError('Invalid queued PDF paths')
    progress('Installing files and checking startup...')
    if kind.startswith('windows-') and sys.platform=='win32':
        no_other_windows(root)
        if kind=='windows-portable':
            replace_portable(root,pkg,lambda:launch_editor(root/EXE,release['version'],bool(d['restart'] or paths),paths=paths))
        elif kind=='windows-installer':run_installer_update(root,pkg,release['version'],bool(d['restart']),paths)
        else:raise ValueError('Unsupported Windows target')
    elif kind=='macos' and sys.platform=='darwin':
        r=subprocess.run(['/usr/bin/pgrep','-f','^'+re.escape(str(root/'Contents'/'MacOS'/APP))+'( |$)'],capture_output=True,text=True)
        if r.returncode!=1:raise RuntimeError('Close all editor instances and retry')
        replace_mac(root,pkg,lambda:launch_editor(root/'Contents'/'MacOS'/APP,release['version'],bool(d['restart'] or paths),paths=paths))
    else:raise ValueError('Wrong platform')
    (folder/'result.txt').write_text('Update installed successfully.\n',encoding='utf-8');pkg.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--job');mode.add_argument('--check-ui',action='store_true');mode.add_argument('--check-startup');mode.add_argument('--check-running');mode.add_argument('--open',nargs='*')
    p.add_argument('--version');a=p.parse_args()
    if a.check_ui:
        from update_progress import show_progress
        show_progress(lambda progress:progress('Startup test...'))
        return
    if a.open is not None:
        if sys.platform!='win32':p.error('Windows launcher only')
        from windows_launch_gate import launch_from_shell
        try:launch_from_shell(a.open)
        except Exception as exc:
            import ctypes;ctypes.windll.user32.MessageBoxW(None,str(exc),'Scarless PDF Editor',0x10)
            sys.exit(1)
        return
    if a.check_startup:
        if not a.version:p.error('--version required for startup probe')
        try:launch_editor(Path(a.check_startup),a.version,restart=False)
        except Exception:sys.exit(1)
        return
    if a.check_running:
        try:no_other_windows(Path(a.check_running))
        except Exception:sys.exit(1)
        return
    job=Path(a.job).resolve();folder=job.parent
    try:
        if sys.platform=='win32':
            from update_progress import show_progress
            from windows_launch_gate import installation_gate
            def guarded(progress):
                root=Path(json.loads(job.read_text(encoding='utf-8'))['root']).resolve()
                with installation_gate(root):
                    if (folder/'cancel').exists():raise UpdateCancelled('Update cancelled')
                    # The standalone progress window is visible and the launcher is gated.
                    (folder/'ui-ready').touch()
                    apply_job(job,progress)
            show_progress(guarded)
        elif sys.platform=='darwin':
            from update_progress import show_progress
            def mac_work(progress):
                if (folder/'cancel').exists():raise UpdateCancelled('Update cancelled')
                (folder/'ui-ready').touch()
                apply_job(job,progress)
            show_progress(mac_work)
        else:apply_job(job)
    except UpdateCancelled:
        (folder/'result.txt').write_text('Update cancelled. No files replaced.\n',encoding='utf-8');pkg=folder/'package.bin';pkg.unlink(missing_ok=True)
    except BaseException as e:
        (folder/'result.txt').write_text('Update failed: '+str(e)+'\n',encoding='utf-8')
        if sys.platform=='win32':
            try:
                from update_progress import show_failure
                show_failure(e,folder/'result.txt')
            except Exception:
                # Last-resort native dialog if the Qt helper cannot initialize.
                import ctypes;ctypes.windll.user32.MessageBoxW(None,'The update failed.\n'+str(e)+'\n'+str(folder/'result.txt'),'Scarless PDF Editor - Update failed',0x10)
        elif sys.platform=='darwin':
            try:
                from update_progress import show_failure
                show_failure(e,folder/'result.txt')
            except Exception:
                subprocess.run(['/usr/bin/osascript','-e','on run argv\n display alert "PDF Editor update failed" message (item 1 of argv)\nend run',str(e)],check=False)
        sys.exit(1)
if __name__=='__main__':main()
