# SPDX-License-Identifier: AGPL-3.0-only
"""Offline Qt smoke test for the developer UI; uses temporary settings only."""
import os,tempfile
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import QSettings, QMimeData, QUrl, QPointF, Qt
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QApplication
from release_manager_qt import Manager, STYLE
from release_info import VERSION
from release_config import ReleaseConfig

app=QApplication([]);app.setStyle("Fusion");app.setStyleSheet(STYLE)
with tempfile.TemporaryDirectory() as d:
    root=Path(d);path=root/'Config.ini';local=QSettings(str(root/'qt.ini'),QSettings.Format.IniFormat);local.setValue('config_path',str(path));local.sync()
    with patch('release_manager_qt.QSettings',return_value=local),patch.object(Manager,'autoconnect'),patch.object(Manager,'error') as error:
        w=Manager();w.show();app.processEvents()
        w.account.setText('a'*32);w.key.setText(str(root/'update-private.pem'));assert w.save_config()
        cfg=ReleaseConfig(path);assert cfg.account=='a'*32 and cfg.private_key==str(root/'update-private.pem')
        expected_targets={'windows-portable-x64','windows-installer-x64','windows-portable-arm64','windows-installer-arm64','macos-arm64','macos-x64'}
        assert set(w.fields)==expected_targets, ('package targets',set(w.fields))
        # Windows TEMP can contain an 8.3 alias, while ReleaseConfig resolves it.
        # Compare the saved file itself, not the spelling of its path.
        displayed=Path(w.config_path.text())
        assert displayed.samefile(path), ('Config.ini location',displayed,path)
        assert w.config.path.samefile(path)
        assert Path(local.value('config_path')).samefile(path)
        w.load_config(path)
        assert w.account.text()=='a'*32 and w.key.text()==str(root/'update-private.pem')
        assert Path(w.config_path.text()).samefile(path)
        assert 'Connected' not in w.connection.text();assert w.client is None
        # The status card is not a child of the scrolling page.
        assert w.status.parentWidget() is w.status_card
        assert not w.scroll.isAncestorOf(w.status_card)
        assert not w.scroll.isAncestorOf(w.progress)
        assert not w.settings_dialog.isVisible()
        tile=w.fields['windows-portable-x64'];assert tile.value.text()=='ZIP'
        assert w.fields['windows-installer-x64'].value.text()=='EXE'
        pkg=root/f'Bayspair_PDF_Editor_{VERSION}-win32-amd64_Portable.zip';pkg.write_bytes(b'package')
        mime=QMimeData();mime.setUrls([QUrl.fromLocalFile(str(pkg))])
        event=QDropEvent(QPointF(10,10),Qt.DropAction.CopyAction,mime,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier)
        tile.dropEvent(event);assert event.isAccepted() and Path(tile.text()).samefile(pkg)
        assert tile.value.text()=='v'+VERSION and w.packages()=={'windows-portable-x64':str(pkg.resolve())}
        w.version.setText('99.99.99');assert tile.hint.text()=='Version mismatch'
        try:w.packages();raise AssertionError('Mismatched version was accepted')
        except ValueError:pass
        w.version.setText(VERSION)
        try:w.fields['windows-installer-x64'].setText(str(pkg));raise AssertionError('Wrong target was accepted')
        except ValueError:pass
        tile.clear();assert tile.value.text()=='ZIP' and not w.packages()
        w.resize(940,430);w.progress.show();w.status.setText('Uploading package...');app.processEvents();w.scroll.verticalScrollBar().setValue(w.scroll.verticalScrollBar().maximum());app.processEvents()
        assert w.status.isVisible() and w.progress.isVisible() and w.feed_status.isVisible()
        w.progress.hide();w.close();error.assert_not_called()
print('PASS: Release Manager Qt profile and package fields')
