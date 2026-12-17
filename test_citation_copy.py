# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest
from citation_copy import candidates, remove_selected, raised_ranges
class CitationTests(unittest.TestCase):
    def test_candidates_and_explicit_removal(self):
        raw='Kim et al.⁹ reported 10⁶ cells [10–12]. CD4⁺ (13, 14) survived.'
        cs=candidates(raw);self.assertEqual([c.text for c in cs],['⁹','[10–12]','(13, 14)'])
        self.assertEqual(remove_selected(raw,[]),raw)
        self.assertEqual(remove_selected(raw,cs),'Kim et al. reported 10⁶ cells. CD4⁺ survived.')
    def test_raised_span_offsets(self):
        runs=[{'flags':0,'line_key':1},{'flags':1,'line_key':1},{'flags':0,'line_key':2}]
        items=[(0,0,{'c':'a'}),(1,0,{'c':'9'}),(2,0,{'c':'b'})]
        self.assertEqual(raised_ranges(runs,items),[(1,2)])
        self.assertEqual(candidates('a9\nb',[(1,2)])[0].text,'9')
    def test_not_auto_remove_ambiguous(self):
        raw='Equation (1) and [2]';cs=candidates(raw);self.assertEqual(len(cs),2);self.assertEqual(remove_selected(raw,[]),raw)
