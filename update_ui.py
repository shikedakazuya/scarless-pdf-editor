# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""One update controller per process; asynchronous network, explicit installation consent."""
import json, os, queue, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from PySide6.QtCore import QObject,QTimer,Qt,QUrl,QPointF,QRectF
from PySide6.QtGui import QDesktopServices,QIcon,QPixmap,QPainter,QPen,QColor
from PySide6.QtWidgets import QApplication,QMessageBox,QProgressDialog
from release_info import DISPLAY_NAME as APP,VERSION,DOWNLOAD_PAGE
from update_core import PUBLIC_KEY,architecture,channel,fetch,download

def notification_icon(ready=False):
    """Crisp, DPI-aware download arrow with an attention badge."""
    icon=QIcon()
    for dpr in (1,2):
        pix=QPixmap(24*dpr,24*dpr);pix.setDevicePixelRatio(dpr);pix.fill(Qt.GlobalColor.transparent)
        p=QPainter(pix);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen=QPen(QColor('#426c96'),2);pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin);p.setPen(pen)
        p.drawLine(QPointF(11,3),QPointF(11,14));p.drawLine(QPointF(6,9),QPointF(11,14));p.drawLine(QPointF(11,14),QPointF(16,9))
        p.drawLine(QPointF(3,16),QPointF(3,20));p.drawLine(QPointF(3,20),QPointF(19,20));p.drawLine(QPointF(19,20),QPointF(19,16))
        p.setPen(QPen(QColor('white'),1.2));p.setBrush(QColor('#27946b' if ready else '#e1882b'));p.drawEllipse(QRectF(15,1,8,8));p.end();icon.addPixmap(pix)
    return icon

