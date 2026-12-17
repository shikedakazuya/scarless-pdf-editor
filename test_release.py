# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import tempfile, unittest
from pathlib import Path
from release_info import portable_dir, APP, VERSION
class ReleaseTests(unittest.TestCase):
    def test_portable_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.assertIsNone(portable_dir(p)); (p/'portable.flag').touch(); self.assertEqual(portable_dir(p),p/'UserData'); self.assertFalse((p/'UserData').exists())
    def test_name_version(self):
        self.assertEqual(APP,'Bayspair PDF Editor'); self.assertRegex(VERSION, r'^\d+\.\d+\.\d+$')
        metadata = Path(__file__).with_name('version_windows.txt').read_text(encoding='utf-8')
        for field in ('FileVersion', 'ProductVersion'):
            self.assertIn(f"StringStruct('{field}','{VERSION}')", metadata)
        numeric = ','.join(VERSION.split('.') + ['0'])
        for field in ('filevers', 'prodvers'):
            self.assertIn(f'{field}=({numeric})', metadata)
    def test_license(self):
        text=Path(__file__).with_name('LICENSE').read_text(encoding='utf-8'); self.assertIn('GNU AFFERO GENERAL PUBLIC LICENSE',text); self.assertIn('Remote Network Interaction',text); self.assertIn('END OF TERMS AND CONDITIONS',text)

    def test_window_size_method_not_shadowed(self):
        import ast
        tree=ast.parse(Path(__file__).with_name('app.py').read_text(encoding='utf-8'))
        window=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Window')
        attrs={n.attr for n in ast.walk(window) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='self' and isinstance(n.ctx,ast.Store)}
        self.assertNotIn('size',attrs)
        self.assertIn('font_size_spin',attrs)

    def test_window_qt_api_names_not_shadowed(self):
        import ast
        tree=ast.parse(Path(__file__).with_name('app.py').read_text(encoding='utf-8'))
        window=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Window')
        methods={n.name for n in window.body if isinstance(n,ast.FunctionDef)}
        attrs={n.attr for n in ast.walk(window) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='self' and isinstance(n.ctx,ast.Store)}
        reserved={'size','move','render','scroll','actions','find','width','height','resize','show','hide','close','update','geometry','layout','parent','font','palette','windowTitle','statusBar','menuBar','centralWidget'}
        self.assertFalse((methods|attrs)&reserved)
        self.assertTrue({'move_page','render_page','find_text'}<=methods)
        self.assertTrue({'action_map','page_scroll','font_size_spin'}<=attrs)
        source=Path(__file__).with_name('app.py').read_text(encoding='utf-8')
        self.assertIn('w.move(x,y)',source)
        self.assertIn('self.move_page(-1)',source)
        self.assertIn('self.move_page(1)',source)
