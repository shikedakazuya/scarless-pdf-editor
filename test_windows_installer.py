# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import json, os, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import windows_installer as wi
import sign_windows as sw
from build_app import app_source

class InstallerTests(unittest.TestCase):
    def test_unsigned_default(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sw.Path, 'home', return_value=Path(tmp)), patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(sw.signing_commands())
            with self.assertRaises(RuntimeError): sw.require_release_signing()
    def test_default_signing_config(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(sw.Path, 'home', return_value=Path(tmp)), patch.dict(os.environ, {}, clear=True):
            folder=Path(tmp)/'ScarlessSigning'; folder.mkdir()
            (folder/'windows-sign.json').write_text(json.dumps({'sign':['signtool','sign'],'verify':['signtool','verify','/pa']}))
            with patch('shutil.which',return_value='signtool'):
                self.assertEqual(sw.require_release_signing()['sign'][1],'sign')
    def test_sign_and_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); f=p/'a.exe'; f.touch(); c=p/'sign.json'
            c.write_text(json.dumps({'sign':['signtool','sign'],'verify':['signtool','verify','/pa']}))
            with patch.dict(os.environ,{sw.ENV:str(c)}),patch('sign_windows.subprocess.run') as run:
                sw.sign_file(f)
                self.assertEqual(run.call_count,2)
                self.assertEqual(run.call_args_list[0].args[0],['signtool','sign',str(f.resolve())])
                self.assertEqual(run.call_args_list[1].args[0],['signtool','verify','/pa',str(f.resolve())])
    def test_bad_config_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Path(tmp)/'sign.json'; c.write_text('{"sign":"shell"}')
            with patch.dict(os.environ,{sw.ENV:str(c)}),self.assertRaises(ValueError): sw.signing_commands()
    def test_source_includes_installer(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'src.zip'; app_source(out,'')
            with zipfile.ZipFile(out) as z:
                names=z.namelist()
                for name in ('installer.nsi','windows_installer.py','sign_windows.py'):
                    from release_info import VERSION
                    self.assertIn('Scarless_PDF_Editor_v'+VERSION+'/'+name,names)
    def test_fixed_per_user_and_no_default_override(self):
        text=(wi.ROOT/'installer.nsi').read_text(encoding='utf-8-sig')
        self.assertIn('RequestExecutionLevel user',text)
        self.assertNotIn('HKLM',text)
        self.assertNotIn('UserChoice',text)
        self.assertNotIn('RMDir /r "$INSTDIR"',text)
        self.assertIn('/SD IDNO IDNO keep_data',text)
        self.assertIn('!uninstfinalize',text)
    def test_payload_excludes_portable_data_and_signs_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); base=p/'base';base.mkdir();(base/(wi.APP+'.exe')).touch();(base/'_internal').mkdir();(base/'_internal'/'ScarlessUpdater.exe').touch();(base/'UserData').mkdir();(base/'portable.flag').touch();out=p/'setup.exe'
            notice=base/'ThirdPartyNotices'/'PySide6_WebEngine'/'pyside6_webengine-6.12.1.140.dist-info'/'licenses'/'LicenseRef-Qt-Commercial.txt'
            notice.parent.mkdir(parents=True);notice.write_bytes(b'license notice')
            def compile(args,**kwargs):
                payload=Path(next(a.split('=',1)[1] for a in args if 'PAYLOAD=' in a))
                candidate=Path(next(a.split('=',1)[1] for a in args if 'OUTPUT_EXE=' in a))
                self.assertFalse(payload.is_relative_to(p.resolve()))
                self.assertEqual((payload/notice.relative_to(base)).read_bytes(),notice.read_bytes())
                self.assertEqual(candidate.parent,payload.parent)
                self.assertFalse((payload/'UserData').exists());self.assertFalse((payload/'portable.flag').exists())
                self.assertTrue((payload/'.bayspair-installed').exists());candidate.write_bytes(b'MZ')
                self.assertTrue(any('SIGN_PYTHON=' in a for a in args))
            with patch.object(wi,'ROOT',p),patch.object(wi,'signing_commands',return_value={'sign':['x']}),patch.object(wi,'sign_file') as sign,patch.object(wi.subprocess,'run',side_effect=compile):
                # Windows TEMP may use an 8.3 short path; resolve() expands it.
                # Also exercise a different spelling on every platform.
                alternate = base / '..' / out.name
                result = wi.compile_installer(base, alternate, 'makensis')
                self.assertTrue(result.samefile(out))
                self.assertEqual(result.read_bytes(), b'MZ')
                sign.assert_called_once()
                args, kwargs = sign.call_args
                self.assertEqual(len(args), 1)
                self.assertFalse(kwargs)
                self.assertTrue(Path(args[0]).samefile(out))
    def test_failed_compile_removes_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); base=p/'base';base.mkdir();(base/(wi.APP+'.exe')).touch();(base/'_internal').mkdir();(base/'_internal'/'ScarlessUpdater.exe').touch();out=p/'setup.exe'
            def compile(args,**kwargs):
                candidate=Path(next(a.split('=',1)[1] for a in args if 'OUTPUT_EXE=' in a))
                candidate.touch();raise RuntimeError('compile failed')
            with patch.object(wi,'ROOT',p),patch.object(wi,'signing_commands',return_value=None),patch.object(wi.subprocess,'run',side_effect=compile),self.assertRaises(RuntimeError): wi.compile_installer(base,out,'makensis')
            self.assertFalse(out.exists())

    def test_installer_probes_before_commit_and_preserves_registration(self):
        text=(wi.ROOT/'installer.nsi').read_text(encoding='utf-8-sig')
        active=text.index('activate:')
        probe=text.index('--check-startup',active)
        self.assertLess(probe,text.index('WriteUninstaller',active))
        self.assertLess(probe,text.index('RMDir /r "$INSTDIR\\app.old"',active))
        self.assertIn('StrCmp $0 "0" 0 rollback_active',text)
        self.assertIn('StrCmp $QuietUpgrade "1" preserve_registration',text)
        self.assertIn('StrCmp $QuietUpgrade "1" desktop_done',text)
        self.assertIn('StrCmp $QuietUpgrade "1" assoc_done',text)
    def test_installer_update_waits_and_restarts(self):
        from update_apply import run_installer_update, EXE
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);root=p/'Bayspair'/'PDF Editor'/'app';root.mkdir(parents=True)
            (root/'.bayspair-installed').touch();(root/EXE).touch();pkg=p/'package.bin';pkg.write_bytes(b'fake')
            with patch.dict(os.environ,{'LOCALAPPDATA':tmp}),patch('update_apply.clean_child_environment',return_value={}),patch('update_apply.subprocess.run',return_value=Mock(returncode=0)) as run,patch('update_apply.launch_editor') as launch:
                run_installer_update(root,pkg,'0.4.43',True)
                self.assertEqual(run.call_args.args[0],[str(p/'Setup.exe'),'/S'])
                launch.assert_called_once_with(root.resolve()/EXE,'0.4.43',True)
                self.assertFalse((p/'Setup.exe').exists())
    def test_installer_failure_does_not_restart(self):
        from update_apply import run_installer_update, EXE
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);root=p/'Bayspair'/'PDF Editor'/'app';root.mkdir(parents=True)
            (root/'.bayspair-installed').touch();(root/EXE).touch();pkg=p/'package.bin';pkg.touch()
            with patch.dict(os.environ,{'LOCALAPPDATA':tmp}),patch('update_apply.clean_child_environment',return_value={}),patch('update_apply.subprocess.run',return_value=Mock(returncode=1)),patch('update_apply.launch_editor') as launch:
                with self.assertRaisesRegex(RuntimeError,'exit 1'):run_installer_update(root,pkg,'0.4.43',True)
                launch.assert_not_called()
    def test_installer_rejects_unmanaged_path(self):
        from update_apply import run_installer_update
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ,{'LOCALAPPDATA':tmp}),patch('update_apply.subprocess.run') as run:
                with self.assertRaises(ValueError):run_installer_update(Path(tmp),Path(tmp)/'package.bin','0.4.43',False)
                run.assert_not_called()
