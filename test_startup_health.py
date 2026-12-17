# SPDX-License-Identifier: AGPL-3.0-only
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from startup_health import clean_child_environment, launch_editor, MARKER, PROBE

class StartupHealthTests(unittest.TestCase):
    def test_clean_environment(self):
        with patch.dict(os.environ, {'_PYI_APPLICATION_HOME_DIR':'old', '_PYI_PARENT_PROCESS_LEVEL':'1', MARKER:'old', PROBE:'1'}):
            env=clean_child_environment()
        self.assertNotIn('_PYI_APPLICATION_HOME_DIR',env)
        self.assertNotIn('_PYI_PARENT_PROCESS_LEVEL',env)
        self.assertNotIn(MARKER,env)
        self.assertNotIn(PROBE,env)
        self.assertEqual(env['PYINSTALLER_RESET_ENVIRONMENT'],'1')
    def test_probe_success(self):
        def spawn(args,**kwargs):
            env=kwargs['env'];self.assertEqual(env[PROBE],'1')
            Path(env[MARKER]).write_text('0.4.41\n');p=Mock();p.poll.return_value=0;return p
        with patch('startup_health.subprocess.Popen',side_effect=spawn):
            launch_editor('editor.exe','0.4.41',False)
    def test_restart_success(self):
        def spawn(args,**kwargs):
            env=kwargs['env'];self.assertNotIn(PROBE,env)
            Path(env[MARKER]).write_text('0.4.41\n');p=Mock();p.poll.return_value=None;return p
        with patch('startup_health.subprocess.Popen',side_effect=spawn):
            launch_editor('editor.exe','0.4.41',True)
    def test_crash(self):
        p=Mock();p.poll.return_value=1
        with patch('startup_health.subprocess.Popen',return_value=p):
            with self.assertRaisesRegex(RuntimeError,'exit 1'):launch_editor('editor.exe','0.4.41')
    def test_timeout_stops_child(self):
        p=Mock();p.poll.return_value=None
        with patch('startup_health.subprocess.Popen',return_value=p):
            with self.assertRaises(TimeoutError):launch_editor('editor.exe','0.4.41',timeout=0)
        p.terminate.assert_called_once();p.wait.assert_called_once()
