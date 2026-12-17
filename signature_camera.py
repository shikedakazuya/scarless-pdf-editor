# SPDX-License-Identifier: AGPL-3.0-only
"""Local, on-demand camera still capture; no audio or recording."""
from PySide6.QtCore import Qt, QTimer, QCameraPermission
from PySide6.QtGui import QImage, QPixmap, QTransform
from button_style import action_button, decorate_button
from PySide6.QtWidgets import (QApplication,QDialog,QVBoxLayout,QHBoxLayout,QLabel,
    QComboBox,QCheckBox,QPushButton,QDialogButtonBox,QSizePolicy)
from PySide6.QtMultimedia import QCamera,QMediaDevices,QMediaCaptureSession,QVideoSink

class CameraDialog(QDialog):
    def __init__(self,parent=None):
        super().__init__(parent);self.setWindowTitle('Take a photo');self.resize(700,520)
        self.angle=0;self.image=QImage();self.frame=QImage();self.camera=None;self.closing=False
        self.devices=QMediaDevices(self);self.session=QMediaCaptureSession(self);self.sink=QVideoSink(self)
        self.session.setVideoSink(self.sink);self.sink.videoFrameChanged.connect(self.on_frame)
        layout=QVBoxLayout(self); row=QHBoxLayout();layout.addLayout(row)
        row.addWidget(QLabel('Camera'));self.combo=QComboBox();row.addWidget(self.combo,1)
        self.reload=action_button('Refresh','reset');row.addWidget(self.reload);self.reload.clicked.connect(self.list_devices)
        self.preview=QLabel();self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter);self.preview.setMinimumSize(320,240);self.preview.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Expanding);self.preview.setStyleSheet('background:#eef1f4;border:1px solid #ccd4dc');layout.addWidget(self.preview,1)
        orientation=QHBoxLayout();layout.addLayout(orientation);left=action_button('90° left','left');right=action_button('90° right','right');orientation.addWidget(left);orientation.addWidget(right);left.clicked.connect(lambda:self.rotate(-90));right.clicked.connect(lambda:self.rotate(90));self.flip=QCheckBox('Flip horizontally (preview and photo)');orientation.addWidget(self.flip);orientation.addStretch();self.flip.toggled.connect(self.redraw)
        self.status=QLabel('Waiting for camera permission…');self.status.setWordWrap(True);layout.addWidget(self.status)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel);self.take=buttons.addButton('Take photo',QDialogButtonBox.ButtonRole.ActionRole);decorate_button(self.take,'camera',True);self.take.setEnabled(False);self.take.clicked.connect(self.capture);buttons.rejected.connect(self.reject);layout.addWidget(buttons)
        self.combo.currentIndexChanged.connect(self.switch);self.devices.videoInputsChanged.connect(self.list_devices)
        self.allowed=False;QTimer.singleShot(0,self.permission)
    def permission(self):
        app=QApplication.instance();p=QCameraPermission();s=app.checkPermission(p)
        if s==Qt.PermissionStatus.Undetermined:app.requestPermission(p,self,self.permission_result)
        else:self.apply_permission(s)
    def permission_result(self,p):self.apply_permission(p.status())
    def apply_permission(self,s):
        if self.closing:return
        self.allowed=s==Qt.PermissionStatus.Granted
        if self.allowed:self.list_devices()
        else:self.status.setText('Camera access is not allowed. Enable it in system privacy settings or open a photo instead.')
    def list_devices(self):
        if not self.allowed or self.closing:return
        old=self.combo.currentData();old_id=old.id() if old is not None else None
        self.combo.blockSignals(True);self.combo.clear();items=QMediaDevices.videoInputs()
        for d in items:self.combo.addItem(d.description(),d)
        index=next((i for i,d in enumerate(items) if d.id()==old_id),0)
        self.combo.setCurrentIndex(index if items else -1);self.combo.blockSignals(False);self.switch()
    def stop_camera(self):
        if self.camera is not None:
            self.camera.stop();self.session.setCamera(None);self.camera.deleteLater();self.camera=None
        self.frame=QImage();self.preview.clear();self.take.setEnabled(False)
    def switch(self,*_):
        self.stop_camera();d=self.combo.currentData()
        if not self.allowed or self.closing:return
        if d is None:self.status.setText('No camera detected. Connect a webcam or enable iPhone Continuity Camera, then Refresh.');return
        self.camera=QCamera(d,self);self.session.setCamera(self.camera)
        # Prefer a usable high-resolution live frame without demanding 4K.
        formats=[f for f in d.videoFormats() if f.maxFrameRate()>=15 and f.resolution().width()<=1920 and f.resolution().height()<=1920]
        if formats:self.camera.setCameraFormat(max(formats,key=lambda f:f.resolution().width()*f.resolution().height()))
        self.camera.errorOccurred.connect(self.camera_error);self.status.setText('Starting camera…');self.camera.start()
    def camera_error(self,error,message):
        self.take.setEnabled(False);self.frame=QImage();self.status.setText('Camera error: '+str(message))
    def on_frame(self,frame):
        if self.closing or self.camera is None:return
        im=frame.toImage()
        if im.isNull():return
        self.frame=im.copy();self.redraw();self.take.setEnabled(True);self.status.setText('Position the signature on white paper, then Take photo.')
    def rotate(self,delta):
        self.angle=(self.angle+delta)%360;self.redraw()
    def oriented(self):
        im=self.frame.copy()
        if self.angle:im=im.transformed(QTransform().rotate(self.angle),Qt.TransformationMode.FastTransformation)
        return im.mirrored(True,False) if self.flip.isChecked() else im
    def redraw(self,*_):
        if not self.frame.isNull():self.preview.setPixmap(QPixmap.fromImage(self.oriented()).scaled(self.preview.size(),Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
    def resizeEvent(self,e):
        super().resizeEvent(e)
        if hasattr(self,'preview'):self.redraw()
    def capture(self):
        if self.frame.isNull():return
        self.image=self.oriented();self.accept()
    def done(self,result):
        self.closing=True;self.stop_camera();super().done(result)
