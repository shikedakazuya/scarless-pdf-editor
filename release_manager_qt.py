# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Qt developer UI. All network and signing operations run off the GUI thread."""
import os, queue, sys, threading
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QSettings, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QGridLayout,QLabel,QLineEdit,QPushButton,QPlainTextEdit,QGroupBox,QFileDialog,QMessageBox,QDialog,QDialogButtonBox,QCheckBox,QProgressBar,QScrollArea,QInputDialog,QFrame)
from release_manager import TARGETS,ROOT,VERSION,create_manifest,artifact_identity
from release_config import ReleaseConfig,DEFAULT_CONFIG
from r2_publish import Publisher,make_client,status_text,HISTORY,BUCKET
from update_core import FEED,MAX_FEED,open_url,verify_manifest

STYLE='''QWidget{font-size:13px;color:#25354a;background:#f3f6f9;} QGroupBox{background:white;border:1px solid #d9e2ed;border-radius:8px;margin-top:12px;padding:12px 8px 8px;font-weight:600;} QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 5px;background:#f3f6f9;} QLineEdit,QPlainTextEdit{background:white;border:1px solid #c7d3e1;border-radius:5px;padding:6px;} QPushButton{background:white;border:1px solid #c7d3e1;border-radius:5px;padding:7px 12px;} QPushButton:hover{background:#e5eef8;} QPushButton#primary{background:#176a64;color:white;font-weight:600;border:0;} QPushButton:disabled{color:#98a3ae;background:#e9edf1;} QLabel#title{font-size:23px;font-weight:700;color:#183d4a;} QLabel#muted{color:#65788a;} QFrame#statusCard{background:white;border:1px solid #d9e2ed;border-radius:8px;} QLabel#operationStatus{font-size:13px;font-weight:600;color:#183d4a;background:transparent;} QLabel#feedStatus{font-size:12px;color:#65788a;background:transparent;} QProgressBar{border:0;background:#e0e9ef;border-radius:4px;max-height:6px;} QProgressBar::chunk{background:#176a64;} QFrame#packageTile{background:#f8fafc;border:1px dashed #b7c8d5;border-radius:8px;} QFrame#packageTile:hover{background:#edf6f5;border-color:#176a64;} QFrame#packageTile[filled="true"]{background:#edf7f3;border:1px solid #83b6a8;} QFrame#packageTile[dragging="true"]{background:#d8f1eb;border:2px solid #176a64;} QFrame#packageTile QLabel{background:transparent;} QLabel#packageType{font-size:25px;font-weight:800;color:#a5b6c4;} QLabel#packageVersion{font-size:21px;font-weight:700;color:#176a64;} QLabel#packageVersionMismatch{font-size:21px;font-weight:700;color:#a15b20;} QLabel#packageHint{font-size:11px;color:#738497;} QPushButton#clearPackage{padding:2px 7px;font-size:12px;}'''

