# SPDX-License-Identifier: AGPL-3.0-only
from PySide6.QtCore import Qt, QTimer, QByteArray, QRect, QPoint, Signal, QBuffer, QIODevice, QRectF, QPointF, QSettings
from PySide6.QtGui import QPixmap, QImage, QColor, QPainter, QPainterPath, QPen, QBrush, QCursor
from button_style import action_button, decorate_button
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFileDialog,QFormLayout,QSpinBox,QDoubleSpinBox,QColorDialog,QDialogButtonBox,QMessageBox,QInputDialog,QRubberBand,QSizePolicy,QApplication,QCheckBox,QGraphicsView,QGraphicsScene,QGraphicsPathItem,QGraphicsItem,QWidget)
from signature_vector import load_photo, trace_elements, elements_svg, orient_photo, SignaturePhoto
from PIL import Image
import io

import mouse_controls as mc
def mouse_gesture(e):
    button={Qt.MouseButton.LeftButton:'left',Qt.MouseButton.MiddleButton:'middle'}.get(e.button())
    if not button:return ''
    mods=e.modifiers();names=[]
    if mods & Qt.KeyboardModifier.ControlModifier:names.append('ctrl')
    if mods & Qt.KeyboardModifier.ShiftModifier:names.append('shift')
    if mods & Qt.KeyboardModifier.AltModifier:names.append('alt')
    if mods & Qt.KeyboardModifier.MetaModifier:return ''  # physical Control on Mac / Windows key
    return button+':'+('+'.join(names) or 'none')


