# SPDX-License-Identifier: AGPL-3.0-only
"""Route Windows shell opens to the same installed/portable editor process."""
import hashlib,json,os,sys
from pathlib import Path
from PySide6.QtCore import QObject,QLockFile,QStandardPaths,QTimer
from PySide6.QtNetwork import QLocalServer,QLocalSocket

class InstanceRouter(QObject):
    def __init__(self,app):
        super().__init__(app);self.app=app;self.buffers={};self.pending=[]
        ident=hashlib.sha256(os.path.normcase(str(Path(sys.executable).resolve())).encode('utf-8')).hexdigest()[:32]
        self.name='scarless-editor-'+ident
        directory=Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation))
        self.lock=QLockFile(str(directory/(self.name+'.lock')));self.lock.setStaleLockTime(0)
        self.server=None;self.timer=QTimer(self);self.timer.timeout.connect(self.deliver)
    def start(self,paths):
        if self.lock.tryLock(0):
            self.server=QLocalServer(self);self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
            if not self.server.listen(self.name):
                self.lock.unlock();raise RuntimeError('Unable to open the editor instance channel.')
            self.server.newConnection.connect(self.accept);self.timer.start(150);return 'primary'
        # A second process forwards only document paths; it never edits the install.
        import time
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            sock=QLocalSocket();sock.connectToServer(self.name)
            if not sock.waitForConnected(300):continue
            sock.write(json.dumps([str(Path(p).resolve()) for p in paths],ensure_ascii=True).encode('ascii')+b'\n')
            if sock.bytesToWrite():sock.waitForBytesWritten(1000)
            if not sock.bytesAvailable():sock.waitForReadyRead(7000)
            reply=bytes(sock.readAll());sock.abort()
            return 'forwarded' if reply.startswith(b'OK') else 'busy'
        return 'busy'
    def accept(self):
        while self.server.hasPendingConnections():
            s=self.server.nextPendingConnection();self.buffers[s]=bytearray();s.readyRead.connect(lambda s=s:self.read(s));s.disconnected.connect(lambda s=s:self.drop(s));self.read(s)
    def drop(self,s):self.buffers.pop(s,None);s.deleteLater()
    def read(self,s):
        if s not in self.buffers:return
        b=self.buffers[s];b.extend(bytes(s.readAll()))
        if len(b)>1024*1024:s.abort();return
        if b'\n' not in b:return
        try:
            paths=json.loads(bytes(b).split(b'\n',1)[0]);assert isinstance(paths,list) and all(isinstance(p,str) and p.lower().endswith('.pdf') for p in paths)
            self.pending.append(paths);reply=b'OK'
        except Exception:reply=b'ERROR'
        s.write(reply);s.flush();s.disconnectFromServer()
    def deliver(self):
        if not self.pending or getattr(self.app,'update_closing',False) or self.app.activeModalWidget() is not None:return
        w=getattr(self.app,'window',None)
        if w is None:return
        for paths in self.pending[:]:
            self.pending.pop(0);w.showNormal();w.raise_();w.activateWindow()
            for path in paths:w.safe(lambda path=path:w.open(path))
    def queued_paths(self):
        return [path for paths in self.pending for path in paths]
    def close(self):
        self.timer.stop()
        if self.server:self.server.close();self.lock.unlock()