class PackageTile(QFrame):
    def __init__(self,target,version,report):
        super().__init__();self.target=target;self.current_version=version;self.report=report;self._path='';self._version=''
        self.setObjectName('packageTile');self.setProperty('filled',False);self.setProperty('dragging',False);self.setAcceptDrops(True);self.setMinimumHeight(116)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout=QVBoxLayout(self);layout.setContentsMargins(12,8,12,8);layout.setSpacing(4)
        self.value=QLabel();self.value.setAlignment(Qt.AlignmentFlag.AlignCenter);layout.addWidget(self.value,1)
        self.hint=QLabel('Drop file or click to browse');self.hint.setObjectName('packageHint');self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter);layout.addWidget(self.hint)
        for label in (self.value,self.hint):label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.clear_button=QPushButton('Clear');self.clear_button.setObjectName('clearPackage');self.clear_button.clicked.connect(self.clear);layout.addWidget(self.clear_button,0,Qt.AlignmentFlag.AlignHCenter)
        self.refresh()
    def text(self):return self._path
    def setText(self,path):
        if not path:self.clear();return
        p=Path(path);target,version=artifact_identity(p)
        if not p.is_file():raise ValueError('Package file not found.')
        if target!=self.target:raise ValueError('This artifact belongs in '+target+', not '+self.target+'.')
        self._path=str(p.resolve());self._version=version;self.refresh()
    def clear(self):self._path='';self._version='';self.refresh()
    def refresh(self):
        filled=bool(self._path);mismatch=filled and self._version!=self.current_version().strip()
        self.setProperty('filled',filled);self.value.setObjectName('packageVersionMismatch' if mismatch else 'packageVersion' if filled else 'packageType')
        self.value.setText('v'+self._version if filled else 'EXE' if 'installer' in self.target else 'ZIP')
        self.hint.setText('Version mismatch' if mismatch else 'Ready' if filled else 'Drop file or click to browse');self.clear_button.setVisible(filled)
        self.setToolTip(Path(self._path).name if filled else 'Select '+self.target)
        for w in (self,self.value):w.style().unpolish(w);w.style().polish(w);w.update()
    def choose(self):
        if not self.isEnabled():return
        filt='Installer (*.exe)' if 'installer' in self.target else 'ZIP (*.zip)'
        path,_=QFileDialog.getOpenFileName(self,'Select '+self.target,self._path or str(ROOT/'release-candidate'),filt)
        if path:self.assign(path)
    def assign(self,path):
        try:self.setText(path);return True
        except (ValueError,OSError) as e:self.report('Invalid package',e);return False
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:self.choose()
        else:super().mouseReleaseEvent(event)
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if self.isEnabled() and len(urls)==1 and urls[0].isLocalFile():
            try:
                target,_=artifact_identity(urls[0].toLocalFile())
                if target!=self.target:raise ValueError('Wrong target')
            except ValueError:event.ignore();return
            event.acceptProposedAction();self.setProperty('dragging',True);self.refresh()
        else:event.ignore()
    def dragLeaveEvent(self,event):self.setProperty('dragging',False);self.refresh();event.accept()
    def dropEvent(self,event):
        self.setProperty('dragging',False);self.refresh();urls=event.mimeData().urls()
        if self.isEnabled() and len(urls)==1 and urls[0].isLocalFile() and self.assign(urls[0].toLocalFile()):event.acceptProposedAction()
        else:event.ignore()