class UpdateController(QObject):
    def __init__(self,app,settings):
        super().__init__(app);self.app=app;self.settings=settings;self.kind=channel();self.messages=queue.Queue();self.busy=False;self.pending=None;self.progress=None;self.cancel=threading.Event()
        self.available=None;self._auto_offer=None;self._polling=False;self.helper_started=False;self.helper_attempted=False
        self.timer=QTimer(self);self.timer.timeout.connect(self.poll);self.timer.start(150)
        if self.supported and self.auto_enabled():QTimer.singleShot(5000,self.auto_check)
    @property
    def supported(self):return self.kind in ('windows-portable','windows-installer','macos') and bool(PUBLIC_KEY)
    def auto_enabled(self):return self.settings.value('updates/auto_check',True,type=bool)
    def popup_enabled(self,release=None):
        return not release or self.settings.value('updates/skipped_version','',type=str)!=str(release['version'])
    def auto_check(self):
        # Once on each launch, even after a successful check in the last 24 hours.
        if self.auto_enabled():self.check(False)
    def parent_window(self):
        w=self.app.activeWindow()
        if w is not None and hasattr(w,'set_update_indicator'):return w
        return next((w for w in self.app.topLevelWidgets() if hasattr(w,'set_update_indicator') and w.isVisible()),None)
    def text(self,en,ja):return en  # Update-specific UI is intentionally English-only.
    def sync_indicator(self,window=None):
        for w in ([window] if window is not None else self.app.topLevelWidgets()):
            if hasattr(w,'set_update_indicator'):
                w.set_update_indicator(self.available if self.supported else None,bool(self.pending))
    def preferences_changed(self,was_auto):
        if not self.auto_enabled():self._auto_offer=None
        if self.supported and self.auto_enabled() and not was_auto:self.check(False)
    def check(self,manual=True):
        parent=self.parent_window()
        if self.kind=='store':
            if manual:QMessageBox.information(parent,APP,self.text('Updates are managed by Microsoft Store.','更新はMicrosoft Storeで管理されます。'));QDesktopServices.openUrl(QUrl('ms-windows-store://downloadsandupdates'))
            return
        if not self.supported:
            if manual:QMessageBox.information(parent,APP,self.text('Automatic updates are not configured in this build.','このビルドでは自動更新が設定されていません。'))
            return
        if self.pending:
            if manual:QMessageBox.information(parent,APP,self.text('An update is ready and will be installed when the editor exits.','更新は準備済みです。アプリの終了時に適用します。'))
            return
        if self.busy:return
        if manual:self._auto_offer=None
        self.busy=True
        def work():
            try:raw,release=fetch(self.kind,architecture());self.messages.put(('checked',manual,raw,release))
            except Exception as e:self.messages.put(('error',manual,str(e)))
        threading.Thread(target=work,daemon=True).start()
    def start_download(self,raw,release,restart):
        self.busy=True;self.cancel.clear();self.progress=QProgressDialog(self.text('Downloading update...','更新をダウンロード中...'),self.text('Cancel','キャンセル'),0,100,self.parent_window());self.progress.setWindowTitle(APP);self.progress.setWindowModality(Qt.WindowModality.NonModal);self.progress.setAutoClose(False);self.progress.setAutoReset(False);self.progress.canceled.connect(self.cancel.set);self.progress.show()
        def work():
            folder=Path(tempfile.mkdtemp(prefix='scarless-update-'))
            try:
                (folder/'manifest.json').write_bytes(raw)
                download(folder/'package.bin',release,lambda n,t:self.messages.put(('progress',int(100*n/t))),self.cancel.is_set)
                if self.cancel.is_set():raise InterruptedError('Cancelled')
                self.messages.put(('ready',folder,restart))
            except Exception as e:shutil.rmtree(folder,ignore_errors=True);self.messages.put(('download_error',not self.cancel.is_set(),str(e)))
        threading.Thread(target=work,daemon=True).start()
    def offer_update(self,raw,release):
        parent=self.parent_window()
        if parent is None:return
        box=QMessageBox(parent);box.setWindowTitle(APP);box.setIcon(QMessageBox.Icon.Information);box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(self.text('A new version is available','新しいバージョンがあります')+f'\n{VERSION} -> {release["version"]} ({release["size"]/1048576:.1f} MB)')
        box.setInformativeText(str(release.get('notes',''))[:4000])
        later=box.addButton(self.text('Later','後で'),QMessageBox.ButtonRole.RejectRole);quit_button=box.addButton(self.text('Update on Quit','終了時に更新'),QMessageBox.ButtonRole.AcceptRole);now=box.addButton(self.text('Update Now','今すぐ更新'),QMessageBox.ButtonRole.ActionRole)
        skip=box.addButton(self.text('Skip this version','このバージョンをスキップ'),QMessageBox.ButtonRole.ActionRole)
        box.setDefaultButton(later);box.setEscapeButton(later);box.exec()
        if box.clickedButton()==skip:
            self.settings.setValue('updates/skipped_version',str(release['version']));self.settings.sync()
        if box.clickedButton() in (quit_button,now):self.start_download(raw,release,box.clickedButton()==now)
    def poll(self):
        # QMessageBox.exec runs a nested event loop; avoid a second dialog
        # while the first one (or a PDF editing dialog) is open.
        if self._polling or self.app.activeModalWidget() is not None:return
        self._polling=True
        try:self._poll_messages()
        finally:self._polling=False
    def _poll_messages(self):
        while True:
            try:event=self.messages.get_nowait()
            except queue.Empty:break
            kind,*args=event
            if kind=='progress':
                if self.progress:self.progress.setValue(args[0])
                continue
            self.busy=False
            if self.progress:self.progress.hide();self.progress.deleteLater();self.progress=None
            parent=self.parent_window()
            if kind in ('error','download_error'):
                if kind=='error':self._auto_offer=None
                if args[0] and parent:QMessageBox.warning(parent,APP,self.text('Update unavailable: ','更新できません：')+args[1])
            elif kind=='checked':
                manual,raw,release=args;self.settings.setValue('updates/last_check',time.time());self.available=release;self._auto_offer=None;self.sync_indicator()
                if not release:
                    if manual and parent:QMessageBox.information(parent,APP,self.text('No update is currently offered.','現在、配信中の更新はありません。'))
                    continue
                if manual:self.offer_update(raw,release)
                elif self.auto_enabled() and self.popup_enabled(release):self._auto_offer=(raw,release)
            elif kind=='ready':
                folder,restart=args;self.pending=(folder,restart);self._auto_offer=None;self.sync_indicator()
                if restart:
                    # Preflight every document before closing any window.
                    if not self.app.close_for_update():
                        self.cancel_pending();self.sync_indicator()
                        if parent and hasattr(parent,'statusBar'):parent.statusBar().showMessage(self.text('Update cancelled. Your documents remain open.','更新を中止しました。PDFは開いたままです。'),8000)
                elif parent and hasattr(parent,'statusBar'):parent.statusBar().showMessage(self.text('Update ready: will install on quit.','更新準備完了：終了時に適用します。'),8000)
        if self._auto_offer and not self.busy and not self.pending:
            if not self.auto_enabled() or not self.popup_enabled(self._auto_offer[1]):self._auto_offer=None;return
            parent=self.parent_window()
            # Do not interrupt inline editing or an open menu.
            if parent is None or getattr(parent,'inline',None) is not None or self.app.activeModalWidget() is not None or self.app.activePopupWidget() is not None:return
            raw,release=self._auto_offer;self._auto_offer=None;self.offer_update(raw,release)
    def cancel_pending(self):
        if self.pending:
            folder,_=self.pending
            if self.helper_attempted:(folder/'cancel').touch()
            else:shutil.rmtree(folder,ignore_errors=True)
        self.pending=None;self.helper_started=False;self.helper_attempted=False
    def launch_pending(self,preclose=False):
        if not self.pending or self.helper_started:return
        # Preclose is only called after every open document has approved closure.
        # The helper still waits for the original process to exit before replacing files.
        if not preclose and any(getattr(w,'documents',None) for w in self.app.topLevelWidgets()):return
        folder,restart=self.pending
        source=Path(__file__).resolve().parent/('ScarlessUpdater.exe' if sys.platform=='win32' else 'ScarlessUpdater')
        if not source.is_file():raise FileNotFoundError('Update helper is missing')
        helper=folder/source.name;shutil.copy2(source,helper)
        if sys.platform=='darwin':
            root=next(p for p in Path(sys.executable).resolve().parents if p.suffix=='.app')
            if not os.access(root.parent,os.W_OK) or not os.access(root,os.W_OK):
                raise RuntimeError('Move Scarless PDF Editor to a writable Applications folder before updating.')
        else:root=Path(sys.executable).resolve().parent
        router=getattr(self.app,'instance_router',None)
        paths=router.queued_paths() if router else []
        job=folder/'job.json';job.write_text(json.dumps({'kind':self.kind,'root':str(root),'pid':os.getpid(),'restart':restart,'open_paths':paths}),encoding='utf-8')
        # Do not inherit the frozen application's dynamic library environment.
        from startup_health import clean_child_environment
        original_dll=None
        if sys.platform=='win32':
            import ctypes
            k=ctypes.windll.kernel32;buf=ctypes.create_unicode_buffer(32768)
            if k.GetDllDirectoryW(len(buf),buf):original_dll=buf.value
        try:
            env=clean_child_environment();self.helper_attempted=True
            child=subprocess.Popen([str(helper),'--job',str(job)],cwd=str(folder),env=env,**({'creationflags':0x08000000} if sys.platform=='win32' else {'start_new_session':True}))
        finally:
            if sys.platform=='win32' and preclose:k.SetDllDirectoryW(original_dll)
        if preclose and sys.platform in ('win32','darwin'):
            # Do not close the editor until its independent progress window is present.
            deadline=time.monotonic()+90
            while not (folder/'ui-ready').exists():
                if child.poll() is not None or time.monotonic()>=deadline:
                    (folder/'cancel').touch();raise RuntimeError('The update window could not start. The editor was not replaced.')
                time.sleep(.05)
        self.helper_started=True
