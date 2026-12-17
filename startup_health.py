# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Test a frozen editor launch before accepting a portable update."""
import ctypes
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MARKER = 'SCARLESS_STARTUP_MARKER'
PROBE = 'SCARLESS_STARTUP_PROBE'


def clean_child_environment():
    env = os.environ.copy()
    # A one-file PyInstaller helper must not lend its extraction directory
    # or bootloader state to a different, long-lived frozen program.
    for key in list(env):
        if key.startswith('_PYI_') or key in (MARKER, PROBE, '_MEIPASS2'):
            env.pop(key, None)
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    if sys.platform == 'win32':
        if not ctypes.windll.kernel32.SetDllDirectoryW(None):
            raise OSError('Could not reset inherited Windows DLL directory')
    return env


def launch_editor(exe, version, restart=True, timeout=45, paths=()):
    """Require an actual startup acknowledgement; probe exits on Update on Quit.

    On failure, stop this child before the caller attempts rollback.
    """
    exe = Path(exe).resolve()
    with tempfile.TemporaryDirectory(prefix='scarless-health-') as directory:
        marker = Path(directory) / 'ready.txt'
        env = clean_child_environment()
        env[MARKER] = str(marker)
        if not restart:
            env[PROBE] = '1'
        child = subprocess.Popen([str(exe), *paths], cwd=str(exe.parent), env=env)
        try:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                code = child.poll()
                try:
                    ready = marker.read_text(encoding='ascii').strip() == version
                except (OSError, UnicodeError):
                    ready = False
                if ready and restart and code is None:
                    return
                if code is not None:
                    if ready and not restart and code == 0:
                        return
                    raise RuntimeError(f'Updated editor exited before startup confirmation (exit {code}).')
                time.sleep(.15)
            raise TimeoutError('Updated editor did not confirm startup.')
        except BaseException:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=10)
            raise


def mark_started(version):
    """Called on the editor GUI event loop, not on process creation."""
    name = os.environ.pop(MARKER, '')
    if name:
        Path(name).write_text(version + '\n', encoding='ascii')