class Manager(QMainWindow):
    def __init__(self):
        super().__init__();self.setWindowTitle('Scarless Release Manager');self.resize(940,700)
        self.client=None;self.client_account=None;self.busy=False;self.events=queue.Queue();self.fields={};self.controls=[];self.config=None
        self.local=QSettings('Scarless Editing','Release Manager')
        shell=QWidget();self.setCentralWidget(shell);fixed=QVBoxLayout(shell);fixed.setContentsMargins(22,16,22,12);fixed.setSpacing(9)
        title=QLabel('Scarless Release Manager');title.setObjectName('title')
        self.connection=QLabel('Not connected');self.connection.setObjectName('muted')
        header=QHBoxLayout();header.addWidget(title,1);header.addWidget(self.connection);header.addWidget(self.button('Settings',self.show_settings));fixed.addLayout(header)
        self.status_card=QFrame();self.status_card.setObjectName('statusCard');fixed.addWidget(self.status_card)
        status_layout=QVBoxLayout(self.status_card);status_layout.setContentsMargins(12,8,12,8);status_layout.setSpacing(5)
        self.status=QLabel('Ready');self.status.setObjectName('operationStatus');self.status.setWordWrap(True);self.status.setTextFormat(Qt.TextFormat.PlainText);status_layout.addWidget(self.status)
        self.feed_status=QLabel('Live feed: not checked');self.feed_status.setObjectName('feedStatus');self.feed_status.setWordWrap(True);self.feed_status.setTextFormat(Qt.TextFormat.PlainText);status_layout.addWidget(self.feed_status)
        self.progress=QProgressBar();self.progress.setRange(0,0);self.progress.setTextVisible(False);self.progress.hide();status_layout.addWidget(self.progress)
        self.scroll=scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFrameShape(QFrame.Shape.NoFrame);fixed.addWidget(scroll,1)
        panel=QWidget();scroll.setWidget(panel);outer=QVBoxLayout(panel);outer.setContentsMargins(0,0,3,0);outer.setSpacing(10)
        self.settings_dialog=QDialog(self);self.settings_dialog.setWindowTitle('Settings — Developer profile');self.settings_dialog.resize(800,300)
        f=QFormLayout(self.settings_dialog)
        self.config_path=QLineEdit();self.config_path.setReadOnly(True)
        f.addRow('Config.ini',self.row(self.config_path,self.button('Open…',self.choose_config),self.button('Save as…',self.save_as)))
        self.account=QLineEdit();f.addRow('Cloudflare Account ID',self.account);self.controls.append(self.account)
        self.key=QLineEdit();self.controls.append(self.key);f.addRow('Private signing key',self.row(self.key,self.button('Browse…',lambda:self.browse(self.key,'PEM (*.pem);;All files (*)'))))
        self.settings_connection=QLabel('Not connected');self.settings_connection.setObjectName('muted')
        f.addRow(self.row(self.button('Connect',self.connect),self.button('Disconnect',self.disconnect),self.settings_connection))
        f.addRow(self.row(self.button('Forget saved credentials',self.forget),self.button('Forget signing passphrase',self.forget_signing)))
        f.addRow(QLabel('INI: settings only. Secrets: OS credential store.'))
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);close.rejected.connect(self.settings_dialog.reject);f.addRow(close)
        self.settings_dialog.finished.connect(lambda _:self.save_config())
        self.publishing_box=actions=QGroupBox('Publishing');outer.addWidget(actions);a=QVBoxLayout(actions)
        a.addWidget(self.row(self.button('Sign & Publish',lambda:self.remote('publish'),True),self.button('Disable Updates',lambda:self.remote('disable')),self.button('Enable / Renew',lambda:self.remote('enable')),self.button('Check live feed',self.live)))
        a.addWidget(self.row(self.button('Prepare enabled manifest',lambda:self.prepare(True)),self.button('Prepare disabled manifest',lambda:self.prepare(False)),self.button('History',self.history),self.button('Restore feed',lambda:self.remote('restore'))))
        self.package_box=packages=QGroupBox('Release Packages');outer.addWidget(packages);p=QVBoxLayout(packages)
        self.version=QLineEdit(VERSION);self.controls.append(self.version);p.addWidget(self.row(QLabel('Version'),self.version,self.button('Detect built packages',self.detect)))
        grid=QGridLayout();grid.setHorizontalSpacing(12);grid.setVerticalSpacing(8);p.addLayout(grid)
        for col,label in enumerate(('Windows Portable','Windows Installer','macOS Update'),1):
            h=QLabel(label);h.setAlignment(Qt.AlignmentFlag.AlignCenter);grid.addWidget(h,0,col);grid.setColumnStretch(col,1)
        for row,arch in enumerate(('x64','arm64'),1):
            h=QLabel('x64 (Intel / AMD)' if arch=='x64' else 'ARM64');grid.addWidget(h,row,0)
            for col,kind in enumerate(('windows-portable','windows-installer','macos'),1):
                target=kind+'-'+arch;tile=PackageTile(target,self.version.text,self.error);self.fields[target]=tile;self.controls.append(tile);grid.addWidget(tile,row,col)
        self.version.textChanged.connect(lambda _: [t.refresh() for t in self.fields.values()])
        self.notes=QPlainTextEdit('Improved update experience and release management.');self.notes.setMaximumHeight(90);self.controls.append(self.notes);p.addWidget(QLabel('Release notes'));p.addWidget(self.notes)
        outer.addStretch(1)
        self.account.editingFinished.connect(self.account_changed);self.key.editingFinished.connect(self.save_config)
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(100)
        self.load_config(Path(self.local.value('config_path',str(DEFAULT_CONFIG))))
        QTimer.singleShot(0,self.autoconnect)
    def show_settings(self):
        self.settings_dialog.exec()
    def row(self,*widgets):
        w=QWidget();h=QHBoxLayout(w);h.setContentsMargins(0,0,0,0)
        for child in widgets:h.addWidget(child,1 if isinstance(child,QLineEdit) else 0)
        return w
    def button(self,text,slot,primary=False):
        b=QPushButton(text);b.clicked.connect(lambda _=False:slot());self.controls.append(b)
        if primary:b.setObjectName('primary')
        return b
    def error(self,title,e):QMessageBox.warning(self,title,str(e))
    def browse(self,ed,filter):
        path,_=QFileDialog.getOpenFileName(self,'Select file',ed.text() or str(ROOT),filter)
        if path:
            ed.setText(path)
            if ed is self.key:self.save_config()
    def load_config(self,path):
        try:
            self.config=ReleaseConfig(path);self.config_path.setText(str(self.config.path));self.account.setText(self.config.account);self.key.setText(self.config.private_key)
            self.local.setValue('config_path',str(self.config.path));self.disconnect()
        except Exception as e:
            self.error('Unable to open profile',e)
    def save_config(self):
        if not self.config:return False
        try:
            self.config.account=self.account.text().strip();self.config.private_key=self.key.text().strip();self.config.save();return True
        except Exception as e:self.error('Unable to save profile',e);return False
    def choose_config(self):
        path,_=QFileDialog.getOpenFileName(self,'Open developer profile',self.config_path.text(),'INI (*.ini)')
        if path:self.load_config(path);self.autoconnect()
    def save_as(self):
        path,_=QFileDialog.getSaveFileName(self,'Save developer profile',self.config_path.text(),'INI (*.ini)')
        if not path:return
        if Path(path).resolve()==self.config.path:self.save_config();return
        try:
            # A new profile has its own vault slots; don't silently clone secrets.
            cfg=ReleaseConfig(path);cfg.account=self.account.text().strip();cfg.private_key=self.key.text().strip();cfg.save();self.load_config(path);self.autoconnect()
        except Exception as e:self.error('Unable to save profile',e)
    def account_changed(self):
        if self.config and self.config.account!=self.account.text().strip():self.disconnect()
        self.save_config()
    def disconnect(self):self.client=None;self.client_account=None;self.connection.setText('Not connected');self.settings_connection.setText('Not connected')
    def forget_signing(self):
        if not self.config:return
        try:self.config.forget('signing');self.status.setText('Saved signing passphrase removed.')
        except Exception as e:self.error('Credential store',e)
    def forget(self):
        if not self.config:return
        if QMessageBox.question(self,'Forget credentials','Remove saved R2 credentials and signing passphrase for this profile?')!=QMessageBox.StandardButton.Yes:return
        try:self.config.forget();self.disconnect();self.status.setText('Saved credentials removed.')
        except Exception as e:self.error('Credential store',e)
    def detect(self,only_portable=False):
        for t,ed in self.fields.items():
            if only_portable and t!='windows-portable-x64':continue
            kind,arch=t.rsplit('-',1);aliases={'x64':('amd64','x86_64','x64'),'arm64':('arm64','aarch64')}[arch]
            platform='win32' if kind.startswith('windows') else 'darwin'
            ending='Portable.zip' if kind.endswith('portable') else ('Setup.exe' if kind.endswith('installer') else 'Update.zip')
            matches=[f for f in (ROOT/'release-candidate').glob(f'{self.version.text().strip()}-{platform}-*/*{ending}') if any(f.parent.name.endswith('-'+x) for x in aliases)]
            if matches and not ed.text():ed.assign(str(sorted(matches)[-1]))
    def run_task(self,label,fn,done=None):
        if self.busy:return
        self.busy=True;self.progress.show();self.status.setText(label);self.done=done
        for c in self.controls:c.setEnabled(False)
        def work():
            try:self.events.put(('done',fn()))
            except Exception as e:self.events.put(('error',str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        while True:
            try:k,v=self.events.get_nowait()
            except queue.Empty:return
            if k=='progress':self.status.setText(v);continue
            self.busy=False;self.progress.hide()
            for c in self.controls:c.setEnabled(True)
            callback,self.done=self.done,None
            if k=='error':
                if self.feed_status.text().startswith(('Live feed: change in progress','Live feed: checking')):self.feed_status.setText('Live feed: unverified — use Check live feed.')
                self.status.setText('Operation failed: '+v);self.error('Operation failed',v)
            else:
                self.status.setText(v if isinstance(v,str) else 'Completed')
                if callback:
                    try:callback(v)
                    except Exception as e:self.error('Operation completed; local settings not saved',e)
    def autoconnect(self):
        if not self.config or not self.config.account or self.busy:return
        try:creds=self.config.get_r2()
        except Exception as e:self.status.setText('Credential store unavailable: '+str(e));return
        if creds:self.verify_connection(*creds,remember=None)
    def connect(self):
        if not self.save_config():return
        dlg=QDialog(self);dlg.setWindowTitle('Cloudflare R2 credentials');f=QFormLayout(dlg)
        access=QLineEdit();secret=QLineEdit();secret.setEchoMode(QLineEdit.EchoMode.Password);remember=QCheckBox('Remember in OS credential store');remember.setChecked(True)
        try:
            stored=self.config.get_r2()
            if stored:access.setText(stored[0]);secret.setText(stored[1])
        except Exception:pass
        f.addRow('Access Key ID',access);f.addRow('Secret Access Key',secret);f.addRow(remember)
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);b.accepted.connect(dlg.accept);b.rejected.connect(dlg.reject);f.addRow(b)
        if dlg.exec():self.verify_connection(access.text(),secret.text(),remember.isChecked())
    def verify_connection(self,access,secret,remember):
        aid=self.account.text().strip();self.disconnect()
        def work():
            c=make_client(aid,access,secret);c.list_objects_v2(Bucket=BUCKET,MaxKeys=1);return c
        def done(c):
            self.client=c;self.client_account=aid;self.connection.setText('Connected · '+BUCKET);self.settings_connection.setText('Connected · '+BUCKET);self.status.setText('R2 connection verified.')
            if remember is True:self.config.save_r2(access,secret)
            elif remember is False:self.config.forget('r2')
        self.run_task('Connecting to R2…',work,done)
    def passphrase(self):
        if not self.save_config():return None
        try:
            stored=self.config.get_passphrase()
            if stored is not None:return stored,False
        except Exception:pass
        dlg=QDialog(self);dlg.setWindowTitle('Unlock signing key');f=QFormLayout(dlg)
        pw=QLineEdit();pw.setEchoMode(QLineEdit.EchoMode.Password);remember=QCheckBox('Remember signing passphrase in OS credential store');remember.setChecked(False)
        f.addRow('Passphrase',pw);f.addRow(remember);f.addRow(QLabel('Optional: keeping the signing passphrase separate provides stronger protection.'))
        b=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);b.accepted.connect(dlg.accept);b.rejected.connect(dlg.reject);f.addRow(b)
        return (pw.text(),remember.isChecked()) if dlg.exec() else None
    def packages(self):
        packages={t:e.text().strip() for t,e in self.fields.items() if e.text().strip()}
        for target,path in packages.items():
            actual,version=artifact_identity(path)
            if actual!=target or version!=self.version.text().strip() or not Path(path).is_file():raise ValueError('Package target/version mismatch or missing file: '+target)
        return packages
    def live(self):
        def work():
            with open_url(FEED) as r:raw=r.read(MAX_FEED+1)
            return status_text(verify_manifest(raw))
        def done(value):
            self.feed_status.setText('Live feed: '+value);self.status.setText('Live feed verified.')
        self.feed_status.setText('Live feed: checking…')
        self.run_task('Checking live feed…',work,done)
    def prepare(self,enabled):
        try:packages=self.packages() if enabled else {}
        except ValueError as e:self.error('Invalid package',e);return
        result=self.passphrase()
        if result is None:return
        pw,remember=result;path=self.key.text();version=self.version.text().strip();notes=self.notes.toPlainText()
        def work():
            raw=create_manifest(path,pw.encode(),version,packages,notes,enabled);out=ROOT/'release-output'/('enabled' if enabled else 'disabled');out.mkdir(parents=True,exist_ok=True)
            tmp=out/'manifest.tmp';tmp.write_bytes(raw);os.replace(tmp,out/'manifest.json')
            files=[f'{Path(p).name} <- {p}' for p in packages.values()] if enabled else []
            (out/'UPLOAD.txt').write_text('Upload packages first, then manifest.json to the bucket root.\n'+'\n'.join(files)+'\nFeed: '+FEED,encoding='utf-8');return str(out)
        def done(out):
            if remember:self.config.save_passphrase(pw)
            self.status.setText('Manifest prepared, not uploaded. '+out);QDesktopServices.openUrl(QUrl.fromLocalFile(out))
        self.run_task('Signing manifest…',work,done)
    def remote(self,action):
        if not self.client or self.client_account!=self.account.text().strip():self.error('Not connected','Connect to R2 first.');return
        try:packages=self.packages() if action=='publish' else {}
        except ValueError as e:self.error('Invalid package',e);return
        historical=None
        if action=='publish' and not packages:self.error('Select packages','Select at least one build artifact.');return
        if action=='restore':
            historical,_=QFileDialog.getOpenFileName(self,'Restore signed manifest',str(HISTORY),'JSON (*.json)')
            if not historical:return
        labels={'publish':'Publish '+', '.join(packages)+'? Other platforms are retained.','disable':'Stop offering updates to all platforms?','enable':'Enable retained packages and renew their signed manifest?','restore':'Restore this historical feed? This does not downgrade installed apps.'}
        if QMessageBox.question(self,'Confirm live operation',labels[action]+'\n\nThis changes the LIVE update feed.')!=QMessageBox.StandardButton.Yes:return
        result=self.passphrase()
        if result is None:return
        pw,remember=result;path=self.key.text();version=self.version.text().strip();notes=self.notes.toPlainText();client=self.client
        def work():
            pub=Publisher(client,progress=lambda m:self.events.put(('progress',m)))
            if action=='publish':p=pub.publish(path,pw.encode(),version,packages,notes)
            elif action=='restore':p=pub.restore(path,pw.encode(),historical)
            else:p=pub.toggle(path,pw.encode(),action=='enable')
            return status_text(p)
        def done(v):
            self.feed_status.setText('Live feed: '+v);self.status.setText('Published and verified.')
            if remember:self.config.save_passphrase(pw)
        self.feed_status.setText('Live feed: change in progress; verify result before retrying.')
        self.run_task('Preparing signed update…',work,done)
    def history(self):
        if HISTORY.exists():QDesktopServices.openUrl(QUrl.fromLocalFile(str(HISTORY)))
        else:self.status.setText('No local release history yet.')
    def closeEvent(self,event):
        if self.busy:event.ignore();self.status.setText('An operation is running. Finish before closing.')
        else:self.save_config();event.accept()

def main():
    app=QApplication(sys.argv);app.setStyle('Fusion');app.setStyleSheet(STYLE);app.setWindowIcon(QIcon(str(ROOT/'icon.png')))
    w=Manager();w.show();sys.exit(app.exec())
