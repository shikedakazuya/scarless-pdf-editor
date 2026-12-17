# SPDX-License-Identifier: AGPL-3.0-only
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from contextlib import nullcontext
from windows_launch_gate import mutex_name,launch_from_shell
from update_apply import wait_for_exit,UpdateCancelled
from startup_health import launch_editor,MARKER

class UpdateExperienceTests(unittest.TestCase):
    def test_gate_is_per_installation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.assertEqual(mutex_name(root),mutex_name(root/'a'/'..'));self.assertNotEqual(mutex_name(root/'a'),mutex_name(root/'b'))
    def test_shell_opens_after_gate(self):
        from release_info import APP
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'app';root.mkdir();(root/'.bayspair-installed').touch();(root/(APP+'.exe')).touch();pdf=Path(d)/'doc.pdf';pdf.touch()
            with patch('windows_launch_gate.sys.executable',str(Path(d)/'ScarlessLauncher.exe')),patch('windows_launch_gate.installation_gate',return_value=nullcontext()) as gate,patch('windows_launch_gate.clean_child_environment',return_value={}),patch('windows_launch_gate.subprocess.Popen') as spawn:
                launch_from_shell([str(pdf)])
                gate.assert_called_once();self.assertTrue(gate.call_args.args[0].samefile(root))
                spawn.assert_called_once();args=spawn.call_args.args[0]
                self.assertEqual(len(args),2);self.assertTrue(Path(args[0]).samefile(root/(APP+'.exe')))
                self.assertTrue(Path(args[1]).samefile(pdf));self.assertTrue(Path(spawn.call_args.kwargs['cwd']).samefile(root))
    def test_queued_paths_reach_restarted_editor(self):
        def spawn(args,**kw):
            self.assertEqual(args[-1],'queued.pdf');Path(kw['env'][MARKER]).write_text('0.4.45\n');p=Mock();p.poll.return_value=None;return p
        with patch('startup_health.subprocess.Popen',side_effect=spawn):launch_editor('editor.exe','0.4.45',True,paths=['queued.pdf'])
    def test_cancel_wait_before_replacement(self):
        with patch('update_apply.sys.platform','linux'),self.assertRaises(UpdateCancelled):wait_for_exit(42,cancel=lambda:True)
    def test_stable_shell_launcher_is_outside_payload(self):
        s=Path(__file__).with_name('installer.nsi').read_text(encoding='utf-8-sig');self.assertIn('"$INSTDIR\\ScarlessLauncher.exe" --open "%1"',s);self.assertIn('IfFileExists "$INSTDIR\\ScarlessLauncher.exe" launcher_ready',s)
