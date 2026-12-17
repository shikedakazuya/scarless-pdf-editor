# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import unittest, xml.etree.ElementTree as ET
from toolbar_layout import TOOLBAR_ASSETS, TOOLBAR_ITEMS, PAGE_TOOLBAR_ITEMS, READING_LAYOUT_ITEMS
from pathlib import Path
class ToolbarTests(unittest.TestCase):
    def test_svg_assets(self):
        keys=[k for k in TOOLBAR_ITEMS if k!='|']+list(PAGE_TOOLBAR_ITEMS)+["layout_"+k for k,_ in READING_LAYOUT_ITEMS]; self.assertEqual(len(keys),len(set(keys)))
        for k in keys:
            p=TOOLBAR_ASSETS/(k+'.svg'); self.assertEqual(ET.parse(p).getroot().attrib['viewBox'],'0 0 24 24')
    def test_page_actions(self):
        self.assertEqual(PAGE_TOOLBAR_ITEMS,('insert','blank','up','down','extract','delete'))
        self.assertIn('left',TOOLBAR_ITEMS);self.assertIn('right',TOOLBAR_ITEMS)
        self.assertFalse(set(PAGE_TOOLBAR_ITEMS)&set(TOOLBAR_ITEMS))
    def test_logo(self):
        self.assertTrue((TOOLBAR_ASSETS/'bayspair_logo.svg').is_file())
        self.assertEqual((TOOLBAR_ASSETS/'bayspair_logo.png').read_bytes()[:8],b'\x89PNG\r\n\x1a\n')
    def test_build_includes_assets(self):
        s=Path(__file__).with_name('build_app.py').read_text(encoding='utf-8'); self.assertIn('toolbar_assets:toolbar_assets',s)
        import tempfile,zipfile
        from build_app import app_source,VERSION
        with tempfile.TemporaryDirectory() as tmp:
            archive=Path(tmp)/'source.zip';app_source(archive,'')
            with zipfile.ZipFile(archive) as z:
                for p in TOOLBAR_ASSETS.rglob('*'):
                    if p.is_file():self.assertIn('Scarless_PDF_Editor_v'+VERSION+'/toolbar_assets/'+p.relative_to(TOOLBAR_ASSETS).as_posix(),z.namelist())

    def test_raster_icons(self):
        import pymupdf as fitz
        keys=[k for k in TOOLBAR_ITEMS if k!='|']+list(PAGE_TOOLBAR_ITEMS)+['sidebar']+['layout_'+k for k,_ in READING_LAYOUT_ITEMS]
        for k in keys:
            for suffix,size in [('',24),('@2x',48)]:
                p=TOOLBAR_ASSETS/(k+suffix+'.png')
                self.assertEqual(p.read_bytes()[:8],b'\x89PNG\r\n\x1a\n',str(p))
                pm=fitz.Pixmap(str(p));self.assertEqual((pm.width,pm.height),(size,size));self.assertTrue(pm.alpha)
                a=pm.samples[3::4];self.assertGreater(max(a),0);self.assertEqual(min(a),0)
    def test_raster_runtime_and_packaging(self):
        s=Path(__file__).with_name('app.py').read_text(encoding='utf-8')
        self.assertIn('toolbar_icon(key)',s);self.assertIn("toolbar_icon('sidebar')",s)
        self.assertNotIn("QIcon(str(TOOLBAR_ASSETS",s)
        self.assertIn('copy_mode_icon(key)',s)
        self.assertIn('full_copy_mode_width(mode)',s) # full labels remain in the review dialog
        self.assertNotIn('self.copy_mode.setMaximumWidth',s)
        self.assertIn('icon.png:.',Path(__file__).with_name('build_app.py').read_text(encoding='utf-8'))