class PhotoLabel(QWidget):
    cropped=Signal(tuple)
    rotated=Signal(float)
    rotation_finished=Signal()
    def __init__(self,settings):
        super().__init__();self.settings=settings;self.full_pixmap=None;self.start=None;self.drag_mode=None;self.drag_button=None;self.pan=QPoint();self.zoom=1.;self.rubber=QRubberBand(QRubberBand.Shape.Rectangle,self);self.rubber.hide();self.setMouseTracking(True)
    def set_photo(self,pm,reset_view=False):
        self.full_pixmap=pm
        if reset_view:self.reset_view()
        self.update()
    def reset_view(self):
        self.pan=QPoint();self.zoom=1.;self.rubber.hide();self.update()
    def image_rect(self):
        pm=self.full_pixmap;r=self.contentsRect().adjusted(3,3,-3,-3)
        if pm is None or pm.isNull() or r.isEmpty():return QRect()
        scale=min(r.width()/pm.width(),r.height()/pm.height())*self.zoom
        w=max(1,round(pm.width()*scale));h=max(1,round(pm.height()*scale))
        return QRect(r.x()+(r.width()-w)//2+self.pan.x(),r.y()+(r.height()-h)//2+self.pan.y(),w,h)
    def paintEvent(self,e):
        p=QPainter(self);p.fillRect(self.rect(),QColor('white'));p.setPen(QColor('#bfcbd9'));p.drawRect(self.rect().adjusted(0,0,-1,-1));p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.full_pixmap is not None:p.drawPixmap(self.image_rect(),self.full_pixmap)
        else:p.setPen(QColor('#64748b'));p.drawText(self.rect(),Qt.AlignmentFlag.AlignCenter,'Open or take a photo')
        p.end()
    def mousePressEvent(self,e):
        if self.full_pixmap is None:super().mousePressEvent(e);return
        p=e.position().toPoint();binding=mouse_gesture(e)
        if binding==mc.binding(self.settings,'signature_pan'):self.drag_mode='pan';self.setCursor(Qt.CursorShape.ClosedHandCursor)
        elif binding==mc.binding(self.settings,'signature_rotate'):self.drag_mode='rotate';self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif binding=='left:none' and self.image_rect().contains(p):self.drag_mode='crop';self.rubber.setGeometry(QRect(p,p));self.rubber.show();self.setCursor(Qt.CursorShape.CrossCursor)
        else:super().mousePressEvent(e);return
        self.start=p;self.drag_button=e.button();e.accept()
    def mouseMoveEvent(self,e):
        if self.start is None:super().mouseMoveEvent(e);return
        p=e.position().toPoint()
        if self.drag_mode=='pan':self.pan+=p-self.start;self.start=p;self.update()
        elif self.drag_mode=='rotate':
            delta=(p.x()-self.start.x())*.35;self.start=p
            if delta:self.rotated.emit(delta)
        elif self.drag_mode=='crop':self.rubber.setGeometry(QRect(self.start,p).normalized().intersected(self.image_rect()).intersected(self.contentsRect()))
        e.accept()
    def mouseReleaseEvent(self,e):
        if self.start is None or e.button()!=self.drag_button:super().mouseReleaseEvent(e);return
        mode=self.drag_mode;start=self.start;self.start=None;self.drag_mode=None;self.drag_button=None;self.unsetCursor()
        if mode=='crop':
            box=QRect(start,e.position().toPoint()).normalized().intersected(self.image_rect()).intersected(self.contentsRect());r=self.image_rect();self.rubber.hide()
            if box.width()>5 and box.height()>5:self.cropped.emit(((box.x()-r.x())/r.width(),(box.y()-r.y())/r.height(),(box.x()+box.width()-r.x())/r.width(),(box.y()+box.height()-r.y())/r.height()))
        elif mode=='rotate':self.rotation_finished.emit()
        e.accept()
    def wheelEvent(self,e):
        if self.full_pixmap is None:super().wheelEvent(e);return
        p=e.position().toPoint();old=self.image_rect();z=max(1.,min(6.,self.zoom*(1.15**(e.angleDelta().y()/120))))
        if z!=self.zoom and not old.isEmpty():
            self.zoom=z;new=self.image_rect();self.pan+=QPoint(round(p.x()-new.x()-(p.x()-old.x())*new.width()/old.width()),round(p.y()-new.y()-(p.y()-old.y())*new.height()/old.height()));self.update()
        e.accept()


class VectorPreview(QGraphicsView):
    delete_requested=Signal()
    undo_requested=Signal()
    def __init__(self):
        super().__init__();self.setScene(QGraphicsScene(self));self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor('white')));self.items_by_id={};self.ink='#161616'
        self.scene().selectionChanged.connect(self.paint_selection);self.setToolTip('Click ink to select, Ctrl/Cmd-click or drag to select multiple. Delete removes selected components.')
    def refit(self):
        if not self.sceneRect().isEmpty():self.fitInView(self.sceneRect(),Qt.AspectRatioMode.KeepAspectRatio)
    def resizeEvent(self,event):
        super().resizeEvent(event);self.refit()
    def clear(self):
        self.items_by_id={};self.scene().clear();self.setSceneRect(QRectF())
    def load(self,elements,ink):
        self.clear();self.ink=ink
        for index,element in enumerate(elements):
            path=QPainterPath();path.setFillRule(Qt.FillRule.OddEvenFill)
            def point(p):return QPointF(*p)
            def midpoint(a,b):return QPointF((a[0]+b[0])/2,(a[1]+b[1])/2)
            for pts,rounded in element.contours:
                if rounded:
                    path.moveTo(midpoint(pts[-1],pts[0]))
                    for i,p in enumerate(pts):path.quadTo(point(p),midpoint(p,pts[(i+1)%len(pts)]))
                else:
                    path.moveTo(point(pts[0]))
                    for p in pts[1:]:path.lineTo(point(p))
                path.closeSubpath()
            item=QGraphicsPathItem(path);item.setPen(QPen(Qt.PenStyle.NoPen));item.setBrush(QBrush(QColor(ink)))
            item.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable);item.setData(0,index);item.setAcceptHoverEvents(True);item.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            self.scene().addItem(item);self.items_by_id[index]=item
        self.setSceneRect(self.scene().itemsBoundingRect().adjusted(-3,-3,3,3));self.refit()
    def paint_selection(self):
        for item in self.items_by_id.values():item.setBrush(QBrush(QColor('#416fc1' if item.isSelected() else self.ink)))
    def update_visibility(self,removed,ink):
        self.ink=ink
        for i,item in self.items_by_id.items():
            if i in removed:item.setSelected(False)
            item.setVisible(i not in removed)
        self.paint_selection()
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):self.delete_requested.emit();e.accept();return
        if e.key()==Qt.Key.Key_Z and e.modifiers() & (Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.MetaModifier):self.undo_requested.emit();e.accept();return
        super().keyPressEvent(e)

