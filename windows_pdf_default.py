# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Offer per-user PDF registration, leaving the actual default choice to Windows."""
import ctypes
import os
import sys
from pathlib import Path
from urllib.parse import quote
from release_info import APP, DISPLAY_NAME

PROGID = 'Bayspair.PDFEditor.Installed'
CAP = r'Software\Bayspair\PDFEditorRegistration\Capabilities'
DEFAULT_SETTINGS = 'ms-settings:defaultapps'


def installed_root():
    from update_core import channel
    if channel() != 'windows-installer':
        return None
    root = Path(sys.executable).resolve().parent
    expected = Path(os.environ.get('LOCALAPPDATA', '')) / 'Bayspair' / 'PDF Editor' / 'app'
    if root != expected.resolve() or not (root.parent / 'ScarlessLauncher.exe').is_file():
        return None
    return root


def default_executable():
    """Query the effective shell association, not merely an Open With registration."""
    fn = ctypes.WinDLL('shlwapi').AssocQueryStringW
    fn.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_wchar_p,
                   ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    fn.restype = ctypes.c_long
    count = ctypes.c_uint32(32768)
    buf = ctypes.create_unicode_buffer(count.value)
    # ASSOCF_NONE, ASSOCSTR_EXECUTABLE, file extension, verb.
    result = fn(0, 2, '.pdf', 'open', buf, ctypes.byref(count))
    return buf.value if result == 0 and buf.value else None


def is_default(root, executable):
    if not executable:
        return False
    candidate = os.path.normcase(str(Path(executable).resolve()))
    return candidate in {os.path.normcase(str(p.resolve())) for p in
                         (root.parent / 'ScarlessLauncher.exe', root / (APP + '.exe'))}


def registration_values(root):
    exe = root / (APP + '.exe')
    launcher = root.parent / 'ScarlessLauncher.exe'
    command = f'"{launcher}" --open "%1"'
    icon = f'"{exe}",0'
    cls = r'Software\Classes' + '\\'
    prog = cls + PROGID
    application = cls + 'Applications\\' + exe.name
    return [(prog, '', 'PDF Document (Scarless PDF Editor)'),
            (prog + r'\DefaultIcon', '', icon),
            (prog + r'\shell\open\command', '', command),
            (cls + r'.pdf\OpenWithProgids', PROGID, ''),
            (application, 'FriendlyAppName', DISPLAY_NAME),
            (application + r'\shell\open\command', '', command),
            (application + r'\SupportedTypes', '.pdf', ''),
            (application + r'\DefaultIcon', '', icon),
            (CAP, 'ApplicationName', DISPLAY_NAME),
            (CAP, 'ApplicationDescription', 'Local PDF editor'),
            (CAP, 'ApplicationIcon', icon),
            (CAP + r'\FileAssociations', '.pdf', PROGID),
            (r'Software\RegisteredApplications', APP, CAP)]


def register_candidate(root):
    """Explicit user action only; never modify the protected default selection."""
    import winreg
    if root != installed_root():
        raise ValueError('Not a managed installation.')
    for key, name, value in registration_values(root):
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as handle:
            winreg.SetValueEx(handle, name, 0, winreg.REG_SZ, value)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)


def settings_uri(registered):
    return DEFAULT_SETTINGS + ('?registeredAppUser=' + quote(APP, safe='') if registered else '')


def should_prompt(root, executable, suppressed):
    return root is not None and not suppressed and not is_default(root, executable)
