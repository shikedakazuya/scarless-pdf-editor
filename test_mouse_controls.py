# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
import mouse_controls as m
from test_preferences import FakeSettings
class MouseControlsTests(unittest.TestCase):
    def test_defaults_and_legacy(self):
        for k,v in m.DEFAULTS.items():self.assertEqual(m.binding(FakeSettings(),k),v)
        self.assertEqual(m.binding(FakeSettings({'preferences/move_modifier':'alt'}),'move_added'),'alt')
        self.assertEqual(m.binding(FakeSettings({'mouse/move_added':'ctrl+alt'}),'move_added'),'ctrl+alt')
    def test_default_conflict_free(self):self.assertIsNone(m.conflicts(m.DEFAULTS))
    def test_conflicts(self):
        for k,v in [('move_partial','shift'),('horizontal','ctrl'),('pan','left:ctrl')]:
            vals=dict(m.DEFAULTS);vals[k]=v;self.assertIsNotNone(m.conflicts(vals))
    def test_custom_native_action(self):
        vals=dict(m.DEFAULTS,edit_unit='alt',move_unit='shift+alt',move_partial='ctrl+alt')
        self.assertEqual(m.native_action('alt',vals,True,False),'edit_unit');self.assertEqual(m.native_action('shift+alt',vals,True,False),'move_unit');self.assertEqual(m.native_action('ctrl+alt',vals,True,True),'move_partial');self.assertEqual(m.native_action('ctrl+alt',vals,True,False),'select');self.assertEqual(m.native_action('ctrl',vals,True,True),'select')
    def test_invalid(self):self.assertEqual(m.binding(FakeSettings({'mouse/pan':'nonsense'}),'pan'),'middle:none')
