# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Local native startup/rollback test; isolated temporary directory, no network."""
import hashlib
import sys
import tempfile
import zipfile
from pathlib import Path
from update_apply import APP, EXE, replace_portable, validate_zip
from startup_health import launch_editor


def snapshot(root):
    result = {}
    for file in sorted(root.rglob('*')):
        if file.is_file() and file.relative_to(root).parts[0] != 'UserData':
            with file.open('rb') as handle:
                result[file.relative_to(root).as_posix()] = hashlib.file_digest(handle, 'sha256').hexdigest()
    return result


def main():
    if sys.platform != 'win32':
        raise SystemExit('Run this test on Windows.')
    import tkinter as tk
    from tkinter import filedialog
    window = tk.Tk(); window.withdraw()
    try:
        name = filedialog.askopenfilename(title='Select the original v0.4.41 Portable ZIP', filetypes=[('ZIP files','*.zip')])
    finally:
        window.destroy()
    if not name:
        raise SystemExit('Cancelled.')
    with tempfile.TemporaryDirectory(prefix='scarless-rollback-test-') as folder:
        base = Path(folder)
        with zipfile.ZipFile(name) as archive:
            validate_zip(archive)
            archive.extractall(base / 'original')
        root = base / 'original' / APP
        if not (root/'portable.flag').is_file() or not (root/EXE).is_file():
            raise ValueError('Select a built portable ZIP, not the source ZIP.')
        print('Checking original v0.4.41 startup...', flush=True)
        launch_editor(root/EXE, '0.4.41', restart=False)
        sentinel = root/'UserData'/'rollback-test-sentinel.txt'
        sentinel.parent.mkdir(exist_ok=True); sentinel.write_text('preserve me', encoding='utf-8')
        before = snapshot(root)
        bad = base/'invalid-test-package.zip'
        with zipfile.ZipFile(bad,'w') as archive:
            archive.writestr(APP+'/'+EXE,b'Not a Windows executable. Local test only.')
            archive.writestr(APP+'/_internal/test.txt','synthetic test')
            archive.writestr(APP+'/portable.flag','')
        print('Testing failed startup and rollback (expected failure)...', flush=True)
        attempts = []
        def health():
            attempts.append(True)
            launch_editor(root/EXE,'0.4.42',restart=False)
        try:
            replace_portable(root,bad,health)
        except OSError as exc:
            if not attempts: raise
            print('Expected startup failure:', exc, flush=True)
        else:
            raise RuntimeError('Invalid executable unexpectedly started.')
        if before != snapshot(root) or sentinel.read_text(encoding='utf-8') != 'preserve me':
            raise RuntimeError('Rollback did not preserve original files.')
        print('Checking restored v0.4.41 startup...', flush=True)
        launch_editor(root/EXE,'0.4.41',restart=False)
        print('PASS: original files and UserData restored; old editor starts.', flush=True)

if __name__ == '__main__':
    main()
