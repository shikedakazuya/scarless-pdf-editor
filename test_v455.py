# SPDX-License-Identifier: AGPL-3.0-only
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch,Mock
import pymupdf as fitz
from text_layer import runs,flatten,selection_text,selection_paragraph_text
from smart_copy import review_copy,clean_copy
from figure_copy import Figure
from mac_pdf_default import installed_bundle

class NewFeatures(unittest.TestCase):
    def test_indent_paragraph(self):
        with fitz.open() as d:
            p=d.new_page()
            for x,y,s in [(50,100,'The cells were maintained in medium and'),(50,112,'passaged every four days.'),(65,124,'K562 cells were maintained separately and'),(50,136,'used as a control.')]:p.insert_text((x,y),s,fontsize=10)
            r=runs(p);items=flatten(r);raw=selection_paragraph_text(r,items)
            self.assertEqual(raw.replace('\u2029','\n'),selection_text(r,items))
            self.assertEqual(clean_copy(raw,'english'),'The cells were maintained in medium and passaged every four days.\n\nK562 cells were maintained separately and used as a control.')
    def test_review_offset(self):
        text,choices=review_copy('First paragraph.\u2029fusion pro-\ntein','english')
        self.assertEqual(text,'First paragraph.\n\nfusion protein');self.assertEqual(text[choices[0].start:choices[0].end],'protein')
    def test_move_nested_and_undo(self):
        f=Figure('<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200" viewBox="0 0 200 200"><g transform="scale(2)"><rect x="10" y="10" width="10" height="10"/></g></svg>')
        k=f.objects()[0][0];before=f.bounds(k);self.assertTrue(f.move([k],15,8));after=f.bounds(k)
        for a,b in zip(after,[before[0]+15,before[1]+8,before[2]+15,before[3]+8]):self.assertAlmostEqual(a,b)
        f.restore();self.assertEqual(f.bounds(k),before)
    def test_association_path(self):
        # Patching sys.platform does not change pathlib's host path semantics.
        # Use a native absolute path for the simulated per-user Applications folder.
        with tempfile.TemporaryDirectory() as d:
            home=Path(d).resolve()
            bundle=home/'Applications'/'Scarless PDF Editor.app'
            mounted=home/'Volumes'/'Scarless'/'Scarless PDF Editor.app'
            with patch('mac_pdf_default.sys.platform','darwin'),patch('mac_pdf_default.sys.frozen',True,create=True),patch('mac_pdf_default.Path.home',return_value=home):
                with patch('mac_pdf_default.sys.executable',str(bundle/'Contents'/'MacOS'/'editor')):
                    self.assertEqual(installed_bundle(),bundle)
                    with patch('mac_pdf_default.sys.frozen',False):self.assertIsNone(installed_bundle())
                with patch('mac_pdf_default.sys.executable',str(mounted/'Contents'/'MacOS'/'editor')):
                    self.assertIsNone(installed_bundle())
                # Also exercise the actual system-wide macOS location on POSIX.
                # Windows Path('/Applications') has no drive and is not a POSIX path.
                if os.name=='posix':
                    system_bundle=Path('/Applications/Scarless PDF Editor.app')
                    with patch('mac_pdf_default.sys.executable',str(system_bundle/'Contents'/'MacOS'/'editor')):
                        self.assertEqual(installed_bundle(),system_bundle)
                    with patch('mac_pdf_default.sys.executable','/Volumes/Scarless/Scarless PDF Editor.app/Contents/MacOS/editor'):
                        self.assertIsNone(installed_bundle())
            with patch('mac_pdf_default.sys.platform','win32'),patch('mac_pdf_default.sys.frozen',True,create=True),patch('mac_pdf_default.sys.executable',str(bundle/'Contents'/'MacOS'/'editor')):
                self.assertIsNone(installed_bundle())

class AssociationNativeTests(unittest.TestCase):
    def test_default_requires_actual_installed_copy(self):
        import mac_pdf_default as m
        installed=Path('/Applications/Scarless PDF Editor.app')
        with patch.object(m,'installed_bundle',return_value=installed),patch.object(m,'log'),patch.object(m,'current_default',return_value=(installed,m.BUNDLE_ID)) as query:
            self.assertTrue(m.is_default())
            query.return_value=(Path('/Downloads/Scarless PDF Editor.app'),m.BUNDLE_ID)
            self.assertFalse(m.is_default())
            query.return_value=(installed,'com.apple.Preview')
            self.assertFalse(m.is_default())
            query.return_value=(None,None)
            self.assertFalse(m.is_default())
    def test_native_read_only_probe(self):
        import mac_pdf_default as m
        ws=Mock();typ=object()
        with patch.object(m,'_workspace',return_value=(ws,typ)):
            self.assertEqual(m.check_api(),(ws,typ))
            getattr(ws,m.SETTER).assert_not_called()
            setattr(ws,m.GETTER,None)
            with self.assertRaisesRegex(RuntimeError,'API unavailable'):m.check_api()
    def test_request_targets_installed_pdf_bundle(self):
        import mac_pdf_default as m
        ws=Mock();typ=object();foundation=Mock();callback=Mock()
        foundation.NSBundle.bundleWithURL_.return_value.bundleIdentifier.return_value=m.BUNDLE_ID
        installed=Path('/Applications/Scarless PDF Editor.app')
        with patch.dict('sys.modules',{'Foundation':foundation}),patch.object(m,'installed_bundle',return_value=installed),patch.object(m,'check_api',return_value=(ws,typ)),patch.object(m,'log'):
            m.request_default(callback)
            foundation.NSURL.fileURLWithPath_.assert_called_once_with(str(installed))
            args=getattr(ws,m.SETTER).call_args.args
            self.assertEqual(args[:2],(foundation.NSURL.fileURLWithPath_.return_value,typ))
            callback.assert_not_called();args[2](None);callback.assert_called_once_with('')
            callback.reset_mock();err=Mock();err.localizedDescription.return_value='Denied';err.domain.return_value='TestDomain';err.code.return_value=42
            args[2](err);callback.assert_called_once_with('Denied (TestDomain 42)')
            foundation.NSBundle.bundleWithURL_.return_value.bundleIdentifier.return_value='wrong'
            with self.assertRaisesRegex(RuntimeError,'unexpected bundle identifier'):m.request_default(callback)
