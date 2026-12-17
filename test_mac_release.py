# SPDX-License-Identifier: AGPL-3.0-only
import json, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch, Mock
from mac_release import preflight, notarize
from update_apply import replace_mac

class MacReleaseTests(unittest.TestCase):
    def test_preflight(self):
        with patch('mac_release.sys.platform','darwin'),patch('mac_release.platform.machine',return_value='arm64'),patch('mac_release.subprocess.check_output',return_value='  1) '+'A'*40+' "Developer ID Application: Example (8ULN98CHCB)"\n'),patch('mac_release.subprocess.run'),patch.dict('os.environ',{},clear=True):
            self.assertEqual(preflight(),('A'*40,'Scarless Notarization'))
    def test_notarization_rejects_even_exit_zero(self):
        with tempfile.TemporaryDirectory() as d,patch('mac_release.subprocess.run',return_value=Mock(returncode=0,stdout=json.dumps({'status':'Invalid'}),stderr='')):
            with self.assertRaisesRegex(RuntimeError,'not accepted'):notarize(Path('app.zip'),'profile',d,'app')
            self.assertTrue((Path(d)/'app-submission.json').is_file())
    def test_notarization_accepts(self):
        with tempfile.TemporaryDirectory() as d,patch('mac_release.subprocess.run',return_value=Mock(returncode=0,stdout=json.dumps({'status':'Accepted','id':'test-id'}),stderr='')):
            notarize(Path('app.zip'),'profile',d,'app')
            self.assertTrue((Path(d)/'app-notary-log.json').is_file())
    def test_mac_transaction(self):
        for fail in (False,True):
            with self.subTest(fail=fail),tempfile.TemporaryDirectory() as d:
                root=Path(d);bundle=root/'Editor.app';(bundle/'Contents').mkdir(parents=True);(bundle/'Contents'/'Info.plist').write_text('old');pkg=root/'update.zip'
                with zipfile.ZipFile(pkg,'w') as z:z.writestr('New.app/Contents/Info.plist','new')
                def command(args,**kwargs):
                    if args[0].endswith('ditto'):
                        with zipfile.ZipFile(args[3]) as z:z.extractall(args[4])
                    return Mock(returncode=0)
                def health():
                    self.assertEqual((bundle/'Contents'/'Info.plist').read_text(),'new')
                    self.assertTrue(any(root.glob('.scarless-update-*/previous.app')))
                    if fail:raise RuntimeError('startup failed')
                with patch('update_apply.mac_identity',return_value=('TEAM','id')),patch('update_apply.subprocess.run',side_effect=command):
                    if fail:
                        with self.assertRaisesRegex(RuntimeError,'startup failed'):replace_mac(bundle,pkg,health)
                    else:replace_mac(bundle,pkg,health)
                self.assertEqual((bundle/'Contents'/'Info.plist').read_text(),'old' if fail else 'new')
                self.assertFalse(list(root.glob('.scarless-update-*')))