class SignatureDialog(QDialog):
    def __init__(self,parent,one_time=False,registered_picker=None):
        super().__init__(parent);self.setWindowTitle('Photo to vector signature');self.resize(970,650)
        self.one_time=one_time;self.registered_picker=registered_picker;self.registered_path=None;self.register_on_insert=False;self.elements=[];self.removed=set();self.undo_stack=[]
        self.photo=None;self.full_photo=None;self.source_photo=None;self.result=None;self.ink='#161616';self.photo_path=None
        layout=QVBoxLayout(self); row=QHBoxLayout(); layout.addLayout(row)
        if registered_picker is not None:self.setWindowTitle('Handwriting / Sign')
        for text in ('Original photo','Vector preview (transparent background)'):
            col=QVBoxLayout();row.addLayout(col,1);col.addWidget(QLabel(text));label=PhotoLabel(parent.settings if parent is not None and hasattr(parent,"settings") else QSettings("Bayspair","PDFEditor")) if not hasattr(self,'original') else VectorPreview();label.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored);label.setMinimumSize(340,240);label.setStyleSheet('background:white;border:1px solid #bfcbd9');col.addWidget(label,1)
            if not hasattr(self,'original'):self.original=label
            else:self.preview=label
        controls=QHBoxLayout()
        if registered_picker is not None:
            registered=action_button('Registered','signature');registered.clicked.connect(self.choose_registered);controls.addWidget(registered)
        choose=action_button('Open photo','open');choose.clicked.connect(self.open_photo);controls.addWidget(choose);camera=action_button('Take photo','camera');camera.clicked.connect(self.open_camera);controls.addWidget(camera);paste=action_button('Paste photo','clipboard');paste.clicked.connect(self.paste_photo);controls.addWidget(paste);reset=action_button('Reset crop','reset');reset.clicked.connect(self.reset_crop);controls.addWidget(reset);self.flip=QCheckBox('Flip horizontally');self.flip.toggled.connect(self.apply_orientation);controls.addWidget(self.flip);controls.addStretch();layout.addLayout(controls);self.original.cropped.connect(self.crop_photo);self.original.rotated.connect(self.rotate)
        tools=QHBoxLayout();layout.addLayout(tools)
        left=action_button('90° left','left');right=action_button('90° right','right');tools.addWidget(left);tools.addWidget(right)
        tools.addWidget(QLabel('Angle'));self.angle=QDoubleSpinBox();self.angle.setToolTip('Rotate the current crop; rotation resets vector edits.');self.angle.setRange(-180,180);self.angle.setDecimals(1);self.angle.setSingleStep(.5);self.angle.setSuffix('°');self.angle.setKeyboardTracking(False);tools.addWidget(self.angle)
        left.clicked.connect(lambda:self.rotate(-90));right.clicked.connect(lambda:self.rotate(90));self.angle.valueChanged.connect(self.apply_orientation)
        reset_angle=action_button('Reset angle','reset');reset_angle.clicked.connect(lambda:self.angle.setValue(0));tools.addWidget(reset_angle);tools.addStretch()
        self.delete_button=action_button('Delete selected','delete');self.undo_button=action_button('Undo','undo');self.restore_button=action_button('Restore all','reset')
        for button in (self.delete_button,self.undo_button,self.restore_button):tools.addWidget(button);button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected);self.undo_button.clicked.connect(self.undo_delete);self.restore_button.clicked.connect(self.restore_all)
        self.preview.delete_requested.connect(self.delete_selected);self.preview.undo_requested.connect(self.undo_delete);self.preview.scene().selectionChanged.connect(self.update_buttons)
        form=QFormLayout();layout.addLayout(form)
        self.threshold=QSpinBox();self.threshold.setRange(5,200);self.threshold.setValue(38);form.addRow('Ink threshold (higher removes faint marks)',self.threshold)
        self.smooth=QDoubleSpinBox();self.smooth.setRange(0,3);self.smooth.setSingleStep(.2);self.smooth.setValue(.8);form.addRow('Contour smoothing',self.smooth)
        self.noise=QSpinBox();self.noise.setRange(0,100);self.noise.setValue(5);form.addRow('Ignore tiny specks (pixel area)',self.noise)
        color=action_button('Ink color','palette');color.clicked.connect(self.pick_color);form.addRow(color)
        self.status=QLabel('Choose a photo of dark ink on white paper. Drag on the photo to crop.');layout.addWidget(self.status)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel);self.export=buttons.addButton('Export SVG...',QDialogButtonBox.ButtonRole.ActionRole);self.save=buttons.addButton('Insert only' if registered_picker is not None else 'Insert signature' if one_time else 'Register signature',QDialogButtonBox.ButtonRole.AcceptRole);decorate_button(self.save,'signature',True);decorate_button(self.export,'saveas');self.save.setEnabled(False);self.export.setEnabled(False);buttons.rejected.connect(self.reject);self.save.clicked.connect(self.accept);self.export.clicked.connect(self.export_svg);layout.addWidget(buttons)
        self.insert_register=None
        if registered_picker is not None:
            self.insert_register=buttons.addButton('Insert & register',QDialogButtonBox.ButtonRole.ActionRole);decorate_button(self.insert_register,'plus');self.insert_register.setEnabled(False);self.insert_register.clicked.connect(self.accept_and_register)
        self.timer=QTimer(self);self.timer.setSingleShot(True);self.timer.timeout.connect(self.refresh)
        for x in (self.threshold,self.smooth,self.noise):x.valueChanged.connect(self.schedule)
    def choose_registered(self):
        path=self.registered_picker()
        if path:self.registered_path=path;self.accept()
    def accept_and_register(self):
        if self.result:self.register_on_insert=True;self.accept()
    def set_result_enabled(self,enabled):
        self.save.setEnabled(enabled);self.export.setEnabled(enabled)
        if self.insert_register is not None:self.insert_register.setEnabled(enabled)
    def schedule(self,*_):
        self.result=None;self.elements=[];self.removed.clear();self.undo_stack.clear();self.preview.clear();self.set_result_enabled(False);self.update_buttons();self.timer.start(170)
    def open_photo(self):
        path,_=QFileDialog.getOpenFileName(self,'Open signature photo','','Photos (*.png *.jpg *.jpeg *.tif *.tiff *.bmp *.webp)')
        if not path:return
        try:
            self.set_photo(load_photo(path),path)
        except Exception as e:QMessageBox.warning(self,'Signature photo',str(e))
    def set_photo(self,image,path=None):
        from signature_vector import MAX_SIDE
        self.source_photo=image.convert('RGB');self.source_photo.thumbnail((MAX_SIDE,MAX_SIDE),Image.Resampling.LANCZOS)
        self.photo_state=SignaturePhoto(self.source_photo);self.original.reset_view();self.photo_path=path;self.flip.blockSignals(True);self.flip.setChecked(False);self.flip.blockSignals(False);self.angle.blockSignals(True);self.angle.setValue(0);self.angle.blockSignals(False);self.apply_orientation()
    def apply_orientation(self,*_):
        if self.source_photo is None:return
        self.photo_state.angle=self.angle.value();self.photo_state.flipped=self.flip.isChecked();self.full_photo=self.photo_state.render()
        self.photo=self.full_photo;buf=io.BytesIO();self.photo.save(buf,format='PNG');pm=QPixmap();pm.loadFromData(buf.getvalue());self.original.set_photo(pm);self.schedule();self.status.setText('Photo oriented. Drag to crop, then select unwanted vector elements.')
    def rotate(self,delta):
        self.angle.setValue((self.angle.value()+delta+180)%360-180)
    def import_qimage(self,image):
        if image.isNull():raise ValueError('No photo is available.')
        data=QByteArray();buf=QBuffer(data);buf.open(QIODevice.OpenModeFlag.WriteOnly)
        if not image.save(buf,'PNG'):raise ValueError('Could not read photo.')
        buf.close()
        with Image.open(io.BytesIO(bytes(data))) as im:self.set_photo(im)
    def open_camera(self):
        try:
            from signature_camera import CameraDialog
            dlg=CameraDialog(self)
            if dlg.exec()==QDialog.DialogCode.Accepted:self.import_qimage(dlg.image)
        except Exception as e:QMessageBox.warning(self,'Camera',str(e))
    def paste_photo(self):
        try:self.import_qimage(QApplication.clipboard().image())
        except Exception as e:QMessageBox.warning(self,'Paste photo',str(e))
    def crop_photo(self,box):
        if self.full_photo is None:return
        if not hasattr(self,'photo_state'):self.photo_state=SignaturePhoto(self.full_photo);self.source_photo=self.full_photo
        if self.photo_state.crop(box):
            self.angle.blockSignals(True);self.angle.setValue(0);self.angle.blockSignals(False);self.flip.blockSignals(True);self.flip.setChecked(False);self.flip.blockSignals(False);self.original.reset_view();self.apply_orientation()
    def reset_crop(self):
        if hasattr(self,'photo_state'):
            self.photo_state.reset();self.angle.blockSignals(True);self.angle.setValue(0);self.angle.blockSignals(False);self.flip.blockSignals(True);self.flip.setChecked(False);self.flip.blockSignals(False);self.original.reset_view();self.apply_orientation()
    def pick_color(self):
        c=QColorDialog.getColor(QColor(self.ink),self)
        if c.isValid():self.ink=c.name();self.update_result() if self.elements else self.schedule()
    def update_buttons(self):
        self.delete_button.setEnabled(bool(self.elements and self.preview.scene().selectedItems()))
        self.undo_button.setEnabled(bool(self.undo_stack));self.restore_button.setEnabled(bool(self.removed))
    def delete_selected(self):
        chosen={int(item.data(0)) for item in self.preview.scene().selectedItems()}-self.removed
        if chosen:
            self.undo_stack.append(set(self.removed));self.removed.update(chosen);self.update_result()
    def undo_delete(self):
        if self.undo_stack:self.removed=self.undo_stack.pop();self.update_result()
    def restore_all(self):
        if self.removed:self.undo_stack.append(set(self.removed));self.removed.clear();self.update_result()
    def update_result(self):
        self.result=None;self.set_result_enabled(False)
        self.preview.update_visibility(self.removed,self.ink);self.update_buttons()
        if not self.elements:return
        try:
            self.result=elements_svg([e for i,e in enumerate(self.elements) if i not in self.removed],self.ink)
            self.set_result_enabled(True)
            self.status.setText(f'{len(self.elements)-len(self.removed)} vector elements. Select unwanted ink, then Delete. Retracing resets deletions.')
        except ValueError as e:self.status.setText(str(e))
    def refresh(self):
        if self.photo is None:return
        self.result=None;self.set_result_enabled(False);self.preview.clear()
        try:
            self.elements=trace_elements(self.photo,self.threshold.value(),self.smooth.value(),self.noise.value())
            self.removed.clear();self.undo_stack.clear();self.preview.load(self.elements,self.ink);self.update_result()
        except Exception as e:self.result=None;self.elements=[];self.update_buttons();self.status.setText(str(e))
    def export_svg(self):
        if not self.result:return
        from pathlib import Path
        path,_=QFileDialog.getSaveFileName(self,'Export signature','signature.svg','SVG (*.svg)')
        if path:
            try:Path(path).write_bytes(self.result)
            except OSError as e:QMessageBox.warning(self,'Export signature',str(e))
