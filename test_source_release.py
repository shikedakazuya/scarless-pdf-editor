# SPDX-License-Identifier: AGPL-3.0-only
import tempfile,unittest,zipfile
from pathlib import Path
from source_release import app_source, digest, safe_name, check_text, source_name
class SourceReleaseTests(unittest.TestCase):
    def test_deterministic_shared_archive(self):
        with tempfile.TemporaryDirectory() as t:
            a=Path(t)/'a.zip';b=Path(t)/'b.zip';app_source(a,'windows-lock');app_source(b,'mac-lock')
            self.assertEqual(digest(a),digest(b));self.assertTrue(source_name().endswith('_Source.zip'))
            with zipfile.ZipFile(a) as z:
                self.assertIsNone(z.testzip());names=z.namelist()
                self.assertTrue(any(n.endswith('/LICENSE') for n in names));self.assertTrue(any(n.endswith('/build_app.py') for n in names));self.assertTrue(any(n.endswith('/update_apply.py') for n in names));self.assertFalse(any('upstream-source/' in n or 'Config.ini' in n for n in names))
    def test_secret_rejected(self):
        for name in ('Config.ini','x/update-private.pem','../oops','UserData/foo','dist/app.exe','x/secret.pem'):
            with self.assertRaises(ValueError):safe_name(name)
        with self.assertRaises(ValueError):check_text('x.txt',b'-----BEGIN '+b'PRIVATE KEY-----\nsecret')
if __name__=='__main__':unittest.main()
