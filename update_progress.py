# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Independent Qt updater UI; stays alive after the editor exits."""
import queue
import threading


def show_progress(work):
    # Imported lazily: startup probes and the shell launcher do not need a GUI.
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QLabel, QProgressBar, QVBoxLayout

    app = QApplication.instance() or QApplication([])
    app.setStyle('Fusion')
    app.setApplicationName('Scarless PDF Editor Updater')

    class ProgressWindow(QDialog):
        def closeEvent(self, event):
            event.ignore()

        def reject(self):
            # Do not allow Escape or the window manager to stop file replacement.
            pass

    window = ProgressWindow()
    window.setWindowTitle('Scarless PDF Editor - Updating')
    window.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint |
                          Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowStaysOnTopHint)
    window.setFixedWidth(478)
    window.setStyleSheet('''
        QDialog { background: #ffffff; }
        QLabel { color: #243343; font-size: 13px; }
        QLabel#heading { font-size: 22px; font-weight: 600; color: #176a64; }
        QLabel#stage { color: #176a64; font-weight: 600; }
        QProgressBar { border: none; border-radius: 5px; background: #e6ecee; min-height: 10px; max-height: 10px; }
        QProgressBar::chunk { background: #24877e; border-radius: 5px; }
    ''')
    layout = QVBoxLayout(window)
    layout.setContentsMargins(28, 24, 28, 24)
    layout.setSpacing(12)
    title = QLabel('Installing update'); title.setObjectName('heading'); layout.addWidget(title)
    explanation = QLabel('Scarless PDF Editor will be available again when the update finishes. Please wait for this window to close.')
    explanation.setWordWrap(True); layout.addWidget(explanation)
    bar = QProgressBar(); bar.setRange(0, 0); bar.setTextVisible(False); layout.addWidget(bar)
    stage = QLabel('Preparing update...'); stage.setObjectName('stage'); stage.setWordWrap(True); layout.addWidget(stage)
    detail = QLabel('Your documents and saved settings are kept.'); detail.setWordWrap(True); layout.addWidget(detail)
    window.adjustSize()
    screen = app.primaryScreen()
    if screen is not None:
        window.move(screen.availableGeometry().center() - window.rect().center())

    messages = queue.Queue()
    errors = []
    worker = None
    timer = QTimer(window)

    def run():
        try:
            work(lambda text: messages.put(('stage', str(text))))
        except BaseException as exc:
            messages.put(('error', exc))
        else:
            messages.put(('done', None))

    def poll():
        while True:
            try:
                kind, value = messages.get_nowait()
            except queue.Empty:
                return
            if kind == 'stage':
                stage.setText(value)
                continue
            timer.stop()
            if kind == 'error':
                errors.append(value)
            window.done(0 if errors else 1)
            return

    def start():
        nonlocal worker
        worker = threading.Thread(target=run, name='ScarlessUpdater', daemon=False)
        worker.start()
        timer.start(80)

    timer.timeout.connect(poll)
    # The standalone window must be visible before the worker signals ui-ready.
    QTimer.singleShot(100, start)
    window.exec()
    if worker is not None:
        worker.join()
    if errors:
        raise errors[0]


def show_failure(error, log_path):
    """English UI, with unmodified OS diagnostics available separately."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    app.setStyle('Fusion')
    box = QMessageBox()
    box.setWindowTitle('Scarless PDF Editor - Update failed')
    box.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setText('The update did not finish successfully.')
    box.setInformativeText('Try opening Scarless PDF Editor again using your usual shortcut or executable. If it does not start, reinstall a known working version. Your existing PDF files are not part of the update.')
    box.setDetailedText(f'{error}\n\nUpdate log: {log_path}')
    box.addButton('Close', QMessageBox.ButtonRole.AcceptRole)
    box.exec()
