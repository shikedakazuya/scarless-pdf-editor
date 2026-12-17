# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
from preferences import setting, initial_tool, DIRECT_ACTIONS, translate
from pathlib import Path
class FakeSettings:
    def __init__(self,values=None):self.values=values or {}
    def value(self,k,d):return self.values.get(k,d)
class PreferenceTests(unittest.TestCase):
    def test_defaults(self):
        s=FakeSettings();self.assertEqual(setting(s,'language'),'en');self.assertEqual(setting(s,'workspace'),'view');self.assertEqual(setting(s,'layout'),'continuous');self.assertEqual(initial_tool('view'),'view')
    def test_persisted_choices(self):
        s=FakeSettings({'preferences/language':'ja','preferences/workspace':'edit','preferences/layout':'spread'});self.assertEqual(setting(s,'language'),'ja');self.assertEqual(initial_tool(setting(s,'workspace')),'smart_select');self.assertEqual(setting(s,'layout'),'spread')
    def test_invalid_choices(self):
        s=FakeSettings({'preferences/language':'xx','preferences/workspace':None,'preferences/layout':'other'});self.assertEqual(setting(s,'language'),'en');self.assertEqual(setting(s,'workspace'),'view');self.assertEqual(setting(s,'layout'),'continuous')
    def test_translation(self):
        self.assertEqual(translate('ja','Open'),'開く');self.assertEqual(translate('ja','View'),'閲覧');self.assertEqual(translate('en','Open'),'Open');self.assertEqual(translate('ja','My PDF'),'My PDF')
    def test_direct_actions(self):
        self.assertTrue({'direct','smart_select','move_text','edit_selection','advanced_edit','redact','replace'}<=DIRECT_ACTIONS);self.assertFalse({'text','note','objects','highlight','shape_rect'}&DIRECT_ACTIONS)
    def test_installer_registration(self):
        s=Path(__file__).with_name('installer.nsi').read_text(encoding='utf-8-sig');self.assertIn('StrCpy $LANGUAGE ${LANG_ENGLISH}',s);self.assertIn('Software\\Bayspair\\PDFEditor\\preferences',s);self.assertIn('SupportedTypes',s);self.assertNotIn('UserChoice',s)
