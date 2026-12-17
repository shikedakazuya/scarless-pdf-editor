# SPDX-License-Identifier: AGPL-3.0-only
import os, plistlib, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import build_dev as dev
from dev_mode import DEV_ENV, DEV_NAME, DEV_BUNDLE_ID, is_dev
from release_info import portable_dir, VERSION

class DevBuildTests(unittest.TestCase):
    def test_source_flag_and_frozen_identity(self):
        with patch.dict(os.environ,{DEV_ENV:'1'}),patch.object(sys,'frozen',False,create=True):
            self.assertTrue(is_dev());self.assertIsNone(portable_dir())
        with patch.dict(os.environ,{DEV_ENV:'1'}),patch.object(sys,'frozen',True,create=True),patch.object(sys,'_scarless_dev',False,create=True):
            self.assertFalse(is_dev())
        with patch.object(sys,'frozen',True,create=True),patch.object(sys,'_scarless_dev',True,create=True):
            self.assertTrue(is_dev());self.assertIsNone(portable_dir())
    def test_platform_commands_are_local(self):
        for platform in ('darwin','win32'):
            args=dev.build_command(dev.ROOT,dev.WORK,platform)
            self.assertIn(DEV_NAME,args);self.assertIn('--runtime-hook',args);self.assertIn('--distpath',args)
            self.assertNotIn('--codesign-identity',args);self.assertNotIn('--add-binary',args)
            self.assertNotIn('release-candidate', ' '.join(args));self.assertIn('PySide6.QtMultimedia',args)
            if platform=='darwin':self.assertIn(DEV_BUNDLE_ID,args)
    def test_data_paths_are_absolute_and_independent_of_spec_location(self):
        import shutil
        with tempfile.TemporaryDirectory(prefix='Scarless project ') as tmp:
            root=Path(tmp)/'Project';root.mkdir()
            assets={'icon.svg':'.','icon.png':'.','toolbar_assets':'toolbar_assets',
                    'LICENSE':'.','OCR_APACHE_LICENSE.txt':'.','smart_copy_words.txt':'.','SMART_COPY_WORDS_LICENSE.txt':'.'}
            for name in assets:
                src=dev.ROOT/name
                if src.is_dir():shutil.copytree(src,root/name)
                else:shutil.copyfile(src,root/name)
            work=root/'dev-build'
            for system in ('darwin','win32'):
                args=dev.build_command(root,work,system)
                sources=[args[i+1] for i,arg in enumerate(args) if arg=='--add-data']
                self.assertEqual(sources,[f'{root.resolve()/name}:{dest}' for name,dest in assets.items()])
                for entry in sources:
                    source,dest=entry.rsplit(':',1)
                    self.assertTrue(Path(source).is_absolute())
                    self.assertTrue(Path(source).exists())
                self.assertEqual(args[args.index('--specpath')+1],str(work.resolve()))
            (root/'icon.svg').unlink()
            with self.assertRaisesRegex(FileNotFoundError,'icon.svg'):
                dev.build_command(root,work,'darwin')
    def test_plist_camera_without_pdf_handler(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'Info.plist';p.write_bytes(plistlib.dumps({'CFBundleExecutable':'dev','CFBundleDocumentTypes':[{}],'CFBundleIdentifier':'formal'}))
            self.assertEqual(dev.update_plist(p),'dev')
            info=plistlib.loads(p.read_bytes());self.assertEqual(info['CFBundleIdentifier'],DEV_BUNDLE_ID)
            self.assertEqual(info['CFBundleShortVersionString'],VERSION);self.assertIn('NSCameraUsageDescription',info)
            self.assertNotIn('CFBundleDocumentTypes',info);self.assertTrue(info['NSCameraUseContinuityCameraDeviceType'])
    def test_swap_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);candidate=root/'new';target=root/'current';candidate.mkdir();target.mkdir()
            (target/'version').write_text('old');(candidate/'version').write_text('new')
            original=Path.rename
            def fail_candidate(path,dest):
                if path==candidate:raise OSError('locked')
                return original(path,dest)
            with patch.object(Path,'rename',fail_candidate),self.assertRaises(OSError):dev.replace_output(candidate,target)
            self.assertEqual((target/'version').read_text(),'old')
            dev.replace_output(candidate,target);self.assertEqual((target/'version').read_text(),'new');self.assertFalse((root/'.previous-current').exists())
    def test_release_builder_never_includes_dev_runtime_hook(self):
        text=(dev.ROOT/'build_app.py').read_text()
        self.assertNotIn('dev_runtime_hook.py',text);self.assertNotIn('dev-output',text)
        self.assertIn('from mac_release import preflight',text)
