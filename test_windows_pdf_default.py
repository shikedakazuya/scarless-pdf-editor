# SPDX-License-Identifier: AGPL-3.0-only
import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from windows_pdf_default import (APP, PROGID, CAP, is_default, installed_root,
                                 should_prompt, registration_values, settings_uri)

class DefaultPdfTests(unittest.TestCase):
    def test_default_and_prompt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'app';root.mkdir()
            launcher=root.parent/'ScarlessLauncher.exe';launcher.touch()
            exe=root/(APP+'.exe');exe.touch()
            self.assertTrue(is_default(root, str(launcher)))
            self.assertTrue(is_default(root, str(exe)))
            self.assertFalse(should_prompt(root,str(launcher),False))
            self.assertTrue(should_prompt(root,None,False))
            self.assertTrue(should_prompt(root,str(root/'other.exe'),False))
            self.assertFalse(should_prompt(root,None,True))
            self.assertFalse(should_prompt(None,None,False))
    def test_only_managed_installation(self):
        with patch('update_core.channel',return_value='windows-portable'):
            self.assertIsNone(installed_root())
        with patch('update_core.channel',return_value='store'):
            self.assertIsNone(installed_root())
    def test_candidate_registration(self):
        root=Path('/sample/app')
        values={(k,n):v for k,n,v in registration_values(root)}
        self.assertEqual(values[(CAP+r'\FileAssociations','.pdf')],PROGID)
        self.assertEqual(values[(r'Software\RegisteredApplications',APP)],CAP)
        self.assertIn('ScarlessLauncher.exe" --open "%1"',values[(r'Software\Classes'+'\\'+PROGID+r'\shell\open\command','')])
        self.assertFalse(any('UserChoice' in k for k,n in values))
        self.assertEqual(settings_uri(True),'ms-settings:defaultapps?registeredAppUser=Bayspair%20PDF%20Editor')
        self.assertEqual(settings_uri(False),'ms-settings:defaultapps')
