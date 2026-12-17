# SPDX-License-Identifier: AGPL-3.0-only
"""Offline test of the real Qt updater window, including failure propagation."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QProgressBar
from PySide6.QtCore import QTimer
from update_progress import show_progress
import threading

app=QApplication([])
visible=threading.Event()
observed=[]

def inspect():
    windows=[w for w in app.topLevelWidgets() if isinstance(w,QDialog) and w.isVisible()]
    if windows:
        w=windows[0]
        observed.extend([w.windowTitle(),*[label.text() for label in w.findChildren(QLabel)]])
        assert w.findChild(QProgressBar).maximum()==0
        w.reject()
        assert w.isVisible(), 'Escape must not dismiss an active update'
        visible.set()
    else:
        QTimer.singleShot(10,inspect)

QTimer.singleShot(0,inspect)
def ok(progress):
    if not visible.wait(3):raise RuntimeError('Updater window was not visible')
    progress('Checking startup...')
show_progress(ok)
assert 'Installing update' in observed
assert all(not any('\u3040'<=c<='\u9fff' for c in s) for s in observed)
assert not any(w.isVisible() for w in app.topLevelWidgets() if isinstance(w,QDialog))

def fail(progress):
    progress('Installing files...')
    raise RuntimeError('synthetic update failure')
try:show_progress(fail)
except RuntimeError as exc:assert str(exc)=='synthetic update failure'
else:raise AssertionError('Updater swallowed the failure')
assert not any(w.isVisible() for w in app.topLevelWidgets() if isinstance(w,QDialog))
print('PASS: Qt updater progress, English UI, protected close, failure propagation')
