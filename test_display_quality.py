# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
from display_quality import raster_plan,MAX_PIXELS
from preferences import setting
from test_preferences import FakeSettings
class DisplayTests(unittest.TestCase):
    def test_quality_default(self):self.assertEqual(setting(FakeSettings(),'quality'),'high')
    def test_logical_dimensions_invariant(self):
        for q in ('standard','high','ultra'):
            self.assertEqual(raster_plan(595,842,.7,1,q)[0],(416,589))
    def test_quality_factors(self):
        for q,m in [('standard',1),('high',2),('ultra',3)]:self.assertAlmostEqual(raster_plan(600,800,.5,1,q)[3],.5*m)
    def test_high_dpi(self):
        logical,target,dpr,scale=raster_plan(600,800,.5,2,'high');self.assertEqual(logical,(300,400));self.assertEqual(target,(600,800));self.assertEqual(dpr,2);self.assertEqual(scale,2)
    def test_large_page_cap(self):
        logical,target,dpr,scale=raster_plan(600,800,5,2,'ultra');self.assertLessEqual(scale*scale*600*800,MAX_PIXELS+1);self.assertEqual(logical,(3000,4000));self.assertGreaterEqual(dpr,1)
    def test_quality_is_persistent_and_validated(self):
        self.assertEqual(setting(FakeSettings({'preferences/quality':'ultra'}),'quality'),'ultra');self.assertEqual(setting(FakeSettings({'preferences/quality':'oops'}),'quality'),'high')
