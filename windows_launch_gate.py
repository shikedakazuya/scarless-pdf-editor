# SPDX-License-Identifier: AGPL-3.0-only
"""Per-installation Windows mutex shared by the updater and stable shell launcher."""
from contextlib import contextmanager
import ctypes,hashlib,os,subprocess,sys
from pathlib import Path
from startup_health import clean_child_environment

def mutex_name(root):
    normalized=os.path.normcase(str(Path(root).resolve()))
    return 'Local\\ScarlessUpdate-'+hashlib.sha256(normalized.encode('utf-8')).hexdigest()[:40]

@contextmanager
def installation_gate(root,timeout_ms=300000):
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p];k.CreateMutexW.restype=ctypes.c_void_p
    k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint32];k.WaitForSingleObject.restype=ctypes.c_uint32
    k.ReleaseMutex.argtypes=[ctypes.c_void_p];k.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=k.CreateMutexW(None,False,mutex_name(root))
    if not handle:raise OSError('Unable to establish the update lock.')
    owned=False
    try:
        result=k.WaitForSingleObject(handle,timeout_ms)
        if result not in (0,0x80):raise TimeoutError('The PDF editor is still updating. Try again after the update finishes.')
        owned=True;yield
    finally:
        if owned:k.ReleaseMutex(handle)
        k.CloseHandle(handle)

def launch_from_shell(paths):
    """The stable launcher is outside the replaceable app directory."""
    from release_info import APP
    root=Path(sys.executable).resolve().parent/'app';exe=root/(APP+'.exe')
    with installation_gate(root):
        if not (root/'.bayspair-installed').is_file() or not exe.is_file():raise FileNotFoundError('The editor installation is unavailable. Retry after setup finishes.')
        subprocess.Popen([str(exe),*[str(Path(p).resolve()) for p in paths if p.lower().endswith('.pdf')]],cwd=str(root),env=clean_child_environment())
