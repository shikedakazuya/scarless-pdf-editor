# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
import sys, traceback, shutil, json, os, tempfile
from contextlib import contextmanager
from preferences import setting, initial_tool, DIRECT_TOOLS, DIRECT_ACTIONS, translate
from display_quality import raster_plan
import mouse_controls as mc
from pathlib import Path
import pymupdf as fitz
from PySide6.QtCore import Qt, QSize, QRect, Signal, QTimer, QSettings, QStandardPaths, QPointF, QRectF, QEvent, QUrl
from PySide6.QtGui import QAction, QImage, QPixmap, QIcon, QKeySequence, QColor, QPainter, QPolygonF, QPen, QCursor, QDesktopServices, QFont, QFontMetrics, QFontMetricsF, QFontDatabase, QTextCursor, QPalette
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QLabel,QPushButton,QToolBar,QFileDialog,QMessageBox,QListWidget,QListWidgetItem,QAbstractItemView,QScrollArea,QSplitter,QComboBox,QSpinBox,QDoubleSpinBox,QPlainTextEdit,QLineEdit,QInputDialog,QDialog,QDialogButtonBox,QRubberBand,QFrame,QCheckBox,QColorDialog,QMenu,QFormLayout,QTabBar,QBoxLayout,QSizePolicy,QTextEdit,QProgressDialog,QToolButton,QButtonGroup,QKeySequenceEdit,QTableWidget,QTableWidgetItem,QSlider)
from engine import PDF, compare_text
from secure_export import add_mask, mask_count, export_secure, MASK_SUBJECT
from document_tabs import DocumentTab, same_path, smart_target, web_url, page_web_links, web_link_at
from image_objects import (add_object, move_object, delete_object, list_objects, get_object, is_object, image_data, template_png, template_vector, nudge_rect, SUFFIXES, add_shape, is_shape, object_opacity, set_object_opacity)
IMAGE_FILTER="Images (*.png *.jpg *.jpeg *.svg)"
from font_resolver import faces, face_bytes, serif, local_faces, editable_embedding, embedding_label, preview_print_fonts
from smart_copy import MODES as COPY_MODES, LABELS as COPY_LABELS, clean_copy, review_copy, break_choices, apply_break_choices, LINE_BREAKS, SMART_MODES, mode_boundaries
from inline_text import add_inline_text
from added_text import groups as added_groups, move as move_added_text, delete as delete_added_text
from comments import add_comment, edit_comment as update_comment
from citation_copy import candidates as citation_candidates, raised_ranges, remove_selected as remove_citations
from layout_tools import move_text, aligned_rect
from reading_layout import page_rows, fit_scale
from ocr_tools import find_data, missing_models, install_model, has_text, is_ocr_layer, batch_searchable, Cancelled, languages, MODELS
from text_layer import MARKUPS, runs, flatten, hit, selection_text, selection_paragraph_text, copy_geometry, selection_quads, markup, direct_edit, update_annotation, ocr_runs, tessdata_path, annotation_at, erase_annotation, checkmark

ROOT=Path(__file__).resolve().parent
from release_info import APP, VERSION, WEBSITE, DOWNLOAD_PAGE, portable_dir, DISPLAY_NAME, COPYRIGHT, PROJECT_SITE, SOURCE_URL
from update_ui import UpdateController, notification_icon
from dev_mode import is_dev, DEV_NAME, DEV_SETTINGS
from button_style import action_button, decorate_button, icon_key, ButtonPolish, action_icon
if is_dev(): DISPLAY_NAME=DEV_NAME+" "+VERSION
from startup_health import MARKER, PROBE, mark_started
from toolbar_layout import TOOLBAR_ITEMS, PAGE_TOOLBAR_ITEMS, TOOLBAR_ASSETS, READING_LAYOUT_ITEMS
from selection_tools import movable_run, short_tab, unit_selection
from native_move import NativeMoveUnavailable
from text_layer import form_mark_at, add_form_mark, move_form_mark, selected_markups
STYLE='''
QWidget {font-size: 13px; color:#24344f; background:#f2f5fa;}
QMainWindow::separator {background:#d5deed; width:1px; height:1px;}
QMenuBar,QMenu,QToolBar,QStatusBar {background:white;}
QToolBar {border:0; border-bottom:1px solid #d7e0ef; spacing:2px; padding:5px 7px;}
QToolBar::separator {background:#d7e0ef; width:1px; margin:8px 5px;}
QToolBar QToolButton {padding:5px; min-width:24px; min-height:24px;}
QToolBar QLabel {background:white;}
QToolButton {background:white; border:1px solid transparent; border-radius:5px; padding:8px 10px;}
QToolButton:hover,QPushButton:hover {background:#e3edfc;}
QToolButton:checked {background:#d6e5fc; border:1px solid #4472c4;}
QPushButton {background:#ffffff; color:#354359; border:1px solid #d0d9e8; border-radius:7px; padding:7px 12px; font-weight:700; min-height:18px;}
QPushButton:hover {background:#edf3fc; border-color:#a6bbdf;}
QPushButton:pressed {background:#dce7f7; border-color:#7e9dd0;}
QPushButton:focus {border-color:#7d9cd2;}
QPushButton:checked {background:#e2ecfc; border-color:#7d9cd2;}
QPushButton#primary, QPushButton[buttonRole="primary"] {background:#416fc1; color:#ffffff; border:1px solid #416fc1;}
QPushButton#primary:hover, QPushButton[buttonRole="primary"]:hover {background:#365fa9; border-color:#365fa9;}
QPushButton#primary:pressed, QPushButton[buttonRole="primary"]:pressed {background:#2e518e;}
QPushButton:disabled, QPushButton[buttonRole="primary"]:disabled {background:#f2f4f8; color:#aab5c5; border-color:#e0e5ed;}
QListWidget {background:white; border:0; outline:0;}
QListWidget::item {padding:7px; margin:3px; border-radius:5px;}
QListWidget::item:selected {background:#dce8fc; color:#294c89;}
QLineEdit,QPlainTextEdit,QSpinBox,QDoubleSpinBox,QComboBox {background:white; border:1px solid #cbd7ea; border-radius:4px; padding:5px;}
QLabel#section {font-size:15px; font-weight:700; color:#4472c4;}
QLabel#muted {color:#65748c; font-size:12px;}
QFrame#panel {background:white; border:1px solid #dce4ef; border-radius:7px;}
QScrollArea {background:#e2e8f2; border:0;}
QTabBar::tab {background:#e6edf7; padding:7px 12px; border:1px solid #d2ddee; max-width:250px; min-width:85px;}
QTabBar::tab:selected {background:white; border-top:2px solid #4472c4; color:#4472c4;}
QTabBar::tab:hover {background:#eff5fd;}
QToolBar#MainToolbar {padding:0px 2px; spacing:1px; border:0;}
QToolBar#MainToolbar::separator {margin:4px 2px;}
QToolBar#MainToolbar QToolButton {padding:2px; min-width:20px; min-height:20px;}
QWidget#CompactHeader, QWidget#CompactHeader QWidget#HeaderControls, QWidget#CompactHeader QWidget#HeaderLower, QWidget#ContextRibbon, QWidget#ContextRibbon QWidget#RibbonGroup, QScrollArea#RibbonScroll, QWidget#RibbonViewport {background:#ffffff;}
QFrame#HeaderDivider {background:#e0e0e0; border:0;}
QWidget#ContextRibbon QPushButton {padding:3px 8px; font-size:12px; min-height:18px; border-radius:6px;}
QWidget#ContextRibbon QComboBox, QWidget#ContextRibbon QSpinBox, QWidget#ContextRibbon QDoubleSpinBox, QWidget#ContextRibbon QLineEdit {padding:2px 5px; font-size:12px; min-height:19px;}
QTabBar#DocumentTabs {background:#ffffff; border:0;}
QTabBar#DocumentTabs::base {background:#ffffff; border:0;}
QTabBar#DocumentTabs QToolButton {background:#ffffff;}
QToolBar#PageTools {background:#ffffff;border:0;padding:0px;spacing:1px;}
QToolBar#PageTools QToolButton {padding:2px;min-width:18px;min-height:18px;}
QWidget#ReadingLayout QToolButton {padding:3px; min-width:20px; min-height:20px;}
QTabBar#DocumentTabs::tab {padding:3px 5px; min-width:0px; max-width:220px; height:20px; border-top-left-radius:4px; border-top-right-radius:4px;}
QTabBar#DocumentTabs::close-button {width:12px;height:12px;}

'''

def toolbar_icon(key):
    # Raster assets are bundled on every platform. Do not rely on Qt's SVG
    # image-format / icon-engine plugins in a frozen Windows application.
    icon=QIcon()
    for suffix,dpr in [('',1.0),('@2x',2.0)]:
        pm=QPixmap()
        path=TOOLBAR_ASSETS/(key+suffix+'.png')
        if path.is_file() and pm.loadFromData(path.read_bytes(),'PNG'):
            pm.setDevicePixelRatio(dpr); icon.addPixmap(pm)
    return icon

# Colors describe the next operation, not the color of a previously selected annotation.
MARK_COLOR_DEFAULTS={key:(.95,.15,.15) for key in (*MARKUPS,'rectangle','checkmark','xmark')}
MARK_COLOR_DEFAULTS.update(highlight=(1,.85,.05),circle=(0,0,0),checkmark=(0,0,0),xmark=(0,0,0))

def color_indicator_icon(key,colors):
    icon=QIcon()
    for suffix,dpr in [('',1),('@2x',2)]:
        base=QPixmap(str(TOOLBAR_ASSETS/(key+suffix+'.png')))
        pm=QPixmap(20*dpr,20*dpr);pm.setDevicePixelRatio(dpr);pm.fill(Qt.GlobalColor.transparent)
        p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(QRectF(2,0,16,16),base,QRectF(base.rect()))
        # Outline makes white fills visible on a white toolbar, too.
        count=len(colors);width=(16-(count-1))/count
        for i,color in enumerate(colors):
            p.setPen(QPen(QColor('#a0a7b1'),.65));p.setBrush(QColor.fromRgbF(*color))
            p.drawRect(QRectF(2+i*(width+1),17,width,2.5))
        p.end();icon.addPixmap(pm)
    return icon

def copy_mode_icon(key):
    icon=QIcon()
    for dpr in (1,2):
        pm=QPixmap(20*dpr,20*dpr);pm.setDevicePixelRatio(dpr);pm.fill(Qt.GlobalColor.transparent)
        p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen=QPen(QColor('#42556e'),1.6);pen.setCapStyle(Qt.PenCapStyle.RoundCap);p.setPen(pen)
        if key=='original':
            for y,end in ((5,16),(10,13),(15,16)):p.drawLine(3,y,end,y)
        elif key=='join':
            p.drawLine(2,7,18,7);p.drawLine(2,13,18,13)
            p.drawLine(8,4,11,7);p.drawLine(8,10,11,7)
        elif key=='space':
            for x in (2,12):p.drawLine(x,7,x+6,7);p.drawLine(x,13,x+6,13)
            p.drawPoint(10,10)
        else:
            font=QFont();font.setPixelSize(10);font.setBold(True);p.setFont(font)
            p.drawText(QRectF(0,0,20,13),Qt.AlignmentFlag.AlignCenter,{'english':'EC','english_auto':'EA','english_aggressive':'E+','english_single':'E1','japanese':'JP','auto':'A+'}[key])
            p.drawLine(3,16,17,16)
        p.end();icon.addPixmap(pm)
    return icon

def configure_icon_button(button,label,size):
    if isinstance(button,QToolButton):
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        button.setIconSize(QSize(size,size)); button.setAccessibleName(label)

def full_copy_mode_width(combo):
    # Size against the longest label, not the current selection, and reserve
    # room for the arrow and stylesheet margins. No hard maximum width.
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
    combo.ensurePolished()
    metrics=QFontMetrics(combo.font())
    width=max(metrics.horizontalAdvance(combo.itemText(i)) for i in range(combo.count()))+48
    combo.setMinimumWidth(max(width,320))
    combo.view().setTextElideMode(Qt.TextElideMode.ElideNone)
    combo.view().setMinimumWidth(combo.minimumWidth())

def modifier_key(mods):
    names=[]
    if mods & (Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.MetaModifier):names.append('ctrl')
    if mods & Qt.KeyboardModifier.ShiftModifier:names.append('shift')
    if mods & Qt.KeyboardModifier.AltModifier:names.append('alt')
    return '+'.join(names) or 'none'

def gesture_label(value):
    names={'ctrl':'Command' if sys.platform=='darwin' else 'Ctrl','alt':'Option' if sys.platform=='darwin' else 'Alt','shift':'Shift','none':''}
    button,sep,mods=value.partition(':')
    if not sep:mods=button;button=''
    text=' + '.join(names[k] for k in mods.split('+') if names.get(k))
    return (text+' + ' if text else '')+button.title()+' drag' if button else text

def pixmap(page,scale):
    p=page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False,colorspace=fitz.csRGB)
    return QPixmap.fromImage(QImage(p.samples,p.width,p.height,p.stride,QImage.Format.Format_RGB888).copy())

# Do not reset the native Qt input context during IME preedit/commit.
class InlineLine(QLineEdit):
    apply_requested=Signal(); cancel_requested=Signal(); composition_finished=Signal()
    def composing(self):
        return bool(getattr(self,'ime_preedit','') or getattr(self,'ime_busy',False))
    def inputMethodEvent(self,e):
        self.ime_busy=True;self.ime_preedit=e.preeditString()
        try:super().inputMethodEvent(e)
        finally:self.ime_busy=False
        if not self.ime_preedit:self.composition_finished.emit()
    def event(self,e):
        if e.type()==QEvent.Type.ShortcutOverride and (self.composing() or e.key() in (Qt.Key.Key_Escape,Qt.Key.Key_Return,Qt.Key.Key_Enter)):
            e.accept();return True
        return super().event(e)
    def keyPressEvent(self,e):
        if self.composing():return super().keyPressEvent(e)
        if e.key()==Qt.Key.Key_Escape:self.cancel_requested.emit();return
        if e.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):self.apply_requested.emit();return
        super().keyPressEvent(e)

class InlineParagraph(QPlainTextEdit):
    apply_requested=Signal(); cancel_requested=Signal(); composition_finished=Signal()
    def composing(self):
        return bool(getattr(self,'ime_preedit','') or getattr(self,'ime_busy',False))
    def inputMethodEvent(self,e):
        self.ime_busy=True;self.ime_preedit=e.preeditString()
        try:super().inputMethodEvent(e)
        finally:self.ime_busy=False
        if not self.ime_preedit:self.composition_finished.emit()
    def event(self,e):
        if e.type()==QEvent.Type.ShortcutOverride and (self.composing() or e.key() in (Qt.Key.Key_Escape,Qt.Key.Key_Return,Qt.Key.Key_Enter)):
            e.accept();return True
        return super().event(e)
    def keyPressEvent(self,e):
        if self.composing():return super().keyPressEvent(e)
        if e.key()==Qt.Key.Key_Escape:self.cancel_requested.emit();return
        if e.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and e.modifiers() & (Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.MetaModifier):self.apply_requested.emit();return
        super().keyPressEvent(e)

class BrandLogo(QLabel):
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            QDesktopServices.openUrl(QUrl(WEBSITE));e.accept();return
        super().mouseReleaseEvent(e)
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter,Qt.Key.Key_Space):
            QDesktopServices.openUrl(QUrl(WEBSITE));e.accept();return
        super().keyPressEvent(e)

class Canvas(QLabel):
    selected=Signal(object)
    text_selected=Signal()
    edit_requested=Signal()
    add_requested=Signal(object)
    menu_requested=Signal(object)
    object_moved=Signal(object,object)
    object_selected=Signal(object)
    object_deleted=Signal(object)
    text_moved=Signal(object,object)
    text_deleted=Signal()
    annotation_clicked=Signal(object)
    check_clicked=Signal(object)
    mark_moved=Signal(int,object)
    mark_deleted=Signal(int)
    mark_selected=Signal()
    activated=Signal()
    def __init__(self):
        super().__init__(); self.mode='view'; self.origin=None; self.rubber=QRubberBand(QRubberBand.Shape.Rectangle,self); self.setAlignment(Qt.AlignmentFlag.AlignCenter); self.setScaledContents(True); self.setMouseTracking(True)
        self.web_links=[];self.link_press=None;self.runs=[]; self.items=[]; self.selection=[]; self.anchor=None; self.rotation=fitz.Matrix(1,1); self.derotation=fitz.Matrix(1,1); self.page_size=(1,1); self.ocr=False; self.objects=[]; self.object_key=None; self.drag=None; self.text_drag=None; self.page=None; self.smart_move=False; self.mark_xref=None; self.mark_drag=None; self.added_groups=[];self.added_key=None;self.added_drag=None; self.press_selection=None; self.press_time=0; self.press_pos=None; self.double_time=0; self.double_pos=None; self.double_kind=None; self._eraser_cursor=None; self.hover_mark_pos=None; self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    def set_layer(self,page,layer,ocr=False):
        self.runs=layer; self.items=flatten(layer); self.selection=[]; self.anchor=None; self.rotation=page.rotation_matrix; self.derotation=page.derotation_matrix; self.page_size=(page.rect.width,page.rect.height); self.ocr=ocr; self.page=page;self.web_links=page_web_links(page);self.link_press=None; self.objects=list_objects(page);self.added_groups=added_groups(page);self.added_key=None;self.added_drag=None; self.object_key=None; self.drag=None; self.text_drag=None; self.smart_move=False; self.mark_xref=None; self.mark_drag=None; self.hover_mark_pos=None; self.press_selection=None; self.double_kind=None; self.update()
        if self.mode in ('erase','checkmark','xmark'):self.update_tool_cursor()
    def form_mark_target(self,pos):
        # Use exactly the same hit test for the hover cursor and for a press.
        if self.page is None or pos is None or self.page.parent is None or self.page.parent.is_closed:return None
        return form_mark_at(self.page,self.pdf_point(pos))
    def eraser_cursor(self):
        if self._eraser_cursor is None:
            # The small cross at the bottom-left is the actual erase point.
            pm=QPixmap(32,32);pm.fill(Qt.GlobalColor.transparent)
            painter=QPainter(pm);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            outline=QPen(QColor('#24344f'));outline.setWidthF(1.3);outline.setCapStyle(Qt.PenCapStyle.RoundCap);outline.setJoinStyle(Qt.PenJoinStyle.RoundJoin);painter.setPen(outline)
            painter.setBrush(QColor('#f6b9be'))
            painter.drawPolygon(QPolygonF([QPointF(5,19),QPointF(19,5),QPointF(29,15),QPointF(15,29)]))
            painter.setBrush(QColor('#e8edf4'))
            painter.drawPolygon(QPolygonF([QPointF(5,19),QPointF(11,13),QPointF(21,23),QPointF(15,29)]))
            painter.setPen(QPen(QColor('white'),3));painter.drawLine(1,28,9,28);painter.drawLine(5,24,5,31)
            painter.setPen(QPen(QColor('#24344f'),1));painter.drawLine(1,28,9,28);painter.drawLine(5,24,5,31)
            painter.end();self._eraser_cursor=QCursor(pm,5,28)
        return self._eraser_cursor
    def mark_insert_cursor(self):
        mode=self.mode
        color=QColor.fromRgbF(*getattr(self.window(),'tool_mark_colors',MARK_COLOR_DEFAULTS).get(mode,(0,0,0))).name()
        key=(mode,color)
        cache=getattr(self,'_mark_cursors',{})
        if key not in cache:
            pm=QPixmap(32,32);pm.fill(Qt.GlobalColor.transparent);p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
            points=[QPointF(6,16),QPointF(13,24),QPointF(27,7)] if mode=='checkmark' else [QPointF(8,8),QPointF(24,24),QPointF(24,8),QPointF(8,24)]
            for ink,width in [('white',5),(color,2.8)]:
                pen=QPen(QColor(ink),width);pen.setCapStyle(Qt.PenCapStyle.RoundCap);p.setPen(pen)
                p.drawLine(points[0],points[1]);p.drawLine(points[1] if mode=='checkmark' else points[2],points[2] if mode=='checkmark' else points[3])
            p.end();cache={key:QCursor(pm,16,16)};self._mark_cursors=cache
        return cache[key]
    def update_tool_cursor(self,pos=None):
        if self.mode=='erase':self.hover_mark_pos=None;self.setCursor(self.eraser_cursor());return
        if self.mode in ('checkmark','xmark'):
            if pos is None and self.underMouse():pos=QPointF(self.mapFromGlobal(QCursor.pos()))
            self.hover_mark_pos=QPointF(pos) if pos is not None and self.rect().contains(pos.toPoint()) else None
            moving=self.mark_drag is not None or self.form_mark_target(self.hover_mark_pos) is not None
            self.setCursor(Qt.CursorShape.OpenHandCursor if moving else self.mark_insert_cursor());return
        self.hover_mark_pos=None
        self.setCursor(Qt.CursorShape.IBeamCursor if self.text_mode() else Qt.CursorShape.CrossCursor)
    def enterEvent(self,e):
        if self.mode in ('erase','checkmark','xmark') and self.page is not None:self.update_tool_cursor(e.position())
        super().enterEvent(e)
    def leaveEvent(self,e):
        self.hover_mark_pos=None
        if self.mode in ('checkmark','xmark') and self.mark_drag is None:self.setCursor(self.mark_insert_cursor())
        super().leaveEvent(e)
    def hovered_form_mark(self):
        if self.mode not in ('checkmark','xmark') or self.mark_drag is not None:return None
        return self.form_mark_target(self.hover_mark_pos)
    def pdf_point(self,point):
        return fitz.Point(point.x()*self.page_size[0]/max(1,self.width()),point.y()*self.page_size[1]/max(1,self.height()))*self.derotation
    def screen_point(self,point):
        p=point*self.rotation; return QPointF(p.x*self.width()/self.page_size[0],p.y*self.height()/self.page_size[1])
    def screen_rect(self,box):
        r=box*self.rotation
        return QRectF(r.x0*self.width()/self.page_size[0],r.y0*self.height()/self.page_size[1],r.width*self.width()/self.page_size[0],r.height*self.height()/self.page_size[1])
    def object_box(self):
        return next((self.screen_rect(r) for k,r,n in self.objects if k==self.object_key),None)
    def handles(self,r):
        return [r.topLeft(),r.topRight(),r.bottomLeft(),r.bottomRight()]
    def handle_at(self,r,pos):
        for i,c in enumerate(self.handles(r)):
            if abs(c.x()-pos.x())<=8 and abs(c.y()-pos.y())<=8:return i
        return None
    def added_at(self,pos):
        return next(((k,r) for k,r in reversed(self.added_groups) if self.screen_rect(r).contains(pos)),None)
    def added_operation(self,delta=None):
        key=self.added_key;w=self.window();index=self.page.number
        if key is None:return
        try:
            if delta is None:delete_added_text(w.need(),index,key)
            else:move_added_text(w.need(),index,key,delta)
        except Exception:
            w.refresh(preserve_read_position=True);raise
        w.index=index
        if w.multi_read():w.refresh_read_annotation(index);c=w.read_canvases[index]
        else:w.refresh_moved_page();c=w.canvas
        c.added_key=key if delta is not None else None;c.setFocus();c.update()
    def object_at(self,pos):
        return next((k for k,b,n in reversed(self.objects) if self.screen_rect(b).contains(pos)),None)
    def object_press(self,pos):
        r=self.object_box(); handle=self.handle_at(r,pos) if r is not None else None
        if handle is None:
            found=next(((k,self.screen_rect(b)) for k,b,n in reversed(self.objects) if self.screen_rect(b).contains(pos)),None)
            if not found:
                self.object_key=None; self.object_selected.emit(None); self.update(); return
            self.object_key,r=found
        self.object_selected.emit(self.object_key)
        self.drag={'start':QPointF(pos),'original':QRectF(r),'rect':QRectF(r),'handle':handle,'base':None,'preview':None}
        self.update()
    def object_move(self,pos):
        d=self.drag; r=d['original']; handle=d['handle']; delta=pos-d['start']
        if d['base'] is None and (abs(delta.x())+abs(delta.y())>2):
            a=get_object(self.page,self.object_key); flags=a.flags
            try:
                scale=min(2,1800/max(a.rect.width,a.rect.height)); pm=a.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=True)
                d['preview']=QPixmap.fromImage(QImage(pm.samples,pm.width,pm.height,pm.stride,QImage.Format.Format_RGBA8888_Premultiplied).copy())
                a.set_flags(flags|fitz.PDF_ANNOT_IS_HIDDEN)
                d['base']=pixmap(self.page,self.width()/self.page_size[0])
            finally:a.set_flags(flags)
        if handle is None:
            x=max(0,min(self.width()-r.width(),r.x()+delta.x())); y=max(0,min(self.height()-r.height(),r.y()+delta.y())); new=QRectF(x,y,r.width(),r.height())
        else:
            corners=self.handles(r); fixed=corners[3-handle]; moving=corners[handle]+delta
            sx=-1 if handle in (0,2) else 1; sy=-1 if handle in (0,1) else 1
            ratio=r.width()/max(.001,r.height())
            # Project pointer onto the original diagonal; preserve the aspect ratio.
            w=((moving.x()-fixed.x())*sx+(moving.y()-fixed.y())*sy/ratio)/(1+1/ratio**2)
            maxw=min(fixed.x() if sx<0 else self.width()-fixed.x(),(fixed.y() if sy<0 else self.height()-fixed.y())*ratio)
            w=min(maxw,max(min(8,8*ratio),w)); h=w/ratio
            if is_shape(get_object(self.page,self.object_key)):
                w=max(1,min(fixed.x() if sx<0 else self.width()-fixed.x(),max(8,(moving.x()-fixed.x())*sx))); h=max(1,min(fixed.y() if sy<0 else self.height()-fixed.y(),max(8,(moving.y()-fixed.y())*sy)))
            new=QRectF(min(fixed.x(),fixed.x()+sx*w),min(fixed.y(),fixed.y()+sy*h),w,h)
        d['rect']=new; self.update()
    def object_release(self):
        d=self.drag; self.drag=None
        if d and d['base'] is not None:
            r=d['rect']; b=fitz.Rect(self.pdf_point(r.topLeft()),self.pdf_point(r.bottomRight())).normalize(); self.object_moved.emit(self.object_key,b)
        self.update()
    def select_markup(self,xref):
        self.mark_xref=xref;self.mark_drag=None;self.setFocus();self.update();self.mark_selected.emit()
    def mark_rect(self):
        if self.mark_xref is None or self.page is None:return None
        try:return self.page.load_annot(self.mark_xref).rect
        except Exception:return None
    def begin_mark_drag(self,xref,pos):
        self.select_markup(xref);r=self.mark_rect()
        if r is not None:self.mark_drag={'start':self.pdf_point(pos),'rect':r,'delta':fitz.Point(0,0)}
    def click_near(self,a,b):
        return a is not None and b is not None and (a-b).manhattanLength()<=max(5,QApplication.startDragDistance())
    def select_unit(self,k):
        self.selection=unit_selection(self.items,k);self.anchor=None;self.update()
    def floating_contains(self,pos):
        run=movable_run(self.runs,self.selection)
        return run is not None and self.screen_rect(run['box']).adjusted(-3,-3,3,3).contains(pos)
    def start_text_drag(self,pos):
        run=movable_run(self.runs,self.selection)
        if run is not None and not self.ocr:self.text_drag={'run':run,'start':self.pdf_point(pos),'delta':fitz.Point(0,0)}
        else:self.text_drag=None
        return self.text_drag is not None
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):
            target=self.hovered_form_mark()
            if target is not None:
                self.mark_deleted.emit(target);e.accept();return
        if self.added_key is not None and self.page is not None:
            if e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):self.window().safe(lambda:self.added_operation());return
            arrows={Qt.Key.Key_Left:(-1,0),Qt.Key.Key_Right:(1,0),Qt.Key.Key_Up:(0,-1),Qt.Key.Key_Down:(0,1)}
            if e.key() in arrows:
                dx,dy=arrows[e.key()];step=5 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
                self.window().safe(lambda:self.added_operation(fitz.Point(dx*step,dy*step)));return
        if self.mark_xref is not None:
            if e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):self.mark_deleted.emit(self.mark_xref);return
            arrows={Qt.Key.Key_Left:(-1,0),Qt.Key.Key_Right:(1,0),Qt.Key.Key_Up:(0,-1),Qt.Key.Key_Down:(0,1)}
            if e.key() in arrows and self.page is not None:
                dx,dy=arrows[e.key()];step=5 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
                r=self.page.load_annot(self.mark_xref)
                if r.info.get('subject') in ('Check mark','X mark'):
                    delta=fitz.Point(dx*step,dy*step)*self.derotation-fitz.Point(0,0)*self.derotation;self.mark_moved.emit(self.mark_xref,delta);return
        if self.mode=='objects' and self.object_key:
            if e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):self.object_deleted.emit(self.object_key);return
            arrows={Qt.Key.Key_Left:(-1,0),Qt.Key.Key_Right:(1,0),Qt.Key.Key_Up:(0,-1),Qt.Key.Key_Down:(0,1)}
            if e.key() in arrows and self.page is not None:
                dx,dy=arrows[e.key()];step=5 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
                old=get_object(self.page,self.object_key).rect;new=nudge_rect(self.page,old,dx*step,dy*step)
                if new!=old:self.object_moved.emit(self.object_key,new)
                return
        if (self.mode=='move_text' or self.smart_move) and self.selection and e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace):
            self.text_deleted.emit();return
        super().keyPressEvent(e)
    def text_mode(self):return self.mode in ('view','select','smart_select','direct','rect_select')+MARKUPS
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton and self.window().pdf is None and self is self.window().canvas:
            self.window().safe(self.window().open);return
        if e.button()!=Qt.MouseButton.LeftButton or not self.pixmap() or self.pixmap().isNull():return super().mousePressEvent(e)
        if getattr(self,'editing',False):return
        w=self.window();mods=e.modifiers()
        if self.mode in ('image','stamp','signature','signature_once','objects') or (self.object_at(e.position()) is not None and w.mouse_matches('move_object',mods)):
            self.activated.emit()
            with w._preserve_object_view():self.setFocus()
        else:self.setFocus();self.activated.emit()
        self.link_press=None
        if self.mode in ('view','select','smart_select') and mods==Qt.KeyboardModifier.NoModifier:
            url=web_link_at(self.web_links,self.pdf_point(e.position()))
            if url:self.link_press=(url,QPointF(e.position()))
        found=self.added_at(e.position()) if self.mode in ('view','select','smart_select','text','objects') and w.mouse_matches('move_added',mods) else None
        self.added_key=None;self.added_drag=None
        if found:
            self.added_key,rect=found;self.selection=[];self.smart_move=False;self.object_key=None;self.mark_xref=None;self.added_drag={'rect':rect,'start':self.pdf_point(e.position()),'delta':fitz.Point(0,0)};self.update();return
        self.update()
        if self.mode=='note':
            self.window().safe(lambda:self.window().comment_at(self.pdf_point(e.position())));return
        if self.mode=='erase':
            self.annotation_clicked.emit(self.pdf_point(e.position()));return
        if self.mode in ('checkmark','xmark'):
            xref=self.form_mark_target(e.position())
            if xref is not None:self.begin_mark_drag(xref,e.position());self.update_tool_cursor(e.position())
            else:self.select_markup(None);self.check_clicked.emit(self.pdf_point(e.position()))
            return
        if self.mode in ('text','view','select','smart_select','stamp','signature','signature_once','image','shape_rect','shape_ellipse') and self.object_at(e.position()) is not None and w.mouse_matches('move_object',mods):
            with w._preserve_object_view():
                w.set_mode('objects');self.setFocus();self.object_press(e.position())
            return
        if self.mode in ('smart_select','stamp','signature','signature_once','image','shape_rect','shape_ellipse') and self.object_at(e.position()) is not None and modifier_key(mods)=='none':
            with w._preserve_object_view():
                w.set_mode('objects');self.setFocus();self.object_press(e.position())
            return
        if self.mode in ('smart_select','view','select','direct','move_text','text'):
            pt=self.pdf_point(e.position());k=hit(self.items,pt,2)
            self.press_pos=QPointF(e.position());self.press_selection=None;self.double_kind=None
            self.anchor=None;self.origin=None;self.rubber.hide();self.text_drag=None
            mods=e.modifiers();mod=modifier_key(mods)
            if self.mode=='smart_select' and self.smart_move and mod=='none' and self.floating_contains(e.position()):
                self.start_text_drag(e.position());self.text_selected.emit();return
            was_floating=self.smart_move;self.smart_move=False
            if was_floating:self.window().update_properties_visibility()
            if self.mode=='smart_select' and self.page is not None:
                xref=form_mark_at(self.page,pt)
                if xref is not None and mod=='none':self.begin_mark_drag(xref,e.position());return
            if self.mark_xref is not None:self.select_markup(None)
            if self.mode=='smart_select':
                inside=k is not None and any(item[:2]==self.items[k][:2] for item in self.selection)
                gesture=mc.native_action(mod,{key:w.mouse_binding(key) for key in ('edit_unit','move_unit','move_partial')},k is not None and not self.ocr,inside)
                if gesture=='edit_unit':
                    self.select_unit(k);self.edit_requested.emit();return
                if gesture=='blank_check' and k is None and self.page is not None:
                    action,_=smart_target(self.page,self.items,pt,self.ocr)
                    if action=='add':self.selection=[];self.update();self.add_requested.emit(pt);return
                if gesture in ('move_unit','move_partial'):
                    if gesture=='move_unit':self.select_unit(k)
                    self.smart_move=self.start_text_drag(e.position());self.update();self.text_selected.emit();
                    if not self.smart_move:self.window().statusBar().showMessage('Partial move requires contiguous text in one style run. Nothing changed.',7000)
                    return
            if self.mode=='direct':
                if k is not None and not self.ocr:self.select_unit(k);self.edit_requested.emit()
                return
            if self.mode=='text':
                if self.page is not None:self.add_requested.emit(pt)
                return
            if self.mode=='move_text':
                if not self.floating_contains(e.position()):self.select_unit(k if not self.ocr else None)
                self.start_text_drag(e.position());self.text_selected.emit();return
        if self.mode=='objects':self.object_press(e.position()); return
        if self.text_mode() and self.mode!='rect_select':
            self.anchor=hit(self.items,self.pdf_point(e.position()),max(2,5*self.page_size[0]/self.width())); self.selection=[] if self.anchor is None else [self.items[self.anchor]]; self.update(); return
        self.origin=e.position().toPoint(); self.rubber.setGeometry(QRect(self.origin,QSize())); self.rubber.show()
    def mouseMoveEvent(self,e):
        if self.link_press and not self.click_near(self.link_press[1],e.position()):self.link_press=None
        if self.added_drag is not None and e.buttons() & Qt.MouseButton.LeftButton:
            d=self.added_drag;r=d['rect'];b=self.page.rect*self.derotation;delta=self.pdf_point(e.position())-d['start'];d['delta']=fitz.Point(max(b.x0-r.x0,min(b.x1-r.x1,delta.x)),max(b.y0-r.y0,min(b.y1-r.y1,delta.y)));self.update();return
        if self.mark_drag and e.buttons() & Qt.MouseButton.LeftButton:
            if self.mode in ('checkmark','xmark'):self.setCursor(Qt.CursorShape.ClosedHandCursor)
            d=self.mark_drag;r=d['rect'];b=self.page.rect*self.derotation;delta=self.pdf_point(e.position())-d['start'];d['delta']=fitz.Point(max(b.x0-r.x0,min(b.x1-r.x1,delta.x)),max(b.y0-r.y0,min(b.y1-r.y1,delta.y)));self.update();return
        if self.mode in ('erase','checkmark','xmark'):
            self.update_tool_cursor(e.position());return
        if self.mode=='move_text' or self.smart_move:
            self.setCursor(Qt.CursorShape.SizeAllCursor if self.text_drag or self.floating_contains(e.position()) else Qt.CursorShape.ArrowCursor)
            if self.text_drag and e.buttons() & Qt.MouseButton.LeftButton:
                d=self.text_drag;delta=self.pdf_point(e.position())-d['start'];r=d['run']['box'];b=self.page.rect*self.derotation
                d['delta']=fitz.Point(max(b.x0-r.x0,min(b.x1-r.x1,delta.x)),max(b.y0-r.y0,min(b.y1-r.y1,delta.y)));self.update()
            return
        if self.mode=='objects':
            if self.drag and e.buttons() & Qt.MouseButton.LeftButton:self.object_move(e.position())
            else:self.setCursor(Qt.CursorShape.SizeAllCursor if self.object_at(e.position()) is not None or (self.object_box() is not None and self.handle_at(self.object_box(),e.position()) is not None) else Qt.CursorShape.ArrowCursor)
            return
        if self.anchor is not None and e.buttons() & Qt.MouseButton.LeftButton:
            pt=self.pdf_point(e.position()); k=hit(self.items,pt,max(3,12*self.page_size[0]/self.width()))
            if k is None and self.items:k=min(range(len(self.items)),key=lambda j:abs((self.items[j][2]['box'].tl+self.items[j][2]['box'].br)/2-pt))
            if k is not None:
                if k!=self.anchor:self.press_selection=None
                self.selection=self.items[min(k,self.anchor):max(k,self.anchor)+1]; self.update()
        elif self.origin is not None:self.rubber.setGeometry(QRect(self.origin,e.position().toPoint()).normalized().intersected(self.rect()))
        elif self.mode in ('shape_rect','shape_ellipse'):
            self.setCursor(Qt.CursorShape.OpenHandCursor if self.object_at(e.position()) is not None else Qt.CursorShape.CrossCursor)
        elif self.text_mode():
            link=self.mode in ('view','select','smart_select') and web_link_at(self.web_links,self.pdf_point(e.position()))
            self.setCursor(Qt.CursorShape.PointingHandCursor if link else Qt.CursorShape.IBeamCursor if hit(self.items,self.pdf_point(e.position()),2) is not None else Qt.CursorShape.ArrowCursor)
    def mouseReleaseEvent(self,e):
        if e.button()!=Qt.MouseButton.LeftButton:return super().mouseReleaseEvent(e)
        press=self.link_press;self.link_press=None
        if press and self.click_near(press[1],e.position()) and self.mode in ('view','select','smart_select') and e.modifiers()==Qt.KeyboardModifier.NoModifier and not (self.added_drag or self.mark_drag or self.text_drag) and press[0]==web_link_at(self.web_links,self.pdf_point(e.position())):
            self.anchor=None;self.origin=None;self.rubber.hide();self.selection=[];self.update();self.text_selected.emit();QDesktopServices.openUrl(QUrl(press[0]));return
        if self.added_drag is not None:
            d=self.added_drag;self.added_drag=None;self.update()
            if abs(d['delta'])>.5:self.window().safe(lambda:self.added_operation(d['delta']))
            return
        if self.mark_drag is not None:
            d=self.mark_drag;self.mark_drag=None;self.update()
            if abs(d['delta'])>.5:self.mark_moved.emit(self.mark_xref,d['delta'])
            if self.mode in ('checkmark','xmark'):self.update_tool_cursor(e.position())
            return
        if self.mode in ('erase','checkmark','xmark'):return
        if self.mode=='objects':self.object_release(); return
        if self.mode=='move_text' or self.smart_move:
            d=self.text_drag;self.text_drag=None;self.update()
            if d and abs(d['delta'])>1:self.double_kind=None;self.text_moved.emit(d['run'],d['delta'])
            return
        if self.anchor is not None:
            if self.mode in ('view','select','smart_select') and len(self.selection)==1 and self.click_near(self.press_pos,e.position()):self.selection=[];self.update()
            self.anchor=None; self.text_selected.emit(); return
        if self.origin is not None:
            r=QRect(self.origin,e.position().toPoint()).normalized().intersected(self.rect()); self.origin=None; self.rubber.hide()
            if r.width()>3 and r.height()>3:
                if self.mode=='rect_select':
                    box=fitz.Rect(self.pdf_point(r.topLeft()),self.pdf_point(r.bottomRight())).normalize(); self.selection=[item for item in self.items if box.contains((item[2]['box'].tl+item[2]['box'].br)/2)]; self.update(); self.text_selected.emit()
                else:self.selected.emit(r)
    def mouseDoubleClickEvent(self,e):
        # No multi-click editing or selection shortcuts. The first press already
        # handled the gesture; swallow the second press rather than opening a draft.
        e.accept()
    def contextMenuEvent(self,e):self.menu_requested.emit(e.globalPos())
    def paintEvent(self,e):
        super().paintEvent(e)
        if self.added_key is not None:
            rect=next((r for k,r in self.added_groups if k==self.added_key),None)
            if rect is not None:
                if self.added_drag:
                    dx,dy=self.added_drag['delta'];rect=rect+(dx,dy,dx,dy)
                painter=QPainter(self);painter.setPen(QPen(QColor('#4472c4'),1.5,Qt.PenStyle.DashLine));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRect(self.screen_rect(rect));painter.end();return
        if self.mode=='objects':
            r=self.drag['rect'] if self.drag else self.object_box()
            if r is not None:
                painter=QPainter(self); painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                if self.drag and self.drag['base'] is not None:
                    base=self.drag['base']; pm=self.drag['preview']; painter.drawPixmap(QRectF(self.rect()),base,QRectF(base.rect())); painter.drawPixmap(r,pm,QRectF(pm.rect()))
                painter.setPen(QPen(QColor('#4472c4'),1.5)); painter.setBrush(Qt.BrushStyle.NoBrush); painter.drawRect(r); painter.setBrush(QColor('white'))
                for c in self.handles(r):painter.drawRect(QRectF(c.x()-4,c.y()-4,8,8))
                painter.end()
            return
        if self.mark_xref is not None:
            r=self.mark_rect()
            if r is not None:
                if self.mark_drag:
                    dx,dy=self.mark_drag['delta'];r=r+(dx,dy,dx,dy)
                painter=QPainter(self);painter.setPen(QPen(QColor('#4472c4'),1.5,Qt.PenStyle.DashLine));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawRect(self.screen_rect(r));painter.end()
        if (self.mode=='move_text' or self.smart_move) and self.selection:
            r=fitz.Rect(self.selection[0][2]['box']);
            for _,_,char in self.selection[1:]:r|=char['box']
            d=self.text_drag
            if d:
                delta=d['delta'];r=fitz.Rect(r.x0+delta.x,r.y0+delta.y,r.x1+delta.x,r.y1+delta.y)
            painter=QPainter(self);painter.setPen(QPen(QColor('#4472c4'),1.5,Qt.PenStyle.DashLine));painter.setBrush(QColor(68,114,196,20));painter.drawRect(self.screen_rect(r));painter.end();return
        if not self.selection or getattr(self,'editing',False):return
        painter=QPainter(self); painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(65,145,230,85))
        for q in selection_quads(self.runs,self.selection):painter.drawPolygon(QPolygonF([self.screen_point(p) for p in (q.ul,q.ur,q.lr,q.ll)]))
        painter.end()

class Pages(QListWidget):
    reordered=Signal(object)
    def __init__(self):
        super().__init__(); self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection); self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove); self.setDefaultDropAction(Qt.DropAction.MoveAction); self.setIconSize(QSize(106,140)); self.setSpacing(3)
    def dropEvent(self,e):
        super().dropEvent(e)
        if e.isAccepted(): self.reordered.emit([self.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.count())])

class DetachableTabs(QWidget):
    currentChanged=Signal(int)
    tabCloseRequested=Signal(int)
    detach_requested=Signal(int,object)
    reorder_requested=Signal(int,int)
    TAB_WIDTH=220
    def __init__(self):
        super().__init__();self.labels=[];self.current=-1;self.hover_tab=-1;self.drag_tab=-1;self.drag_start=None;self.close_press=-1
        self.setMouseTracking(True);self.setMinimumWidth(0);self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
    def count(self):return len(self.labels)
    def addTab(self,label):self.labels.append(label);self.update();return len(self.labels)-1
    def removeTab(self,i):self.labels.pop(i);self.update()
    def tabData(self,i):return self.labels[i]
    def tabText(self,i):return self.labels[i]
    def set_document_label(self,i,label):self.labels[i]=label;self.update()
    def currentIndex(self):return self.current
    def setCurrentIndex(self,i):
        if i!=self.current:self.current=i;self.hover_tab=-1;self.update();self.currentChanged.emit(i)
    def expand_tab(self,i):self.hover_tab=i;self.update()
    def visible_indices(self):
        n=self.count();capacity=max(1,1+max(0,self.width()-self.TAB_WIDTH)//48)
        start=max(0,min(max(0,self.current-capacity+1),n-capacity))
        return list(range(start,min(n,start+capacity))) if n*self.TAB_WIDTH>self.width() else list(range(n))
    def tabRect(self,i):
        ids=self.visible_indices()
        if i not in ids:return QRect()
        width=min(self.TAB_WIDTH,max(1,self.width()));step=min(width,max(1,(self.width()-width)//max(1,len(ids)-1)))
        offset=ids.index(i)*step
        if self.current in ids and ids.index(i)>ids.index(self.current):offset+=width-step
        if i!=self.current and self.current in ids and ids.index(i)>ids.index(self.current):
            width=min(width,max(1,self.width()-offset))
        return QRect(offset,2,width,max(1,self.height()-3))
    def paint_order(self):
        ids=self.visible_indices();return [i for i in ids if i not in (self.current,self.hover_tab)]+([self.hover_tab] if self.hover_tab in ids and self.hover_tab!=self.current else [])+([self.current] if self.current in ids else [])
    def tabAt(self,pos):return next((i for i in reversed(self.paint_order()) if self.tabRect(i).contains(pos)),-1)
    def close_rect(self,i):
        r=self.tabRect(i);return QRect(r.right()-23,r.top()+3,20,r.height()-6)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.fillRect(self.rect(),QColor('white'))
        for i in self.paint_order():
            r=self.tabRect(i);active=i==self.current;hover=i==self.hover_tab
            p.setPen(QPen(QColor('#4472c4' if active else '#c4cfdd'),1));p.setBrush(QColor('#ffffff' if active else '#eef4fb' if hover else '#e3ebf5'));p.drawRoundedRect(r.adjusted(0,0,-1,-1),5,5)
            if active:p.fillRect(r.x()+5,r.y(),max(0,r.width()-10),2,QColor('#4472c4'))
            p.setPen(QColor('#315e9c' if active else '#42546b'));textrect=r.adjusted(9,0,-26,0);p.drawText(textrect,Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft,p.fontMetrics().elidedText(self.labels[i],Qt.TextElideMode.ElideMiddle,max(0,textrect.width())))
            if active or hover:p.drawText(self.close_rect(i),Qt.AlignmentFlag.AlignCenter,'×')
        p.end()
    def leaveEvent(self,e):
        if self.drag_tab<0:self.expand_tab(-1)
        super().leaveEvent(e)
    def outside_strip(self,pos):return not self.rect().adjusted(-24,-28,24,28).contains(self.mapFromGlobal(pos))
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.MiddleButton:
            i=self.tabAt(e.position().toPoint())
            if i>=0:self.tabCloseRequested.emit(i)
            e.accept();return
        if e.button()!=Qt.MouseButton.LeftButton:return
        i=self.tabAt(e.position().toPoint());self.close_press=i if i>=0 and i in (self.current,self.hover_tab) and self.close_rect(i).contains(e.position().toPoint()) else -1
        self.drag_tab=i;self.drag_start=e.globalPosition().toPoint() if i>=0 else None
    def mouseMoveEvent(self,e):
        if self.drag_tab>=0:
            self.setCursor(Qt.CursorShape.DragCopyCursor if self.outside_strip(e.globalPosition().toPoint()) else Qt.CursorShape.ArrowCursor);return
        i=self.tabAt(e.position().toPoint());self.expand_tab(i);self.setToolTip(self.labels[i] if i>=0 else '')
    def mouseReleaseEvent(self,e):
        i,start,close=self.drag_tab,self.drag_start,self.close_press;self.drag_tab=-1;self.drag_start=None;self.close_press=-1;self.unsetCursor()
        if i<0 or e.button()!=Qt.MouseButton.LeftButton:return
        pos=e.globalPosition().toPoint();target=self.tabAt(e.position().toPoint());moved=start is not None and (pos-start).manhattanLength()>=QApplication.startDragDistance()
        if moved and self.outside_strip(pos):self.detach_requested.emit(i,pos)
        elif moved and target>=0 and target!=i:self.reorder_requested.emit(i,target)
        elif not moved and close==i and self.close_rect(i).contains(e.position().toPoint()):self.tabCloseRequested.emit(i)
        elif not moved:self.setCurrentIndex(i)
    def contextMenuEvent(self,e):
        i=self.tabAt(e.pos())
        if i<0:return
        menu=QMenu(self);action=menu.addAction('Move tab to new window')
        if menu.exec(e.globalPos())==action:self.detach_requested.emit(i,e.globalPos())

class ReviewText(QPlainTextEdit):
    candidate_clicked=Signal(int,object)
    def __init__(self):
        super().__init__();self.choices=[]
    def show_review(self,text,choices):
        self.setPlainText(text);self.choices=[];highlights=[]
        for c in choices:
            # QTextCursor counts UTF-16 code units, unlike Python strings.
            a=len(text[:c.start].encode('utf-16-le'))//2;b=len(text[:c.end].encode('utf-16-le'))//2
            cursor=QTextCursor(self.document());cursor.setPosition(a);cursor.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
            item=QTextEdit.ExtraSelection();item.cursor=cursor;item.format.setBackground(QColor('#ffe58a'));highlights.append(item);self.choices.append((a,b,c))
        self.setExtraSelections(highlights)
    def mouseReleaseEvent(self,e):
        super().mouseReleaseEvent(e)
        if self.isReadOnly() and e.button()==Qt.MouseButton.LeftButton:
            n=self.cursorForPosition(e.position().toPoint()).position()
            for a,b,c in self.choices:
                if a<=n<b:self.candidate_clicked.emit(c.key,e.globalPosition().toPoint());break

class Window(QMainWindow):
    association_result=Signal(str)
    instances=[]
    def __init__(self):
        super().__init__(); self.association_result.connect(self.pdf_default_result); self.pdf=None; self.index=0; self.scale=1.0; self.fit=True; self.mode='view'; self.color=(0,0,0); self.tool_mark_colors=dict(MARK_COLOR_DEFAULTS); self.layer_cache={}; self.portable=portable_dir(); self.settings=self.make_settings(); self.ui_language=setting(self.settings,"language"); self.workspace=setting(self.settings,"workspace"); self.shortcut_defaults={}; self.setWindowTitle(DISPLAY_NAME); self.resize(1280,850); self.setMinimumSize(880,580)
        self.setWindowIcon(QIcon(str(ROOT/'icon.png'))); self.action_map={}; self.setAcceptDrops(True)
        self.inline=None; self.documents=[]; self.active_tab=-1; self.read_layout=setting(self.settings,'layout'); self.read_canvases={}; self.read_active=None; self.read_building=False; self._object_view_depth=0; self.setup_actions(); self.setup_ui(); self.sync_workspace(); self.set_mode(initial_tool(self.workspace)); self.show_empty(); Window.instances.append(self); QApplication.instance().installEventFilter(self)
        controller=getattr(QApplication.instance(),'update_controller',None)
        if controller:controller.sync_indicator(self)
    def make_settings(self):
        if self.portable is not None:
            self.portable.mkdir(parents=True,exist_ok=True)
            return QSettings(str(self.portable/'settings.ini'),QSettings.Format.IniFormat)
        return QSettings('Bayspair',DEV_SETTINGS if is_dev() else 'PDFEditor')
    def tr_ui(self,text):return translate(self.ui_language,text)
    def page_pixmap(self,page):
        logical,target,dpr,render=raster_plan(page.rect.width,page.rect.height,self.scale,self.devicePixelRatioF(),setting(self.settings,'quality'))
        p=page.get_pixmap(matrix=fitz.Matrix(render,render),alpha=False,colorspace=fitz.csRGB)
        image=QImage(p.samples,p.width,p.height,p.stride,QImage.Format.Format_RGB888).copy()
        if (image.width(),image.height())!=target:
            image=image.scaled(target[0],target[1],Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
        px=QPixmap.fromImage(image);px.setDevicePixelRatio(dpr)
        return px
    def mouse_binding(self,key):return mc.binding(self.settings,key)
    def mouse_matches(self,key,mods):return modifier_key(mods)==self.mouse_binding(key)
    def pan_press(self,e):
        button={Qt.MouseButton.LeftButton:'left',Qt.MouseButton.MiddleButton:'middle'}.get(e.button())
        return button is not None and button+':'+modifier_key(e.modifiers())==self.mouse_binding('pan')
    def new_tab_state(self,p):
        workspace=setting(self.settings,'workspace')
        return DocumentTab(p,mode=initial_tool(workspace),read_layout=setting(self.settings,'layout'),workspace=workspace)
    def sync_workspace(self):
        for key in DIRECT_ACTIONS:
            if key in self.action_map:self.action_map[key].setEnabled(self.workspace=='edit')
        if hasattr(self,'workspace_buttons'):
            self.workspace_buttons[self.workspace].setChecked(True)
            accent='#426c96' if self.workspace=='view' else '#a06b42'
            tone='#e2e8f2' if self.workspace=='view' else '#eee7df'
            for key,b in self.workspace_buttons.items():
                active=key==self.workspace;edge='top-left-radius:12px;bottom-left-radius:12px;' if key=='view' else 'top-right-radius:12px;bottom-right-radius:12px;'
                b.setIcon(action_icon('view' if key=='view' else 'direct',active));b.setStyleSheet('QPushButton {padding:4px 12px;font-weight:700;'+edge+'background:'+ (accent if active else '#ffffff')+';color:'+ ('white' if active else '#596779')+';border:1px solid '+accent+';}')
            for area in (self.page_scroll,self.read_scroll):
                area.setStyleSheet('QScrollArea {background:'+tone+';border:0;}');area.viewport().setStyleSheet('background:'+tone+';')
            self.navigation_strip.setStyleSheet('QWidget#NavigationStrip, QWidget#WorkspaceSwitch {background:'+tone+';}')
            content=self.read_scroll.widget()
            if content is not None:content.setStyleSheet('QWidget#ReadingContent {background:'+tone+';}')
    def choose_workspace(self,workspace):
        if workspace not in ('view','edit'):return
        if not self.finish_inline():self.sync_workspace();return
        if workspace==self.workspace:self.sync_workspace();return
        # Workspace changes must never change the actual displayed layout.
        self.workspace=workspace;self.sync_workspace();self.set_mode(initial_tool(workspace))
    def open_pdf_default_settings(self):
        if is_dev():return
        if sys.platform=='darwin':
            from mac_pdf_default import request_default,log
            try:
                if getattr(self,'_association_pending',False):
                    self.statusBar().showMessage('Waiting for macOS confirmation...',5000);return
                self._association_pending=True
                serial=getattr(self,'_association_serial',0)+1;self._association_serial=serial
                def completed(error):
                    if self._association_serial==serial and self._association_pending:self.association_result.emit(error)
                request_default(completed)
                QTimer.singleShot(90000,lambda:self._association_timeout(serial))
            except Exception as exc:
                log('Association request failed: '+repr(exc));self.pdf_default_result(str(exc) or type(exc).__name__)
            return
        from windows_pdf_default import installed_root, register_candidate, settings_uri
        root=installed_root()
        try:
            if root:register_candidate(root)
            if QDesktopServices.openUrl(QUrl(settings_uri(bool(root)))):return
        except Exception as exc:
            QMessageBox.warning(self,DISPLAY_NAME,str(exc))
        QDesktopServices.openUrl(QUrl(settings_uri(False)))
    def _association_timeout(self,serial):
        if self._association_pending and self._association_serial==serial:
            self._association_serial+=1
            self._verify_pdf_default(5)
    def _association_failure(self,error):
        from mac_pdf_default import log,log_path
        log('Association not verified: '+error)
        ja=self.ui_language=='ja'
        box=QMessageBox(self);box.setWindowTitle(DISPLAY_NAME);box.setIcon(QMessageBox.Icon.Warning)
        box.setText('既定のPDFアプリへの変更を確認できませんでした。' if ja else 'The default PDF app change could not be verified.')
        box.setInformativeText('FinderでPDFを選択 → 情報を見る（⌘I）→ このアプリケーションで開く → Scarless PDF Editor → すべてを変更。' if ja else 'In Finder, select a PDF, choose Get Info (Cmd+I), select Scarless PDF Editor under Open with, then click Change All.')
        box.setDetailedText(error+'\n\nLog: '+str(log_path()));box.setStandardButtons(QMessageBox.StandardButton.Ok);box.exec()
    def pdf_default_result(self,error):
        if sys.platform!='darwin':
            if error:QMessageBox.warning(self,DISPLAY_NAME,error)
            return
        if error:
            self._association_pending=False;self._association_failure(error);return
        self._verify_pdf_default(0)
    def _verify_pdf_default(self,attempt):
        from mac_pdf_default import is_default,log
        try:
            if is_default():
                self._association_pending=False
                self.settings.remove('association/dont_ask');self.settings.sync()
                QMessageBox.information(self,DISPLAY_NAME,'Scarless PDF Editorを既定のPDFアプリに設定しました。' if self.ui_language=='ja' else 'Scarless PDF Editor is now your default PDF app.')
                return
            error='macOS returned success, but the default PDF app is still different.'
        except Exception as exc:error=repr(exc)
        if attempt<5:
            QTimer.singleShot(500,lambda:self._verify_pdf_default(attempt+1));return
        self._association_pending=False;log(error);self._association_failure(error)
    def offer_pdf_default(self):
        if is_dev():return
        from windows_pdf_default import installed_root, default_executable, should_prompt
        if sys.platform=='darwin':
            from mac_pdf_default import installed_bundle,is_default,log
            try:
                if not installed_bundle() or not self.isVisible() or self.settings.value('association/dont_ask',False,type=bool):return
                if is_default():return
            except Exception as exc:
                # An unavailable lookup is not evidence that we are the default.
                # Offer a user-initiated attempt rather than silently suppressing it.
                log('Default PDF app lookup failed: '+repr(exc))
        else:
            try:
                root=installed_root()
                if not root or not self.isVisible():return
                if not should_prompt(root,default_executable(),self.settings.value('association/dont_ask',False,type=bool)):return
            except Exception:return
        if QApplication.instance().activeModalWidget() or QApplication.instance().activePopupWidget():
            QTimer.singleShot(1500,self.offer_pdf_default);return
        ja=self.ui_language=='ja'
        box=QMessageBox(self);box.setWindowTitle(DISPLAY_NAME);box.setIcon(QMessageBox.Icon.Question)
        box.setText('Scarless PDF Editorを既定のPDFアプリにしますか？' if ja else 'Set Scarless PDF Editor as your default PDF app?')
        box.setInformativeText('Windowsの設定が開きます。PDFの既定のアプリを選択してください。' if ja else 'Windows Settings will open so you can choose the default app for PDF files.')
        if sys.platform=='darwin':box.setInformativeText('macOS may ask you to confirm the change.' if not ja else 'macOSの確認画面が表示される場合があります。')
        yes=box.addButton(('既定に設定' if ja else 'Set as Default') if sys.platform=='darwin' else ('設定を開く' if ja else 'Open Settings'),QMessageBox.ButtonRole.AcceptRole)
        later=box.addButton('後で' if ja else 'Not now',QMessageBox.ButtonRole.RejectRole)
        never=box.addButton('今後は表示しない' if ja else "Don't ask again",QMessageBox.ButtonRole.ActionRole)
        box.setDefaultButton(later);box.setEscapeButton(later);box.exec()
        if box.clickedButton()==yes:self.open_pdf_default_settings()
        elif box.clickedButton()==never:
            self.settings.setValue('association/dont_ask',True);self.settings.sync()
    def check_updates(self):
        if is_dev():return
        controller=getattr(QApplication.instance(),'update_controller',None)
        if controller:controller.check(True)
        else:QDesktopServices.openUrl(QUrl(DOWNLOAD_PAGE))
    def set_update_indicator(self,release,ready=False):
        button=self.update_notice_button
        label=self.tr_ui('Check for updates')
        if release:
            label=self.tr_ui('Update ready on quit' if ready else 'Update available')+' — '+str(release['version'])
            button.setIcon(notification_icon(ready))
        button.setToolTip(label);button.setAccessibleName(label);button.setVisible(bool(release))
        action=self.action_map['updates'];action.setText(label)
        action.setIcon(notification_icon(ready) if release else QIcon())
    def preferences_dialog(self):
        dlg=QDialog(self);dlg.setWindowTitle(self.tr_ui('Preferences'));form=QFormLayout(dlg)
        combos={};old_quality=setting(self.settings,'quality')
        for key,label,options in [('language','Language',[('en','English'),('ja','日本語 (Japanese)')]),('workspace','Default mode',[('view','View'),('edit','Edit')]),('layout','Default page layout',[('continuous','Continuous'),('single','Single page'),('spread','Two pages')]),('quality','Display quality',[('standard','Standard'),('high','High'),('ultra','Ultra')])]:
            c=QComboBox();combos[key]=c
            for value,title in options:c.addItem(self.tr_ui(title),value)
            c.setCurrentIndex(c.findData(setting(self.settings,key)));form.addRow(self.tr_ui(label),c)
        was_auto=self.settings.value('updates/auto_check',True,type=bool)
        updates=QCheckBox(self.tr_ui('Automatically check for updates'));updates.setChecked(was_auto);controller=getattr(QApplication.instance(),'update_controller',None)
        if is_dev():
            updates.setChecked(False);updates.setEnabled(False);updates.setToolTip('Disabled in development builds')
        elif controller and controller.kind=='store':
            updates.setEnabled(False);updates.setToolTip('Managed by Microsoft Store')
        form.addRow(updates)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            self.settings.setValue('updates/auto_check',updates.isChecked())
            for key,c in combos.items():self.settings.setValue('preferences/'+key,c.currentData())
            self.settings.sync()
            if controller:controller.preferences_changed(was_auto)
            if self.pdf and combos['quality'].currentData()!=old_quality:self.render_page(True)
            if combos['language'].currentData()!=self.ui_language:QMessageBox.information(self,APP,'Restart the app to apply the language. / 言語を反映するにはアプリを再起動してください。')
    def shortcut_dialog(self):
        dlg=QDialog(self);dlg.setWindowTitle(self.tr_ui('Controls & Shortcuts'));dlg.resize(780,760);layout=QVBoxLayout(dlg)
        keys=list(self.shortcut_defaults);table=QTableWidget(len(keys),2);table.setHorizontalHeaderLabels([self.tr_ui('Action'),self.tr_ui('Shortcut')]);table.horizontalHeader().setStretchLastSection(True);table.setColumnWidth(0,300);layout.addWidget(table,1);editors={}
        for row,key in enumerate(keys):
            a=self.action_map[key];item=QTableWidgetItem(a.icon(),a.text());item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable);table.setItem(row,0,item);ed=QKeySequenceEdit(a.shortcut());editors[key]=ed;table.setCellWidget(row,1,ed)
        layout.addWidget(QLabel(self.tr_ui('Mouse controls')))
        mouse_rows=[('move_added','move_text','Move added text','追加文字を移動','left drag'),('move_object','objects','Move image / shape / stamp ','画像・図形・スタンプの移動','left drag'),('edit_unit','direct','Edit existing text (Smart select)','既存文字の編集（スマート選択）','click'),('move_unit','move_text','Float / move text unit (Smart select)','文字単位の移動（スマート選択）','left drag'),('move_partial','move_text','Float / move selected text (Smart select)','選択文字の移動（スマート選択）','left drag'),('pan','mouse_middle','Pan page','ページ移動',''),('zoom','mouse_wheel','Zoom','ズーム','wheel'),('horizontal','mouse_wheel','Horizontal scroll','横スクロール','wheel'),('signature_pan','mouse_middle','Signature photo: pan','署名写真：表示位置の移動',''),('signature_rotate','right','Signature photo: rotate','署名写真：回転','')]
        mouse_editors={}
        mouse_scroll=QScrollArea();mouse_scroll.setWidgetResizable(True);mouse_scroll.setMinimumHeight(190);mouse_panel=QWidget();mouse_layout=QVBoxLayout(mouse_panel);mouse_layout.setContentsMargins(3,3,3,3);mouse_scroll.setWidget(mouse_panel);layout.addWidget(mouse_scroll,1)
        guide=QLabel('Left drag: select text. Drag a floating text unit without modifiers.' if self.ui_language=='en' else '左ドラッグで文字選択。浮動選択した文字は修飾キーなしで移動できます。');guide.setWordWrap(True);mouse_layout.addWidget(guide)
        for key,icon_name,en,ja,suffix in mouse_rows:
            h=QHBoxLayout();icon=QLabel();icon.setPixmap(toolbar_icon(icon_name).pixmap(24,24));h.addWidget(icon);label=QLabel(en if self.ui_language=='en' else ja);label.setWordWrap(True);h.addWidget(label,1)
            ed=QComboBox();mouse_editors[key]=ed
            for value in mc.options(key):ed.addItem(gesture_label(value)+(' + '+suffix if suffix else ''),value)
            ed.setCurrentIndex(ed.findData(self.mouse_binding(key)));h.addWidget(ed);mouse_layout.addLayout(h)
        reset=QPushButton(self.tr_ui('Reset all'));reset.clicked.connect(lambda:[ed.setKeySequence(QKeySequence(self.shortcut_defaults[k])) for k,ed in editors.items()]+[ed.setCurrentIndex(ed.findData(mc.DEFAULTS[k])) for k,ed in mouse_editors.items()]);layout.addWidget(reset)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons)
        def apply():
            seen={}
            for key,ed in editors.items():
                seq=ed.keySequence().toString(QKeySequence.SequenceFormat.PortableText)
                if seq and any(seq==old or seq.startswith(old+', ') or old.startswith(seq+', ') for old in seen):
                    QMessageBox.warning(dlg,APP,'Shortcut conflict: '+seq);return
                if seq:seen[seq]=key
            values={k:ed.currentData() for k,ed in mouse_editors.items()}; conflict=mc.conflicts(values)
            if conflict:QMessageBox.warning(dlg,APP,'Mouse shortcut conflict: '+ ' / '.join(conflict));return
            for key,ed in editors.items():
                seq=ed.keySequence().toString(QKeySequence.SequenceFormat.PortableText);self.settings.setValue('shortcuts/'+key,seq)
                for w in Window.instances:
                    a=w.action_map[key];a.setShortcut(QKeySequence(seq));a.setToolTip(a.text()+(' ('+a.shortcut().toString(QKeySequence.SequenceFormat.NativeText)+')' if seq else ''))
            for key,value in values.items():self.settings.setValue('mouse/'+key,value)
            self.settings.sync()
            for w in Window.instances:
                w.settings.sync();w.refresh_mouse_tips()
            dlg.accept()
        buttons.accepted.connect(apply);dlg.exec()
    def refresh_mouse_tips(self):
        g=lambda k:gesture_label(self.mouse_binding(k))
        self.action_map['smart_select'].setToolTip('Smart Select: drag to select; '+g('move_unit')+' + drag moves a text unit; '+g('move_partial')+' + drag moves selected text; '+g('edit_unit')+' + click edits or adds text.')
        self.action_map['text'].setToolTip('Add text; '+g('move_added')+' + left drag moves added text.')
        self.action_map['objects'].setToolTip('Move / resize object; '+g('move_object')+' + left drag on an object.')
    def show_license(self):
        from license_dialog import show_dialog
        show_dialog(self)
    def about(self):
        box=QMessageBox(self); box.setWindowTitle('About '+DISPLAY_NAME); box.setIcon(QMessageBox.Icon.Information)
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(f'<b>{DISPLAY_NAME} {VERSION}</b><br>Developed by Kazuya Ikeda<br>Founding sponsor: Bayspair<br><br>Free and open source (AGPL-3.0-only).<br>{COPYRIGHT}.<br>PDF processing is local. Update checks do not transmit document data.<br>Storage: {"Portable UserData" if self.portable is not None else "OS application data"}<br><br><a href="{WEBSITE}">Bayspair.com</a><br><a href="{DOWNLOAD_PAGE}">Downloads / corresponding source / updates</a>')
        box.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        box.exec()
    def act(self,key,label,fn,shortcut=None):
        a=QAction(self.tr_ui(label),self); a.triggered.connect(lambda checked=False:self.safe(fn)); self.action_map[key]=a
        if shortcut:
            self.shortcut_defaults[key]=shortcut; a.setShortcut(QKeySequence(self.settings.value('shortcuts/'+key,shortcut)))
        return a
    def setup_actions(self):
        groups=[('File',[('new','New',self.new,'Ctrl+N'),('open','Open',self.open,'Ctrl+O'),('save','Save',self.save,'Ctrl+S'),('saveas','Save as',lambda:self.save(True),'Ctrl+Shift+S'),('secure_export','Confidential export...',self.confidential_export,None),('close','Close tab',self.close_pdf,'Ctrl+W'),('next_tab','Next tab',lambda:self.cycle_tab(1),'Ctrl+Tab'),('previous_tab','Previous tab',lambda:self.cycle_tab(-1),'Ctrl+Shift+Tab')]),('Edit',[('undo','Undo',lambda:self.history(False),'Ctrl+Z'),('redo','Redo',lambda:self.history(True),'Ctrl+Shift+Z'),('view','Read / select (no editing)',lambda:self.set_mode('view'),None),('escape','Cancel / Smart select',self.escape_mode,'Esc'),('smart_select','Smart select',lambda:self.set_mode('smart_select'),None),('select','Text select',lambda:self.set_mode('select'),None),('rect_select','Area select',lambda:self.set_mode('rect_select'),None),('copy','Copy selected text',self.copy_text,'Ctrl+C'),('smart_copy','Smart copy preview',self.smart_copy_preview,'Ctrl+Shift+C'),('figure_copy','Smart Figure Copy (preview)',lambda:self.set_mode('figure_copy'),None),('direct','Direct edit',lambda:self.set_mode('direct'),None),('edit_selection','Edit selected text',self.edit_selection,None),('advanced_edit','Advanced text edit...',self.edit_selection_advanced,None),('text','Add text',lambda:self.set_mode('text'),None),('move_text','Move / align text',lambda:self.set_mode('move_text'),None),('replace','Replace text',lambda:self.set_mode('replace'),None),('image','Image',lambda:self.set_mode('image'),None),('stamp','Saved stamps',lambda:self.set_mode('stamp'),None),('signature','Handwriting / Sign',self.handwriting_sign,None),('register','Register stamp',self.register_stamp,None),('register_signature','Register signature',self.register_signature,None),('photo_signature','Photo to vector signature…',self.photo_signature,None),('objects','Move / resize object',lambda:self.set_mode('objects'),None),('templates','Image templates',self.manage_templates,None),('delete_object','Delete selected image',self.remove_selected_image,None),('redact','Remove underlying content',lambda:self.set_mode('redact'),None),('black_mask','Black mask (reversible)',lambda:self.set_mode('black_mask'),None),('highlight','Highlight',lambda:self.mark_action('highlight'),None),('underline','Underline',lambda:self.mark_action('underline'),None),('strikeout','Strikeout',lambda:self.mark_action('strikeout'),None),('double_strikeout','Double strikeout',lambda:self.mark_action('double_strikeout'),None),('squiggly','Squiggly',lambda:self.mark_action('squiggly'),None),('circle','Circle selected text',lambda:self.mark_action('circle'),None),('checkmark','Check mark',lambda:self.set_mode('checkmark'),None),('xmark','X mark',lambda:self.set_mode('xmark'),None),('erase','Erase annotation',lambda:self.set_mode('erase'),None),('manage_annotations','Manage annotations',self.manage_annotations,None),('rectangle','Rectangle outline (legacy)',lambda:self.set_mode('rectangle'),None),('shape_rect','Rectangle shape',lambda:self.set_mode('shape_rect'),None),('shape_ellipse','Ellipse shape',lambda:self.set_mode('shape_ellipse'),None),('note','Comment',lambda:self.set_mode('note'),None),('forms','Fill form',self.forms,None)]),('Pages',[('insert','Insert PDF',self.insert,None),('blank','Blank page',self.blank,None),('extract','Extract pages',self.extract,None),('delete','Delete pages',self.delete,None),('up','Move up',lambda:self.move_page(-1),None),('down','Move down',lambda:self.move_page(1),None),('left','Rotate left',lambda:self.rotate(-90),None),('right','Rotate right',lambda:self.rotate(90),None),('crop','Crop',lambda:self.set_mode('crop'),None),('numbers','Page numbers',self.numbers,None),('split','Split all pages',self.split,None)]),('Tools',[('find','Find text',self.find_text,'Ctrl+F'),('ocr','OCR / searchable PDF...',self.ocr_page,None),('ocr_packs','Manage OCR language packs...',self.ocr_packs,None),('compare','Compare PDFs',self.compare,None),('compress','Batch compress',self.compress,None),('export','Export page as PNG',self.export,None),('fonts','Manage fonts',self.manage_fonts,None)])]
        for name,entries in groups:
            menu=self.menuBar().addMenu(self.tr_ui(name))
            for key,label,fn,shortcut in entries: menu.addAction(self.act(key,label,fn,shortcut))
        filemenu=self.menuBar().actions()[0].menu();filemenu.addSeparator();filemenu.addAction(self.act('preferences','Preferences',self.preferences_dialog));filemenu.addAction(self.act('controls','Controls & Shortcuts',self.shortcut_dialog,'F1'));
        helpmenu=self.menuBar().addMenu(self.tr_ui('Help'));
        if not is_dev() and sys.platform in ('win32','darwin'):helpmenu.addAction(self.act('default_app','Set default PDF app',self.open_pdf_default_settings))
        helpmenu.addAction(self.act('about','About',self.about)); helpmenu.addAction(self.act('license','Open Source & Licenses',self.show_license)); helpmenu.addAction(self.act('website','Bayspair website',lambda:QDesktopServices.openUrl(QUrl(WEBSITE)))); 
        update_action=self.act('updates','Check for updates',self.check_updates);update_action.setEnabled(not is_dev())
        if not is_dev():helpmenu.addAction(update_action)
        helpmenu.addAction(self.act('downloads','Downloads / source code',lambda:QDesktopServices.openUrl(QUrl(DOWNLOAD_PAGE))))
        if not is_dev():helpmenu.addAction(self.act('version_source','Source code for this version',lambda:QDesktopServices.openUrl(QUrl(SOURCE_URL))))
        helpmenu.addAction(self.act('project_site','Scarless Editing website',lambda:QDesktopServices.openUrl(QUrl(PROJECT_SITE))))
        bar=QToolBar('Main',self); bar.setObjectName('MainToolbar'); bar.setMovable(False); bar.setFloatable(False)
        bar.setAllowedAreas(Qt.ToolBarArea.TopToolBarArea); bar.setIconSize(QSize(20,20)); bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly); bar.setFixedHeight(32); bar.setMinimumWidth(0);bar.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed); self.main_toolbar=bar
        logo=BrandLogo(self); self.brand_logo=logo; logo.setObjectName('BayspairBrand'); logo.setStyleSheet('background:white;'); logo.setFixedSize(78,64); logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pm=QPixmap(str(TOOLBAR_ASSETS/'bayspair_logo.png')).scaled(120,100,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation); pm.setDevicePixelRatio(2.0); logo.setPixmap(pm); logo.setToolTip('Open bayspair.com'); logo.setAccessibleName('Open Bayspair website'); logo.setCursor(Qt.CursorShape.PointingHandCursor); logo.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        for key in TOOLBAR_ITEMS:
            if key=='|': bar.addSeparator(); continue
            a=self.action_map[key]; a.setIcon(toolbar_icon(key)); shortcut=a.shortcut().toString(QKeySequence.SequenceFormat.NativeText); a.setToolTip(a.text()+(f' ({shortcut})' if shortcut else '')); a.setStatusTip(a.text()); bar.addAction(a)
            button=bar.widgetForAction(a)
            configure_icon_button(button,a.text(),20)
        self.refresh_mouse_tips()
        for k in ['view','smart_select','select','rect_select','figure_copy','direct','text','move_text','replace','image','stamp','signature','objects','redact','black_mask','highlight','underline','strikeout','double_strikeout','squiggly','rectangle','shape_rect','shape_ellipse','note','crop','erase','circle','checkmark','xmark']: self.action_map[k].setCheckable(True)
    def label(self,text,style=''):
        l=QLabel(self.tr_ui(text)); l.setWordWrap(True); l.setObjectName(style); return l
    def btn(self,text,fn):
        b=action_button(self.tr_ui(text),icon_key(text)); b.clicked.connect(lambda:self.safe(fn)); return b
    def setup_ui(self):
        root=QWidget(); root_layout=QVBoxLayout(root);root_layout.setContentsMargins(0,0,0,0);root_layout.setSpacing(0);self.setCentralWidget(root)
        self.tabs=DetachableTabs();self.tabs.setObjectName('DocumentTabs');self.tabs.setFixedHeight(28);self.tabs.detach_requested.connect(self.detach_tab);self.tabs.reorder_requested.connect(self.reorder_tabs);self.tabs.currentChanged.connect(self.switch_tab);self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tab_strip=QWidget();self.tab_strip.setFixedHeight(28);self.tab_strip.setStyleSheet('background:white;');tabrow=QHBoxLayout(self.tab_strip);tabrow.setContentsMargins(2,0,2,0);tabrow.setSpacing(3)
        self.menu_button=QToolButton();self.menu_button.setText('☰');self.menu_button.setToolTip('Application menu');self.menu_button.setFixedSize(28,26);self.menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup);self.compact_menu=QMenu(self.menu_button)
        for action in self.menuBar().actions():self.compact_menu.addAction(action)
        self.menu_button.setMenu(self.compact_menu);tabrow.addWidget(self.menu_button);tabrow.addWidget(self.tabs,1)
        self.all_tabs_button=QToolButton();self.all_tabs_button.setText('▾');self.all_tabs_button.setToolTip('All open documents');self.all_tabs_button.setFixedSize(26,26);self.all_tabs_menu=QMenu(self.all_tabs_button);self.all_tabs_menu.aboutToShow.connect(self.populate_tabs_menu);self.all_tabs_button.setMenu(self.all_tabs_menu);self.all_tabs_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup);tabrow.addWidget(self.all_tabs_button);self.all_tabs_button.setEnabled(False)
        if sys.platform!='darwin':
            for action in self.action_map.values():self.addAction(action)
            self.menuBar().hide()

        split=QSplitter();root_layout.addWidget(split,1)
        left=QWidget(); ll=QVBoxLayout(left); ll.setContentsMargins(9,12,9,9); ll.addWidget(self.label('PAGES','section')); self.pages=Pages(); self.pages.currentRowChanged.connect(self.goto); self.pages.reordered.connect(lambda order:self.safe(lambda:self.reorder(order))); ll.addWidget(self.pages,1)
        self.page_tools=QToolBar('Page operations',left);self.page_tools.setObjectName('PageTools');self.page_tools.setMovable(False);self.page_tools.setFloatable(False);self.page_tools.setIconSize(QSize(18,18));self.page_tools.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly);self.page_tools.setFixedHeight(29);self.page_tools.setMinimumWidth(0);self.page_tools.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed)
        for key in PAGE_TOOLBAR_ITEMS:
            action=self.action_map[key];action.setIcon(toolbar_icon(key));action.setToolTip(action.text());action.setStatusTip(action.text());self.page_tools.addAction(action)
            button=self.page_tools.widgetForAction(action)
            configure_icon_button(button,action.text(),18)
        ll.addWidget(self.page_tools)
        split.addWidget(left);self.left_panel=left
        center=QWidget(); cl=QVBoxLayout(center); cl.setContentsMargins(0,0,0,0); cl.setSpacing(0); self.page_scroll=QScrollArea(); self.page_scroll.setAlignment(Qt.AlignmentFlag.AlignCenter); self.canvas=Canvas(); self.canvas.selected.connect(lambda r:self.safe(lambda:self.apply_region(r))); self.canvas.text_selected.connect(lambda:self.safe(self.selection_changed)); self.canvas.edit_requested.connect(lambda:self.safe(self.edit_selection)); self.canvas.add_requested.connect(lambda pt:self.safe(lambda:self.start_add(pt))); self.canvas.menu_requested.connect(self.selection_menu); self.canvas.annotation_clicked.connect(lambda pt:self.safe(lambda:self.erase_at(self.index,pt))); self.canvas.check_clicked.connect(lambda pt:self.safe(lambda:self.add_check(pt))); self.canvas.mark_moved.connect(lambda x,d:self.safe(lambda:self.move_mark(x,d)));self.canvas.mark_deleted.connect(lambda x:self.safe(lambda:self.erase_at(self.index,xref=x)));self.canvas.mark_selected.connect(self.update_properties_visibility); self.canvas.object_moved.connect(lambda k,r:self.safe(lambda:self.move_image(k,r))); self.canvas.object_deleted.connect(lambda k:self.safe(lambda:self.remove_selected_image(k))); self.canvas.object_selected.connect(self.image_selected); self.canvas.text_moved.connect(lambda run,delta:self.safe(lambda:self.move_text_run(run,delta))); self.canvas.text_deleted.connect(lambda:self.safe(self.delete_selected_text)); self.page_scroll.setWidget(self.canvas); self.pan_state=None; cl.addWidget(self.page_scroll,1)
        self.read_scroll=QScrollArea();self.read_scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter|Qt.AlignmentFlag.AlignTop);self.read_scroll.hide();cl.addWidget(self.read_scroll,1)
        self.zoom_timer=QTimer(self);self.zoom_timer.setSingleShot(True);self.zoom_timer.timeout.connect(self.finish_zoom_raster);self.read_timer=QTimer(self);self.read_timer.setSingleShot(True);self.read_timer.timeout.connect(self.load_read_visible);self.read_scroll.verticalScrollBar().valueChanged.connect(lambda _:self.read_timer.start(35) if not self.read_building else None)
        self.navigation_strip=QWidget();self.navigation_strip.setObjectName('NavigationStrip');nav=QHBoxLayout(self.navigation_strip); nav.setContentsMargins(10,7,10,7); nav.addWidget(self.btn('Previous',lambda:self.step(-1))); self.page_no=QSpinBox(); self.page_no.setRange(1,1); self.page_no.valueChanged.connect(lambda v:self.select_page(v-1)); nav.addWidget(self.page_no); self.total=QLabel('/ 0'); nav.addWidget(self.total); nav.addWidget(self.btn('Next',lambda:self.step(1))); nav.addStretch(1)
        self.workspace_buttons={};self.workspace_switch=QWidget();self.workspace_switch.setObjectName('WorkspaceSwitch');self.workspace_group=QButtonGroup(self);self.workspace_group.setExclusive(True);ws=QHBoxLayout(self.workspace_switch);ws.setContentsMargins(0,0,0,0);ws.setSpacing(0)
        for key,title in [('view','View'),('edit','Edit')]:
            b=action_button(self.tr_ui(title),icon_key(title));b.setCheckable(True);self.workspace_group.addButton(b);self.workspace_buttons[key]=b;ws.addWidget(b);b.clicked.connect(lambda checked=False,k=key:self.safe(lambda:self.choose_workspace(k)))
        nav.addWidget(self.workspace_switch);nav.addWidget(self.btn('Customize',self.shortcut_dialog));nav.addStretch(1)
        self.layout_buttons={};self.layout_group=QButtonGroup(self);self.layout_group.setExclusive(True)
        layout_strip=QWidget();layout_strip.setObjectName('ReadingLayout');layout_row=QHBoxLayout(layout_strip);layout_row.setContentsMargins(0,0,0,0);layout_row.setSpacing(1)
        for key,label in READING_LAYOUT_ITEMS:
            button=QToolButton(layout_strip);button.setIcon(toolbar_icon('layout_'+key));button.setCheckable(True);button.setFixedSize(30,30);configure_icon_button(button,label,20);button.setToolTip(self.tr_ui(label));button.clicked.connect(lambda checked=False,k=key:self.request_read_layout(k));self.layout_group.addButton(button);self.layout_buttons[key]=button;layout_row.addWidget(button)
        self.layout_buttons['single'].setChecked(True);nav.addWidget(layout_strip); nav.addWidget(self.btn('-',lambda:self.zoom(.8))); self.zoom_label=QLabel('100%'); nav.addWidget(self.zoom_label); nav.addWidget(self.btn('+',lambda:self.zoom(1.25))); nav.addWidget(self.btn('Fit',self.fit_page)); cl.addWidget(self.navigation_strip); split.addWidget(center)
        # Context ribbon: controls remain single instances so active drafts and
        # font settings survive mode changes. Groups are visible only as needed.
        ribbon=QWidget(); ribbon.setObjectName('ContextRibbon'); ribbon.setStyleSheet('QWidget#ContextRibbon {background:white;}')
        self.properties_content=ribbon; self.ribbon_groups={}; self.property_rows=[]
        rl=QHBoxLayout(ribbon); rl.setContentsMargins(0,0,0,0); rl.setSpacing(5)
        def group(key,title):
            w=QWidget();w.setObjectName("RibbonGroup");w.setToolTip(title);w.setSizePolicy(QSizePolicy.Policy.Minimum,QSizePolicy.Policy.Preferred);row=QHBoxLayout(w);row.setContentsMargins(1,0,1,0);row.setSpacing(3);rl.addWidget(w);self.ribbon_groups[key]=w;return row
        self.mode_title=self.label('Select / View','section'); self.help=self.label('','muted')
        self.mode_title.hide();self.help.hide() # help is shown in the status bar
        r=group('copy','SMART COPY');self.copy_mode_label=QLabel(self.tr_ui('Mode'));self.copy_mode_label.setStyleSheet('font-size:13px;font-weight:700;color:#426c96;background:transparent;padding:0 4px;');r.addWidget(self.copy_mode_label)
        # Keep the existing model API for Smart Copy dialogs and saved preferences.
        # Only the icon strip is visible; there is no duplicate dropdown.
        self.copy_mode=QComboBox(self.ribbon_groups['copy']);self.copy_mode.hide()
        self.copy_mode_buttons={};self.copy_mode_group=QButtonGroup(self);self.copy_mode_group.setExclusive(True)
        for i,(key,label) in enumerate(COPY_MODES):
            self.copy_mode.addItem(label,key)
            button=QToolButton();button.setFixedSize(27,27);button.setStyleSheet('QToolButton {padding:2px;}');button.setIcon(copy_mode_icon(key));configure_icon_button(button,label,20);button.setToolTip(label);button.setCheckable(True);self.copy_mode_group.addButton(button,i);self.copy_mode_buttons[key]=button;r.addWidget(button)
            button.clicked.connect(lambda checked=False,n=i:self.copy_mode.setCurrentIndex(n))
        self.copy_mode.currentIndexChanged.connect(self.sync_copy_mode_buttons)
        self.copy_mode.setCurrentIndex(max(0,self.copy_mode.findData(self.settings.value('copy_mode','english_auto'))));self.sync_copy_mode_buttons(self.copy_mode.currentIndex());self.copy_mode_label.setBuddy(self.copy_mode_buttons['original'])
        self.smart_copy_button=self.btn('Smart Copy',self.smart_copy_preview);self.smart_figure_button=self.btn('Smart Figure Copy',lambda:self.set_mode('figure_copy'))
        for button in (self.smart_copy_button,self.smart_figure_button):
            button.setStyleSheet('QPushButton {color:#526074;}');r.addWidget(button)
        r=group('figure','FIGURE COPY');r.addWidget(QLabel(self.tr_ui('Drag a rectangle around a figure')));r.addWidget(self.btn('Cancel',self.escape_mode))
        r=group('text','TEXT FORMAT');self.inline_font=self.btn('Font: automatic',self.choose_inline_font);self.inline_font.setProperty('fullLabel','Font: automatic');self.inline_font.setFixedWidth(190);r.addWidget(self.inline_font)
        self.font_size_spin=QDoubleSpinBox();self.font_size_spin.setRange(1,200);self.font_size_spin.setDecimals(2);self.font_size_spin.setValue(11);self.font_size_spin.setSuffix(' pt');r.addWidget(self.font_size_spin);self.font_size_spin.valueChanged.connect(self.update_inline_style)
        self.color_button=self.btn('Text color',self.choose_color);r.addWidget(self.color_button)
        self.text_background=None;self.text_background_opacity=1.0;self.text_background_min_size=(0.,0.);self.text_bg_button=self.btn('Background: none',self.choose_text_background);r.addWidget(self.text_bg_button)
        self.inline_font_label=self.label('','muted');self.inline_font_label.hide();r.addWidget(self.inline_font_label)
        r=group('draft','EDIT');self.inline_cover=QCheckBox('White cover');self.inline_cover.setToolTip('Visual mask only; not secure redaction.');self.inline_cover.toggled.connect(lambda:self.safe(self.prepare_inline_background));r.addWidget(self.inline_cover)
        self.inline_buttons=QWidget();editrow=QHBoxLayout(self.inline_buttons);editrow.setContentsMargins(0,0,0,0);editrow.addWidget(self.btn('Apply',self.commit_inline));editrow.addWidget(self.btn('Cancel',self.cancel_inline));r.addWidget(self.inline_buttons)
        r=group('legacy','TEXT / COMMENT');self.text=QPlainTextEdit();self.text.setPlaceholderText('Enter text here...');self.text.setFixedSize(200,26);r.addWidget(self.text)
        r=group('align','ALIGN TO PAGE')
        for label,mode in [('Left','left'),('Center','center'),('Right','right')]:r.addWidget(self.btn(label,lambda m=mode:self.align_selected(m)))
        self.delete_text_button=self.btn('Delete text',self.delete_selected_text);r.addWidget(self.delete_text_button)
        self.align_margin=QDoubleSpinBox();self.align_margin.setRange(0,100);self.align_margin.setValue(15);self.align_margin.setSuffix(' mm');self.align_margin.setToolTip('Page margin');r.addWidget(self.align_margin)
        r=group('mark','ANNOTATION');self.mark_button=self.btn('Markup color',self.choose_mark_color);r.addWidget(self.mark_button);r.addWidget(QLabel('Opacity'));self.opacity=QSpinBox();self.opacity.setRange(5,100);self.opacity.setValue(100);self.opacity.setSuffix('%');r.addWidget(self.opacity);r.addWidget(QLabel('Width'));self.line_width=QDoubleSpinBox();self.line_width.setRange(.3,8);self.line_width.setValue(1);self.line_width.setSuffix(' pt');r.addWidget(self.line_width)
        r=group('check','CHECK SIZE');self.check_size=QDoubleSpinBox();self.check_size.setRange(2,30);self.check_size.setValue(5);self.check_size.setSuffix(' mm');r.addWidget(self.check_size)
        r=group('annotations','ANNOTATIONS');r.addWidget(self.btn('Erase',lambda:self.set_mode('erase')));r.addWidget(self.btn('Manage',self.manage_annotations))
        r=group('templates','IMAGE / STAMP');r.addWidget(self.btn('Register',self.register_stamp));r.addWidget(self.btn('Stamps',lambda:self.manage_templates()));self.stamp_opacity=QSpinBox();self.stamp_opacity.setRange(0,100);self.stamp_opacity.setSuffix('%');self.stamp_opacity.setValue(int(self.settings.value('stamp/opacity',80)));self.stamp_opacity.valueChanged.connect(lambda v:self.settings.setValue('stamp/opacity',v));r.addWidget(QLabel('Opacity'));r.addWidget(self.stamp_opacity);self.stamp_white=QCheckBox('Remove white');self.stamp_white.setChecked(self.settings.value('stamp/remove_white',False,type=bool));self.stamp_white.toggled.connect(lambda v:self.settings.setValue('stamp/remove_white',v));r.addWidget(self.stamp_white);r=group('signatures','HANDWRITING / SIGN');r.addWidget(self.btn('Handwriting / Sign',self.handwriting_sign));r.addWidget(self.btn('Manage signatures',lambda:self.manage_templates(kind='signature')))
        r=group('object_hint','OBJECT');r.addWidget(QLabel('Select an object to move or resize'));r=group('object','SELECTED IMAGE');self.object_info=self.label('No object selected','muted');r.addWidget(self.object_info);self.save_signature_button=self.btn('Save as signature…',self.save_selected_signature);self.save_signature_button.setEnabled(False);r.addWidget(self.save_signature_button);r.addWidget(self.btn('Size / position',self.image_geometry));self.object_opacity_button=self.btn('Opacity…',self.adjust_stamp_opacity);r.addWidget(self.object_opacity_button);r.addWidget(self.btn('Delete',self.remove_selected_image))
        r=group('shape','SHAPE STYLE');self.shape_fill=(1,1,1);self.shape_stroke=None;self.shape_width=1.;self.shape_opacity=1.;self.shape_style_button=self.btn('Fill / outline...',self.choose_shape_style);r.addWidget(self.shape_style_button)
        r=group('mask','CONFIDENTIAL EXPORT');r.addWidget(self.btn('Erase mask',lambda:self.set_mode('erase')));r.addWidget(self.btn('Export secure copy...',self.confidential_export));r.addWidget(QLabel('Reversible until export'))
        rl.addStretch(1)
        sc=QScrollArea();sc.setObjectName('RibbonScroll');sc.viewport().setObjectName('RibbonViewport');sc.viewport().setStyleSheet('background:white;');sc.setStyleSheet('QScrollArea#RibbonScroll {background:white;border:0;}');sc.setWidgetResizable(True);sc.setWidget(ribbon);sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);sc.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);sc.setFixedHeight(32);sc.setMinimumWidth(0);sc.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Fixed);self.properties_scroll=sc;self.ribbon_scroll=sc
        header=QWidget();header.setObjectName('CompactHeader');header.setFixedHeight(64);hl=QHBoxLayout(header);hl.setContentsMargins(0,0,0,0);hl.setSpacing(2);hl.addWidget(self.brand_logo)
        controls=QWidget();controls.setStyleSheet('QWidget#HeaderControls {background:white;}');controls.setObjectName('HeaderControls');controls.setMinimumWidth(0);vl=QVBoxLayout(controls);vl.setContentsMargins(0,0,0,0);vl.setSpacing(0)
        top=QWidget();top.setStyleSheet('background:white;');top.setFixedHeight(32);tl=QHBoxLayout(top);tl.setContentsMargins(0,0,2,0);tl.setSpacing(2);tl.addWidget(self.main_toolbar,1)
        self.update_notice_button=QToolButton(top);self.update_notice_button.setObjectName('UpdateNoticeButton');self.update_notice_button.setFixedSize(30,30);self.update_notice_button.setStyleSheet('QToolButton {padding:2px;}');configure_icon_button(self.update_notice_button,self.tr_ui('Check for updates'),24);self.update_notice_button.clicked.connect(self.check_updates);tl.addWidget(self.update_notice_button,0,Qt.AlignmentFlag.AlignVCenter);self.update_notice_button.hide();vl.addWidget(top)
        lower=QWidget();lower.setObjectName('HeaderLower');lower.setStyleSheet('QWidget#HeaderLower {background:white;}');lo=QHBoxLayout(lower);lo.setContentsMargins(1,0,2,0);lo.setSpacing(3)
        self.sidebar_toggle=QToolButton();self.sidebar_toggle.setIcon(toolbar_icon('sidebar'));configure_icon_button(self.sidebar_toggle,'Show / hide page panel',19);self.sidebar_toggle.setFixedSize(27,27);self.sidebar_toggle.setStyleSheet("QToolButton {padding:2px;}");self.sidebar_toggle.setCheckable(True);self.sidebar_toggle.setChecked(True);self.sidebar_toggle.setToolTip('Show / hide page panel');self.sidebar_toggle.toggled.connect(self.toggle_sidebar);lo.addWidget(self.sidebar_toggle)
        self.ribbon_back=QToolButton();self.ribbon_back.setText('‹');self.ribbon_back.setFixedSize(18,26);self.ribbon_back.setStyleSheet("QToolButton {padding:0px;}");self.ribbon_back.clicked.connect(lambda:self.scroll_ribbon(-150));lo.addWidget(self.ribbon_back)
        lo.addWidget(sc,1);self.ribbon_next=QToolButton();self.ribbon_next.setText('›');self.ribbon_next.setFixedSize(18,26);self.ribbon_next.setStyleSheet("QToolButton {padding:0px;}");self.ribbon_next.clicked.connect(lambda:self.scroll_ribbon(150));lo.addWidget(self.ribbon_next)
        sc.horizontalScrollBar().rangeChanged.connect(lambda a,b:self.update_ribbon_arrows());sc.horizontalScrollBar().valueChanged.connect(lambda v:self.update_ribbon_arrows())
        vl.addWidget(lower);hl.addWidget(controls,1);root_layout.insertWidget(0,self.tab_strip);root_layout.insertWidget(1,header);self.header=header;divider=QFrame();divider.setObjectName("HeaderDivider");divider.setFixedHeight(1);root_layout.insertWidget(2,divider);self.header_divider=divider;self.refresh_color_indicators();self.update_ribbon_arrows()
        split.setSizes([220,1060]);split.setStretchFactor(1,1);self.splitter=split
        self.resize_timer=QTimer(self);self.resize_timer.setSingleShot(True);self.resize_timer.timeout.connect(self.refit_current);split.splitterMoved.connect(lambda *_:self.resize_timer.start(160));self.statusBar().showMessage('Ready')
    def sync_copy_mode_buttons(self,index):
        if index<0:return
        key=self.copy_mode.itemData(index);self.copy_mode_buttons[key].setChecked(True);self.settings.setValue('copy_mode',key)
        path=self.copy_mode_document_key()
        if path:self.settings.setValue(path,key)
    def copy_mode_document_key(self):
        import hashlib
        pdf=getattr(self,'pdf',None);path=getattr(pdf,'path',None)
        return 'copy_mode_documents/'+hashlib.sha256(str(path.resolve()).encode('utf-8')).hexdigest() if path else None
    def restore_document_copy_mode(self):
        path=self.copy_mode_document_key()
        key=self.settings.value(path,'english_auto') if path else 'english_auto'
        i=self.copy_mode.findData(key)
        self.copy_mode.setCurrentIndex(i if i>=0 else self.copy_mode.findData('english_auto'))
    def refresh_color_indicators(self):
        if not hasattr(self,'shape_fill'):return
        colors={key:(self.tool_mark_colors[key],) for key in (*MARKUPS,'checkmark','xmark')}
        colors.update(text=(self.color,),direct=(self.color,),black_mask=((0,0,0),))
        shape=tuple(c for c in (self.shape_fill,self.shape_stroke) if c is not None)
        colors.update(shape_rect=shape,shape_ellipse=shape)
        previous=getattr(self,'_toolbar_colors',{})
        for key,swatches in colors.items():
            if previous.get(key)!=swatches:self.action_map[key].setIcon(color_indicator_icon(key,swatches) if swatches else toolbar_icon(key))
        self._toolbar_colors=colors
        if self.mode in self.tool_mark_colors:
            self.mark_button.setText(QColor.fromRgbF(*self.tool_mark_colors[self.mode]).name())
    def toggle_sidebar(self,visible):
        self.left_panel.setVisible(visible)
        if visible and self.splitter.sizes()[0]<80:self.splitter.setSizes([200,max(400,self.width()-200)])
        if hasattr(self,'resize_timer'):self.resize_timer.start(120)
    def scroll_ribbon(self,amount):
        b=self.ribbon_scroll.horizontalScrollBar();b.setValue(b.value()+amount)
    def update_ribbon_arrows(self):
        if not hasattr(self,'ribbon_next'):return
        b=self.ribbon_scroll.horizontalScrollBar();overflow=b.maximum()>0
        self.ribbon_back.setVisible(overflow);self.ribbon_next.setVisible(overflow);self.ribbon_back.setEnabled(b.value()>0);self.ribbon_next.setEnabled(b.value()<b.maximum())
    def adapt_properties(self):
        self.update_font_button();self.update_ribbon_arrows()
    def update_font_button(self):
        full=self.inline_font.property('fullLabel') or self.inline_font.text();self.inline_font.setToolTip(full)
        self.inline_font.setText(self.inline_font.fontMetrics().elidedText(full,Qt.TextElideMode.ElideRight,145))
    def set_font_button(self,label):
        self.inline_font.setProperty('fullLabel',label);self.update_font_button()
    def refit_current(self):
        if not self.pdf or not self.fit or self.inline or self._object_view_depth:return
        if self.multi_read():self.render_page(True);return
        selection={item[:2] for item in self.canvas.selection};key=self.canvas.object_key;moving=self.canvas.smart_move;mark=self.canvas.mark_xref
        self.render_page();self.restore_selection(selection,key);self.canvas.smart_move=moving;self.canvas.mark_xref=mark;self.canvas.update();self.update_properties_visibility()
    def restore_selection(self,selection,key):
        if self.multi_read():return
        self.canvas.selection=[item for item in self.canvas.items if item[:2] in selection]
        if key and any(k==key for k,r,n in self.canvas.objects):self.canvas.object_key=key;self.image_selected(key)
        self.canvas.update()
    def resizeEvent(self,e):
        super().resizeEvent(e)
        if hasattr(self,'resize_timer'): self.resize_timer.start(160)
    def safe(self,fn):
        try:
            if self.inline and getattr(fn,'__name__','') not in ('commit_inline','cancel_inline','choose_color','choose_text_background','choose_inline_font','copy_text','save','fit_page','prepare_inline_background','escape_mode','switch_tab','close_tab','close_pdf','discard_ok','open','new'):
                if not self.finish_inline():
                    for k,a in self.action_map.items():
                        if a.isCheckable():a.setChecked(k==self.mode)
                    return None
            return fn()
        except Exception as e: QMessageBox.warning(self,APP,str(e))
    def need(self):
        if not self.pdf: raise ValueError('Open a PDF first.')
        return self.pdf
    def show_empty(self):
        self.clear_read();self.page_scroll.show();self.read_scroll.hide()
        self.canvas.selection=[]; self.canvas.items=[]; self.canvas.runs=[]; self.canvas.objects=[];self.canvas.added_groups=[];self.canvas.added_key=None;self.canvas.added_drag=None; self.canvas.object_key=None; self.canvas.page=None; self.canvas.drag=None; self.layer_cache.clear(); self.canvas.setPixmap(QPixmap()); self.canvas.setText(self.tr_ui('Open or drop a PDF here')); self.canvas.setStyleSheet('background:transparent;color:#858e9c;font-size:25px;font-weight:700;'); self.canvas.setCursor(Qt.CursorShape.PointingHandCursor); self.canvas.setFixedSize(540,100); self.pages.clear(); self.total.setText('/ 0'); self.image_selected(None); self.setWindowTitle(DISPLAY_NAME)
    def discard_ok(self):
        if not self.finish_inline():return False
        if not self.pdf or not self.pdf.dirty:return True
        q=QMessageBox.question(self,APP,f'Save changes to {self.pdf.path.name if self.pdf.path else "Untitled"}?',QMessageBox.StandardButton.Save|QMessageBox.StandardButton.Discard|QMessageBox.StandardButton.Cancel)
        if q==QMessageBox.StandardButton.Save: return bool(self.save())
        return q==QMessageBox.StandardButton.Discard
    def capture_tab(self):
        if not 0<=self.active_tab<len(self.documents):return
        t=self.documents[self.active_tab];t.index=self.index;t.scale=self.scale;t.fit=self.fit;t.mode=self.mode;t.layer_cache=self.layer_cache;t.read_layout=self.read_layout;t.workspace=self.workspace
        t.selection=set() if self.multi_read() else {item[:2] for item in self.canvas.selection};t.object_key=None if self.multi_read() else self.canvas.object_key
        scr=self.read_scroll if self.multi_read() else self.page_scroll;t.scroll=(scr.horizontalScrollBar().value(),scr.verticalScrollBar().value());t.pages=tuple(self.pages.row(i) for i in self.pages.selectedItems())
    def reset_tabbar(self):
        self.tabs.blockSignals(True);self.tabs.hover_tab=-1;self.tabs.current=-1
        while self.tabs.count():self.tabs.removeTab(0)
        for t in self.documents:
            i=self.tabs.addTab(short_tab(t.label));self.tabs.set_document_label(i,t.label)
        self.tabs.setCurrentIndex(self.active_tab);self.tabs.blockSignals(False);self.tabs.setVisible(True);self.all_tabs_button.setEnabled(bool(self.documents))
    def populate_tabs_menu(self):
        self.all_tabs_menu.clear()
        for i,t in enumerate(self.documents):
            action=self.all_tabs_menu.addAction(t.label);action.setCheckable(True);action.setChecked(i==self.active_tab);action.triggered.connect(lambda checked=False,i=i:self.tabs.setCurrentIndex(i))
    def reorder_tabs(self,source,target):
        if not (0<=source<len(self.documents) and 0<=target<len(self.documents)) or not self.finish_inline():return
        self.capture_tab();active=self.documents[self.active_tab];self.documents.insert(target,self.documents.pop(source));self.active_tab=self.documents.index(active);self.reset_tabbar()
    def activate_tab(self,i):
        self._pending_handwriting=None;self.clear_read();self.active_tab=i;self.tabs.blockSignals(True);self.tabs.setCurrentIndex(i);self.tabs.blockSignals(False)
        if i<0:
            self.pdf=None;self.layer_cache={};self.index=0;self.fit=True;self.scale=1;self.read_layout=setting(self.settings,'layout');self.workspace=setting(self.settings,'workspace');self.sync_workspace();self.set_mode(initial_tool(self.workspace));self.show_empty();self.page_no.blockSignals(True);self.page_no.setMaximum(1);self.page_no.setValue(1);self.page_no.blockSignals(False);self.zoom_label.setText('100%');return
        t=self.documents[i];self.pdf=t.pdf;self.index=t.index;self.scale=t.scale;self.fit=t.fit;self.layer_cache=t.layer_cache;self.read_layout=t.read_layout;self.workspace=t.workspace;self.sync_workspace();self.sync_read_layout_buttons();self.restore_document_copy_mode()
        self.set_mode(initial_tool(self.workspace) if t.mode in ('signature','signature_once') else t.mode);self.refresh(clear_cache=False)
        self.pages.blockSignals(True)
        for j in t.pages:
            if 0<=j<self.pages.count():self.pages.item(j).setSelected(True)
        self.pages.blockSignals(False);self.restore_selection(t.selection,t.object_key)
        scr=self.read_scroll if self.multi_read() else self.page_scroll;scr.horizontalScrollBar().setValue(t.scroll[0]);scr.verticalScrollBar().setValue(t.scroll[1]);
        if not self.multi_read():self.canvas.setFocus()
        if t.pdf.signed_policy:self.statusBar().showMessage(t.pdf.signed_policy,20000)
        elif t.pdf.read_only_fonts:self.statusBar().showMessage('Read-only: embedded Preview / Print fonts',12000)
    def switch_tab(self,i):
        if i==self.active_tab or not 0<=i<len(self.documents):return
        if not self.finish_inline():
            self.tabs.blockSignals(True);self.tabs.setCurrentIndex(self.active_tab);self.tabs.blockSignals(False);return
        self.capture_tab();self.activate_tab(i)
    def detach_tab(self,i,pos=None):
        if not 0<=i<len(self.documents) or not self.finish_inline():return None
        self.capture_tab();t=self.documents[i]
        w=Window();w.resize(self.size());w.documents.append(t);w.active_tab=0;w.reset_tabbar()
        self.documents.pop(i)
        target=min(i,len(self.documents)-1) if i==self.active_tab else self.active_tab-(i<self.active_tab)
        self.active_tab=target;self.reset_tabbar();self.activate_tab(target)
        if pos is not None:
            screen=QApplication.screenAt(pos) or QApplication.primaryScreen();area=screen.availableGeometry();x=min(max(pos.x()-80,area.left()),max(area.left(),area.right()-w.width()+1));y=min(max(pos.y()-24,area.top()),max(area.top(),area.bottom()-w.height()+1));w.move(x,y)
        w.show();w.activate_tab(0);w.raise_();w.activateWindow();return w
    def cycle_tab(self,delta):
        if self.documents:self.switch_tab((self.active_tab+delta)%len(self.documents))
    def add_document(self,p):
        if not self.finish_inline():p.doc.close();return
        self.capture_tab();self.documents.append(self.new_tab_state(p));self.active_tab=len(self.documents)-1;self.reset_tabbar();self.activate_tab(self.active_tab)
    def replace_document(self,p):
        # Explicit replacement helper (used by smoke tests); normal Open/New create tabs.
        if self.inline or not self.discard_ok():p.doc.close();return
        if self.active_tab<0:self.add_document(p);return
        self.documents[self.active_tab].pdf.doc.close();self.documents[self.active_tab]=self.new_tab_state(p);self.reset_tabbar();self.activate_tab(self.active_tab)
    def new(self):
        if self.finish_inline():self.add_document(PDF())
    def open(self,path=None):
        if not self.finish_inline():return
        paths=[path] if path else QFileDialog.getOpenFileNames(self,self.tr_ui('Open PDFs'),self.settings.value('folder',''),'PDF (*.pdf)')[0]
        for path in paths:
            existing=next(((w,i) for w in Window.instances for i,t in enumerate(w.documents) if same_path(t.pdf.path,path)),None)
            if existing is not None:
                w,i=existing;w.switch_tab(i);w.showNormal();w.raise_();w.activateWindow();continue
            try:p=PDF(path)
            except Exception as exc:QMessageBox.warning(self,APP,f'{path}: {exc}');continue
            self.settings.setValue('folder',str(Path(path).parent));self.add_document(p)
            if p.signed_policy:QMessageBox.information(self,DISPLAY_NAME,p.signed_policy)
    def close_pdf(self):self.close_tab(self.active_tab)
    def close_tab(self,i):
        if not 0<=i<len(self.documents):return
        if not self.finish_inline():return
        previous=self.active_tab
        self.switch_tab(i)
        if not self.safe(self.discard_ok):
            self.switch_tab(previous);return
        self.documents[i].pdf.doc.close();self.documents.pop(i)
        target=(previous-1 if previous>i else previous) if previous!=i else min(i,len(self.documents)-1)
        self.active_tab=target;self.reset_tabbar();self.activate_tab(target)
    def prepare_close_documents(self):
        if not self.finish_inline():return False
        previous=self.active_tab
        for i in range(len(self.documents)):
            self.switch_tab(i)
            if self.active_tab!=i or not self.safe(self.discard_ok):
                self.switch_tab(previous);return False
        self.switch_tab(previous);return True
    def closeEvent(self,e):
        if not getattr(self,'_update_close_approved',False) and not self.prepare_close_documents():e.ignore();return
        application=QApplication.instance();controller=getattr(application,'update_controller',None)
        if sys.platform in ('win32','darwin') and len(Window.instances)==1 and controller and controller.pending and not controller.helper_started:
            application.update_closing=True
            try:controller.launch_pending(preclose=True)
            except Exception as exc:
                controller.cancel_pending();QMessageBox.warning(self,DISPLAY_NAME,str(exc))
        for t in self.documents:t.pdf.doc.close()
        self.zoom_timer.stop();self.resize_timer.stop();self.documents.clear();self.pdf=None;self.active_tab=-1
        QApplication.instance().removeEventFilter(self)
        if self in Window.instances:Window.instances.remove(self)
        if getattr(QApplication.instance(),'window',None) is self:QApplication.instance().window=next(iter(Window.instances),None)
        e.accept()
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls() and any(u.toLocalFile().lower().endswith('.pdf') for u in e.mimeData().urls()):e.acceptProposedAction()
    def dropEvent(self,e):
        if not self.finish_inline():e.ignore();return
        files=[u.toLocalFile() for u in e.mimeData().urls() if u.toLocalFile().lower().endswith('.pdf')]
        for path in files:self.open(path)
        if files:e.acceptProposedAction()
    def save(self,as_new=False):
        if self.inline and not self.commit_inline():return False
        p=self.need(); path=p.path
        if not path or as_new:
            path,_=QFileDialog.getSaveFileName(self,self.tr_ui('Save PDF'),str(path or Path(self.settings.value('folder',''))/'Untitled.pdf'),'PDF (*.pdf)')
            if not path:return False
        if not str(path).lower().endswith('.pdf'):path=str(path)+'.pdf'
        if any(t.pdf is not p and same_path(t.pdf.path,path) for w in Window.instances for t in w.documents):raise ValueError('This destination is already open in another tab or window.')
        if mask_count(p.doc) and QMessageBox.question(self,APP,'This PDF contains reversible black masks. Hidden content is NOT removed by ordinary Save. Save the editable working copy anyway?')!=QMessageBox.StandardButton.Yes:return False
        p.save(path); self.title(); self.statusBar().showMessage('Saved: '+str(path),5000); return True
    def title(self):
        if self.pdf and self.active_tab>=0:
            t=self.documents[self.active_tab];self.tabs.set_document_label(self.active_tab,t.label);self.setWindowTitle(f'{t.label}  |  {DISPLAY_NAME}')
    def refresh(self,clear_cache=True,preserve_read_position=False):
        p=self.need();
        if clear_cache:self.layer_cache.clear()
        self.index=max(0,min(self.index,len(p.doc)-1)); self.pages.blockSignals(True); self.pages.clear()
        for i,page in enumerate(p.doc):
            item=QListWidgetItem(QIcon(pixmap(page,min(100/page.rect.width,132/page.rect.height))),f'Page {i+1}'); item.setData(Qt.ItemDataRole.UserRole,i); self.pages.addItem(item)
        self.pages.setCurrentRow(self.index); self.pages.blockSignals(False); self.page_no.blockSignals(True); self.page_no.setMaximum(len(p.doc)); self.page_no.setValue(self.index+1); self.page_no.blockSignals(False); self.total.setText(f'/ {len(p.doc)}'); self.render_page(preserve_read_position); self.title()
    def multi_read(self):
        return self.read_layout!='single'
    def sync_read_layout_buttons(self):
        if hasattr(self,'layout_buttons'):
            self.layout_buttons[self.read_layout if self.multi_read() else 'single'].setChecked(True)
    def request_read_layout(self,mode):
        try:self.safe(lambda:self.choose_read_layout(mode))
        finally:self.sync_read_layout_buttons()
    def choose_read_layout(self,mode):
        if mode not in self.layout_buttons:return
        if self.inline and not self.finish_inline():self.sync_read_layout_buttons();return
        self.read_layout=mode
        self.render_page()
        self.sync_read_layout_buttons()
    def clear_read(self):
        if not hasattr(self,'read_scroll'):return
        self.read_timer.stop();self.read_canvases={};self.read_active=None
        old=self.read_scroll.takeWidget()
        if old is not None:old.deleteLater()
    def render_read(self,preserve_position=False):
        self.zoom_timer.stop()
        if not self.pdf or self.inline:return
        scroll=(self.read_scroll.horizontalScrollBar().value(),self.read_scroll.verticalScrollBar().value()) if preserve_position and self.read_canvases else None
        self.read_building=True;self.clear_read();self.page_scroll.hide();self.read_scroll.show()
        sizes=[(p.rect.width,p.rect.height) for p in self.pdf.doc]
        if self.fit:self.scale=fit_scale(sizes,self.read_layout,self.read_scroll.viewport().width()-12)
        content=QWidget();content.setObjectName('ReadingContent');content.setStyleSheet('QWidget#ReadingContent {background:'+('#e2e8f2' if self.workspace=='view' else '#eee7df')+';}');layout=QVBoxLayout(content);layout.setContentsMargins(12,12,12,12);layout.setSpacing(12);layout.setSizeConstraint(QBoxLayout.SizeConstraint.SetFixedSize)
        for row in page_rows(len(sizes),self.read_layout):
            h=QHBoxLayout();h.setSpacing(12);h.addStretch(1)
            for i in row:
                c=Canvas();c.mode=self.mode;c.update_tool_cursor();c.setStyleSheet('background:white;');c.setFixedSize(max(1,round(sizes[i][0]*self.scale)),max(1,round(sizes[i][1]*self.scale)));c.setText(f'Page {i+1}');c.activated.connect(lambda i=i:self.activate_read(i));c.text_selected.connect(lambda i=i:self.read_selection_changed(i));c.annotation_clicked.connect(lambda point,i=i:self.safe(lambda:self.erase_at(i,point=point)));c.menu_requested.connect(lambda pos,i=i:self.read_menu(i,pos));c.mark_deleted.connect(lambda x,i=i:self.safe(lambda:self.erase_at(i,xref=x)));c.text_moved.connect(lambda run,delta,i=i:self.safe(lambda:self.move_read_text(i,run,delta)));c.text_deleted.connect(lambda i=i:self.safe(lambda:self.delete_read_text(i)));c.edit_requested.connect(lambda i=i:self.safe(lambda:self.edit_read_text(i)));c.add_requested.connect(lambda pt,i=i:self.safe(lambda:self.add_read_text(i,pt)));c.mark_moved.connect(lambda x,d,i=i:self.safe(lambda:self.move_read_mark(i,x,d)));c.selected.connect(lambda r,i=i:self.safe(lambda:self.apply_read_region(i,r)));c.check_clicked.connect(lambda pt,i=i:self.safe(lambda:self.add_read_check(i,pt)));c.mark_selected.connect(self.update_properties_visibility);c.object_selected.connect(self.image_selected);c.object_moved.connect(lambda k,r,i=i:self.safe(lambda:self.move_read_object(i,k,r)));c.object_deleted.connect(lambda k,i=i:self.safe(lambda:self.delete_read_object(i,k)));self.read_canvases[i]=c;h.addWidget(c,0,Qt.AlignmentFlag.AlignTop)
            h.addStretch(1);layout.addLayout(h)
        content.adjustSize();self.read_scroll.setWidget(content);self.read_building=False;self.zoom_label.setText(f'{round(self.scale*100)}%');self.scroll_read_to(self.index)
        if scroll is not None:
            self.read_scroll.horizontalScrollBar().setValue(scroll[0]);self.read_scroll.verticalScrollBar().setValue(scroll[1]);self.load_read_visible()
    def load_read_page(self,i):
        c=self.read_canvases.get(i)
        if c is None or c.page is not None or not self.pdf:return
        page=self.pdf.doc[i];c.setPixmap(self.page_pixmap(page));layer,ocr=self.layer_cache.get(i,(None,False))
        if layer is None:layer=runs(page);ocr=is_ocr_layer(layer)
        c.set_layer(page,layer,ocr or is_ocr_layer(layer))
    def scroll_read_to(self,i):
        c=self.read_canvases.get(i)
        if c is None:return
        content=self.read_scroll.widget();self.read_building=True;content.layout().activate();self.read_scroll.verticalScrollBar().setValue(max(0,c.mapTo(content,c.rect().topLeft()).y()-12));self.read_building=False;self.load_read_visible(update_index=False);self.load_read_page(i);self.page_no.blockSignals(True);self.page_no.setValue(i+1);self.page_no.blockSignals(False)
    def load_read_visible(self,update_index=True):
        if self.zoom_timer.isActive() or self.read_building or not self.multi_read() or not self.pdf or not self.read_canvases:return
        if self._object_view_depth:update_index=False
        vp=self.read_scroll.viewport();visible=[]
        for i,c in self.read_canvases.items():
            y=c.mapTo(vp,c.rect().topLeft()).y();bottom=y+c.height()
            if bottom>0 and y<vp.height():visible.append((i,abs(y-vp.height()/3)))
            if bottom>=-vp.height() and y<=2*vp.height():self.load_read_page(i)
            elif c.page is not None and c is not self.read_active and (not self.inline or c is not self.inline['canvas']):c.clear();c.setText(f'Page {i+1}');c.page=None;c.items=[];c.runs=[];c.selection=[];c.objects=[];c.added_groups=[];c.added_key=None;c.added_drag=None
        if visible and update_index and not self.inline:
            i=min(visible,key=lambda x:x[1])[0];i=self.index if self.read_layout=='spread' and self.index//2==i//2 and any(j==self.index for j,_ in visible) else i;self.index=i;self.pages.blockSignals(True);self.pages.setCurrentRow(i);self.pages.blockSignals(False);self.page_no.blockSignals(True);self.page_no.setValue(i+1);self.page_no.blockSignals(False)
    def activate_read(self,i):
        c=self.read_canvases.get(i)
        if c is None:return
        if self.read_active is not None and self.read_active is not c:self.read_active.selection=[];self.read_active.added_key=None;self.read_active.added_drag=None;self.read_active.object_key=None;self.read_active.drag=None;self.read_active.update();self.image_selected(None)
        self.read_active=c;self.index=i;self.pages.blockSignals(True);self.pages.setCurrentRow(i);self.pages.blockSignals(False);self.page_no.blockSignals(True);self.page_no.setValue(i+1);self.page_no.blockSignals(False)
    def read_selection_changed(self,i):
        self.activate_read(i);self.update_properties_visibility()
        if self.mode in MARKUPS and self.read_canvases[i].selection:self.safe(lambda:self.mark_action(self.mode))
    def apply_read_region(self,i,rect):
        self.activate_read(i);self.apply_region(rect)
    def add_read_check(self,i,point):
        self.activate_read(i);self.add_check(point)
    def move_read_object(self,i,key,rect):
        self.activate_read(i);self.move_image(key,rect)
    def delete_read_object(self,i,key):
        self.activate_read(i);self.remove_selected_image(key)
    def move_read_text(self,i,run,delta):
        self.activate_read(i);self.move_text_run(run,delta)
    def delete_read_text(self,i):
        self.activate_read(i);self.delete_selected_text()
    def edit_read_text(self,i):
        self.activate_read(i);self.edit_selection()
    def add_read_text(self,i,point):
        self.activate_read(i);self.start_add(point)
    def move_read_mark(self,i,xref,delta):
        self.activate_read(i);new=move_form_mark(self.need(),i,xref,delta);self.refresh_read_annotation(i);self.read_canvases[i].select_markup(new)
    def refresh_read_annotation(self,i):
        # Annotation changes do not alter layout. Repaint the affected page in place.
        self.layer_cache.pop(i,None)
        c=self.read_canvases.get(i);page=self.pdf.doc[i]
        if c is not None:
            c.page=None;self.load_read_page(i);c.mode=self.mode;c.update()
        item=self.pages.item(i)
        if item is not None:item.setIcon(QIcon(pixmap(page,min(100/page.rect.width,132/page.rect.height))))
        self.title()
    def copy_canvas(self):
        if self.multi_read():return self.read_active or self.read_canvases.get(self.index,self.canvas)
        return self.canvas
    def read_menu(self,i,pos):
        self.activate_read(i);c=self.read_canvases.get(i)
        if c is None:return
        menu=QMenu(self);self.add_web_menu(menu,c,pos);key=c.object_at(c.mapFromGlobal(pos)) if c.page is not None else None
        if key is not None:
            menu.addAction('Select / move object',lambda:self.safe(lambda:self.select_image_object(key)))
            menu.addAction('Size / position...',lambda:self.safe(lambda:(self.select_image_object(key),self.image_geometry())))
        menu.addAction('Copy',lambda:self.safe(self.copy_text));cm=menu.addMenu('Copy as...');menu.addAction(self.tr_ui('Add comment'),lambda:self.safe(lambda:self.comment_at(c.pdf_point(c.mapFromGlobal(pos)))))
        for key,label in COPY_MODES:cm.addAction(label,lambda checked=False,k=key:self.safe(lambda:self.copy_with_mode(k)))
        menu.addAction('Smart copy preview...',lambda:self.safe(self.smart_copy_preview))
        if c.selection:
            for k in MARKUPS:menu.addAction(k.replace('_',' ').title(),lambda checked=False,m=k:self.safe(lambda:self.mark_action(m)))
        if c.page is not None:
            xref=annotation_at(c.page,c.pdf_point(c.mapFromGlobal(pos)))
            if xref is not None:
                menu.addAction('Select markup',lambda:c.select_markup(xref));menu.addAction('Delete markup',lambda:self.safe(lambda:self.erase_at(i,xref=xref)))
            if c.selection:
                hits=selected_markups(c.page,selection_quads(c.runs,c.selection))
                if hits:
                    sm=menu.addMenu('Markups on selected text')
                    for x,label in hits:
                        sub=sm.addMenu(label+f' (#{x})');sub.addAction('Select',lambda checked=False,k=x:c.select_markup(k));sub.addAction('Delete',lambda checked=False,k=x:self.safe(lambda:self.erase_at(i,xref=k)))
        menu.exec(pos)
    def erase_at(self,index,point=None,xref=None):
        p=self.need();xref=xref if xref is not None else annotation_at(p.doc[index],point)
        if xref is None:self.statusBar().showMessage('No annotation here',2000);return
        erase_annotation(p,index,xref);self.index=index;self.refresh_read_annotation(index) if self.multi_read() else self.refresh();self.statusBar().showMessage('Annotation removed. Undo restores it.',3500)
    def render_page(self,preserve_read_position=False):
        self.zoom_timer.stop()
        if not self.pdf:return
        if self.multi_read():self.render_read(preserve_read_position);return
        self.clear_read();self.read_scroll.hide();self.page_scroll.show()
        page=self.pdf.doc[self.index]
        if self.fit:self.scale=max(.15,min((self.page_scroll.viewport().width()-26)/page.rect.width,(self.page_scroll.viewport().height()-26)/page.rect.height,3))
        preview=self.inline.get('preview') if self.inline else None
        px=self.page_pixmap(preview.doc[self.index] if preview is not None else page); self.canvas.setStyleSheet('background:white;');self.canvas.setPixmap(px); self.canvas.setFixedSize(max(1,round(page.rect.width*self.scale)),max(1,round(page.rect.height*self.scale))); layer,ocr=self.layer_cache.setdefault(self.index,(runs(page),False)) if self.index not in self.layer_cache else self.layer_cache[self.index]; self.canvas.set_layer(page,layer,ocr or is_ocr_layer(layer)); self.canvas.update_tool_cursor(); self.image_selected(None);
        if not layer:self.statusBar().showMessage('No embedded text. Use OCR in the toolbar to recognize scanned text.',6000)
        self.zoom_label.setText(f'{round(self.scale*100)}%'); self.page_no.blockSignals(True); self.page_no.setValue(self.index+1); self.page_no.blockSignals(False)
        if self.inline:self.update_inline_style()
    def goto(self,i):
        if self.inline and i!=self.index and not self.finish_inline():
            self.pages.blockSignals(True);self.pages.setCurrentRow(self.index);self.pages.blockSignals(False)
            self.page_no.blockSignals(True);self.page_no.setValue(self.index+1);self.page_no.blockSignals(False)
            self.statusBar().showMessage('Apply or cancel the text edit before changing pages.',4000);return
        if self.pdf and 0<=i<len(self.pdf.doc):
            self.index=i
            if self.pages.currentRow()!=i:
                self.pages.blockSignals(True);self.pages.setCurrentRow(i);self.pages.blockSignals(False)
            if self.multi_read() and i in self.read_canvases:self.scroll_read_to(i);self.activate_read(i)
            else:self.render_page()
    def select_page(self,i):
        if self.pdf and 0<=i<len(self.pdf.doc):
            if self.pages.currentRow()==i:self.goto(i)
            else:self.pages.setCurrentRow(i)
    def step(self,d):self.select_page((self.index//2+d)*2 if self.multi_read() and self.read_layout=='spread' else self.index+d)
    def eventFilter(self,obj,e):
        if (e.type()==QEvent.Type.KeyPress and e.key() in (Qt.Key.Key_Delete,Qt.Key.Key_Backspace)
                and self.mode in ('checkmark','xmark') and not self.inline and isinstance(obj,QWidget)
                and obj.window() is self and QApplication.activeModalWidget() is None and QApplication.activePopupWidget() is None
                and not isinstance(obj,(QLineEdit,QPlainTextEdit,QTextEdit,QSpinBox,QDoubleSpinBox,QComboBox,QListWidget))):
            canvas=QApplication.widgetAt(QCursor.pos())
            if isinstance(canvas,Canvas) and canvas.window() is self:
                canvas.update_tool_cursor(QPointF(canvas.mapFromGlobal(QCursor.pos())))
                target=canvas.hovered_form_mark()
                if target is not None:canvas.mark_deleted.emit(target);e.accept();return True
        if self.inline and e.type()==QEvent.Type.MouseButtonPress and e.button()==Qt.MouseButton.LeftButton and isinstance(obj,QWidget):
            top=obj.window()
            if top is self and QApplication.activeModalWidget() is None:
                st=self.inline;allowed=(st['field'],self.font_size_spin,self.color_button,self.inline_font,self.inline_cover,self.inline_buttons,self.text_bg_button)
                if not any(obj is w or w.isAncestorOf(obj) for w in allowed):
                    if not self.finish_inline():return True
        if hasattr(self,'properties_scroll') and obj is self.properties_scroll.viewport() and e.type()==QEvent.Type.Resize:
            self.adapt_properties()
        if self.pdf and hasattr(self,'page_scroll') and e.type()==QEvent.Type.NativeGesture and isinstance(obj,QWidget):
            scr=self.read_scroll if self.multi_read() else self.page_scroll
            vp=scr.viewport()
            if (obj is vp or vp.isAncestorOf(obj)) and e.gestureType()==Qt.NativeGestureType.ZoomNativeGesture:
                self.zoom(max(.5,min(2,1+e.value())),vp.mapFromGlobal(e.globalPosition().toPoint()));e.accept();return True
        if hasattr(self,'read_scroll') and self.multi_read() and (obj is self.read_scroll.viewport() or obj is self.read_scroll.widget() or obj in self.read_canvases.values() or (self.inline and obj in (self.inline['field'],self.inline.get('viewport')))):
            t=e.type();scr=self.read_scroll;h=scr.horizontalScrollBar();v=scr.verticalScrollBar()
            if t==QEvent.Type.Wheel and self.mouse_matches('zoom',e.modifiers()):
                delta=e.angleDelta().y() or e.pixelDelta().y()
                if delta:self.zoom(1.12**(delta/120),scr.viewport().mapFromGlobal(e.globalPosition().toPoint()))
                e.accept();return True
            if t==QEvent.Type.Wheel and self.mouse_matches('horizontal',e.modifiers()):
                delta=e.pixelDelta().y() or e.angleDelta().y()/120*h.singleStep()*3;h.setValue(h.value()-round(delta));e.accept();return True
            if t==QEvent.Type.MouseButtonPress and self.pan_press(e):
                self.pan_state=(obj,e.globalPosition(),h.value(),v.value(),obj.cursor(),e.button());obj.setCursor(Qt.CursorShape.ClosedHandCursor);obj.grabMouse();return True
            if self.pan_state is not None:
                target,start,h0,v0,cursor,button=self.pan_state
                if t==QEvent.Type.MouseMove:
                    delta=e.globalPosition()-start;h.setValue(round(h0-delta.x()));v.setValue(round(v0-delta.y()));return True
                if (t==QEvent.Type.MouseButtonRelease and e.button()==button) or t==QEvent.Type.UngrabMouse:
                    self.pan_state=None;target.setCursor(cursor)
                    if t!=QEvent.Type.UngrabMouse:target.releaseMouse()
                    return True
        if hasattr(self,'page_scroll') and (obj in (self.canvas,self.page_scroll.viewport()) or (self.inline and not self.multi_read() and obj in (self.inline['field'],self.inline.get('viewport')))):
            t=e.type()
            if t==QEvent.Type.Wheel and self.pdf and self.mouse_matches('zoom',e.modifiers()):
                delta=e.angleDelta().y() or e.pixelDelta().y()
                if delta:
                    anchor=self.page_scroll.viewport().mapFromGlobal(e.globalPosition().toPoint()); self.zoom(1.12**(delta/120),anchor)
                e.accept();return True
            if t==QEvent.Type.Wheel and self.pdf and self.mouse_matches('horizontal',e.modifiers()):
                h=self.page_scroll.horizontalScrollBar(); pixel=e.pixelDelta(); angle=e.angleDelta()
                delta=(pixel.x() or pixel.y()) if not pixel.isNull() else (angle.x() or angle.y())/120*h.singleStep()*3
                h.setValue(h.value()-round(delta));e.accept();return True
            if t==QEvent.Type.MouseButtonPress and self.pan_press(e) and self.pdf:
                if self.canvas.drag or self.canvas.anchor is not None or self.canvas.origin is not None:return False
                h=self.page_scroll.horizontalScrollBar();v=self.page_scroll.verticalScrollBar()
                self.pan_state=(obj,e.globalPosition(),h.value(),v.value(),obj.cursor(),e.button())
                obj.setCursor(Qt.CursorShape.ClosedHandCursor);obj.grabMouse();e.accept();return True
            if self.pan_state is not None:
                target,start,h0,v0,cursor,button=self.pan_state
                if t==QEvent.Type.MouseMove:
                    delta=e.globalPosition()-start
                    self.page_scroll.horizontalScrollBar().setValue(round(h0-delta.x()));self.page_scroll.verticalScrollBar().setValue(round(v0-delta.y()));e.accept();return True
                if (t==QEvent.Type.MouseButtonRelease and e.button()==button) or t==QEvent.Type.UngrabMouse:
                    self.pan_state=None;target.setCursor(cursor)
                    if t!=QEvent.Type.UngrabMouse:target.releaseMouse();e.accept();return True
        return super().eventFilter(obj,e)
    def zoom(self,k,anchor=None):
        if not self.pdf:return
        scr=self.read_scroll if self.multi_read() else self.page_scroll
        vp=scr.viewport();anchor=anchor if anchor is not None else vp.rect().center()
        scale=max(.15,min(5,self.scale*k))
        if scale==self.scale:return
        if self.multi_read():
            candidates=list(self.read_canvases.values())
            if not candidates:return
            def distance(c):
                pt=c.mapFrom(vp,anchor)
                return max(0,-pt.x(),pt.x()-c.width())**2+max(0,-pt.y(),pt.y()-c.height())**2
            canvas=min(candidates,key=distance)
        else:canvas=self.canvas
        old=canvas.mapFrom(vp,anchor);u=old.x()/max(1,canvas.width());v=old.y()/max(1,canvas.height())
        self.fit=False;self.scale=scale
        if self.inline:
            if self.multi_read():self.resize_read_draft(anchor);return
            selection={item[:2] for item in self.canvas.selection};key=self.canvas.object_key;moving=self.canvas.smart_move
            self.render_page();self.restore_selection(selection,key);self.canvas.smart_move=moving;self.update_properties_visibility()
        else:
            self.zoom_timer.start(130)
            self.read_building=True
            try:
                for i,c in (self.read_canvases.items() if self.multi_read() else [(self.index,self.canvas)]):
                    page=self.pdf.doc[i];c.setFixedSize(max(1,round(page.rect.width*scale)),max(1,round(page.rect.height*scale)))
                if self.multi_read():
                    content=scr.widget();content.layout().activate();content.adjustSize()
            finally:self.read_building=False
        self.zoom_label.setText(f'{round(scale*100)}%')
        # Scroll area alignment and scrollbar ranges can change during resize.
        def restore():
            new=canvas.mapTo(vp,QPointF(u*canvas.width(),v*canvas.height()).toPoint())
            h=scr.horizontalScrollBar();vv=scr.verticalScrollBar()
            h.setValue(h.value()+new.x()-anchor.x());vv.setValue(vv.value()+new.y()-anchor.y())
        restore()
    def finish_zoom_raster(self):
        if not self.pdf:return
        if self.multi_read():
            vp=self.read_scroll.viewport()
            for i,c in self.read_canvases.items():
                y=c.mapTo(vp,c.rect().topLeft()).y()
                if c.page is not None:
                    c.setPixmap(self.page_pixmap(self.pdf.doc[i]))
            self.load_read_visible()
        else:
            preview=self.inline.get('preview') if self.inline else None
            self.canvas.setPixmap(self.page_pixmap(preview.doc[self.index] if preview is not None else self.pdf.doc[self.index]))
    def resize_read_draft(self,anchor=None):
        # Explicit zoom/Fit while editing must not destroy the live IME field.
        st=self.inline;canvas=st['canvas'];scr=self.read_scroll;vp=scr.viewport()
        anchor=anchor if anchor is not None else vp.rect().center()
        old=canvas.mapFrom(vp,anchor);u=old.x()/max(1,canvas.width());v=old.y()/max(1,canvas.height())
        self.read_building=True
        try:
            for i,c in self.read_canvases.items():
                page=self.pdf.doc[i];c.setFixedSize(max(1,round(page.rect.width*self.scale)),max(1,round(page.rect.height*self.scale)))
                if c.page is not None:
                    source=st['preview'].doc[i] if c is canvas and st['preview'] else page
                    c.setPixmap(self.page_pixmap(source))
            content=scr.widget();content.layout().activate();content.adjustSize()
            new=canvas.mapTo(vp,QPointF(u*canvas.width(),v*canvas.height()).toPoint());h=scr.horizontalScrollBar();vv=scr.verticalScrollBar()
            h.setValue(h.value()+new.x()-anchor.x());vv.setValue(vv.value()+new.y()-anchor.y())
        finally:self.read_building=False
        self.zoom_label.setText(f'{round(self.scale*100)}%');self.update_inline_style();self.load_read_visible(update_index=False)
    def fit_page(self):
        self.fit=True
        if self.inline and self.multi_read():
            sizes=[(p.rect.width,p.rect.height) for p in self.pdf.doc]
            self.scale=fit_scale(sizes,self.read_layout,self.read_scroll.viewport().width()-12);self.resize_read_draft()
        else:self.render_page()
    def selected_pages(self):
        self.need(); return sorted([self.pages.row(i) for i in self.pages.selectedItems()] or [self.index])
    def reorder(self,order):
        if order!=list(range(len(order))): self.need().reorder(order); self.index=order.index(self.index); self.refresh()
    def move_page(self,d):
        p=self.need(); i=self.index; j=i+d
        if 0<=j<len(p.doc):
            order=list(range(len(p.doc))); order[i],order[j]=order[j],order[i]; p.reorder(order); self.index=j; self.refresh()
    def insert(self):
        p=self.need(); files,_=QFileDialog.getOpenFileNames(self,'Insert PDF(s) after current page','','PDF (*.pdf)')
        if files:p.insert(files,self.index+1); self.index+=1; self.refresh()
    def blank(self):self.need().blank(self.index+1); self.index+=1; self.refresh()
    def delete(self):
        pages=self.selected_pages()
        if QMessageBox.question(self,APP,f'Delete {len(pages)} page(s)?')==QMessageBox.StandardButton.Yes:self.pdf.remove(pages); self.refresh()
    def rotate(self,d):self.need().rotate(self.selected_pages(),d); self.refresh()
    def extract(self):
        pages=self.selected_pages(); path,_=QFileDialog.getSaveFileName(self,'Extract selected pages','','PDF (*.pdf)')
        if path:self.pdf.extract(pages,path if path.lower().endswith('.pdf') else path+'.pdf')
    def split(self):
        p=self.need(); folder=QFileDialog.getExistingDirectory(self,'Select output folder')
        if not folder:return
        stem=p.path.stem if p.path else 'Untitled'
        for i in range(len(p.doc)):
            path=Path(folder)/f'{stem}_{i+1:03}.pdf'
            if path.exists():raise ValueError(f'Output exists: {path.name}')
        for i in range(len(p.doc)):p.extract([i],Path(folder)/f'{stem}_{i+1:03}.pdf')
        self.statusBar().showMessage('Split completed',5000)
    def history(self,redo):
        if self.need().history(redo):self.refresh(preserve_read_position=True)
    def escape_mode(self):
        if self.inline:self.cancel_inline()
        else:self.set_mode(initial_tool(self.workspace))
    def set_mode(self,mode):
        if self.workspace!='edit' and mode in DIRECT_TOOLS:
            self.statusBar().showMessage('Switch to Edit to change existing text.',4000);return
        if self.inline:
            self.statusBar().showMessage('Apply or cancel the current text edit first.',4000)
            for k,a in self.action_map.items():
                if a.isCheckable():a.setChecked(k==self.mode)
            return
        self._pending_handwriting=None;was_multi=self.multi_read();self.mode=mode; self.canvas.mode=mode; self.canvas.drag=None; self.canvas.text_drag=None; self.canvas.smart_move=False; self.canvas.mark_xref=None; self.canvas.mark_drag=None; self.canvas.added_key=None;self.canvas.added_drag=None;self.canvas.double_kind=None; self.canvas.press_selection=None; self.canvas.origin=None; self.canvas.anchor=None; self.canvas.rubber.hide(); self.update_properties_visibility(); self.canvas.update(); self.canvas.update_tool_cursor()
        for k,a in self.action_map.items():
            if a.isCheckable():a.setChecked(k==mode)
        labels={'smart_select':'Smart select','view':'Read / select','select':'Text selection','rect_select':'Area selection','figure_copy':'Smart Figure Copy','direct':'Direct edit','text':'Add text','move_text':'Move / align text','replace':'Replace region','image':'Image','stamp':'Saved stamp','signature':'Handwriting / Sign','signature_once':'Handwriting / Sign','objects':'Move / resize object','redact':'Content removal','black_mask':'Black mask (reversible)','highlight':'Highlight','underline':'Underline','strikeout':'Strikeout','double_strikeout':'Double strikeout','squiggly':'Squiggly','rectangle':'Rectangle','shape_rect':'Rectangle shape','shape_ellipse':'Ellipse shape','note':'Comment','crop':'Crop page','erase':'Erase annotation','circle':'Circle selected text','checkmark':'Check mark','xmark':'X mark'}
        self.mode_title.setText(self.tr_ui(labels[mode])); self.help.setText(self.action_map['smart_select'].toolTip() if mode=='smart_select' else 'Drag to select text; Ctrl/Cmd+C to copy. Right click for actions.' if mode in ('view','select','rect_select') else 'Click a text run to edit it.' if mode=='direct' else 'Select text to apply markup.' if mode in MARKUPS else ('Click to type. '+gesture_label(self.mouse_binding('move_added'))+' + drag moves added text.') if mode=='text' else 'Click on the page to add or edit a comment.' if mode=='note' else 'Enter text, set size, then drag a box.' if mode=='replace' else 'Click a stamp or image, drag to move, drag a corner to resize. Arrow keys nudge; Shift+arrow moves 5 pt. Delete removes it.' if mode=='objects' else 'Click a text run and drag to reposition it. Delete removes selected text; alignment buttons align to page.' if mode=='move_text' else 'Click an annotation to remove it. Undo restores it.' if mode=='erase' else 'Click to place; drag an existing check or X. Hover over a mark and press Delete to remove it.' if mode in ('checkmark','xmark') else 'Drag where you want to place your handwriting or signature. Esc cancels.' if mode in ('signature','signature_once') else 'Drag a rectangle on the page.')
        if mode!='objects':self.canvas.object_key=None; self.image_selected(None)
        if mode not in ('view','select','smart_select','direct','rect_select','move_text')+MARKUPS:self.canvas.selection=[]; self.canvas.update()
        self.text.setEnabled(mode in ('replace','note'));self.font_size_spin.setEnabled(mode in ('text','direct','replace'));self.color_button.setEnabled(mode in ('text','direct','replace'));self.statusBar().showMessage(self.help.text(),5000)
        self.sync_read_layout_buttons()
        if self.pdf and was_multi!=self.multi_read():self.render_page()
        elif self.multi_read():
            for c in self.read_canvases.values():
                c.mode=mode;c.object_key=None;c.added_key=None;c.added_drag=None;c.smart_move=False;c.text_drag=None;c.drag=None;c.anchor=None;c.origin=None;c.mark_xref=None;c.mark_drag=None;c.rubber.hide();c.update_tool_cursor();c.update()
            self.update_properties_visibility()
        else:self.update_properties_visibility()
    def update_properties_visibility(self):
        if not hasattr(self,'ribbon_groups'):return
        mode=self.mode
        groups=set()
        if self.inline:groups={'text','draft'}
        elif mode in ('view','select','rect_select','smart_select'):groups={'copy'}|({'align'} if mode=='smart_select' and self.copy_canvas().smart_move else set())
        elif mode in ('direct','text'):groups={'text'}
        elif mode=='replace':groups={'text','legacy'}
        elif mode=='note':groups={'legacy','annotations'}
        elif mode=='move_text':groups={'align'}
        elif mode in MARKUPS or mode in ('checkmark','xmark','rectangle'):groups={'mark','annotations'}|({'check'} if mode in ('checkmark','xmark') else set())
        elif mode=='erase':groups={'annotations'}
        elif mode in ('signature','signature_once'):groups={'signatures'}
        elif mode in ('image','stamp'):groups={'templates'}
        elif mode in ('shape_rect','shape_ellipse'):groups={'shape'}
        elif mode=='objects':groups={'align','object'} if self.copy_canvas().object_key else {'object_hint'}
        elif mode=='figure_copy':groups={'figure'}
        elif mode in ('black_mask','redact'):groups={'mask'}
        for key,w in self.ribbon_groups.items():w.setVisible(key in groups)
        self.delete_text_button.setVisible(mode!='objects')
        self.text_bg_button.setVisible((self.inline is not None and self.inline['kind']=='add') or (self.inline is None and mode=='text'))
        self.inline_font.setVisible(self.inline is not None)
        self.inline_cover.setVisible(bool(self.inline and self.inline['run']))
        self.inline_buttons.setVisible(self.inline is not None)
        self.inline_font_label.setVisible(False)
        self.properties_scroll.setVisible(True);self.properties_scroll.horizontalScrollBar().setValue(0)
        self.refresh_color_indicators();self.update_ribbon_arrows()
    def copy_text(self):
        if isinstance(QApplication.focusWidget(),(QLineEdit,QPlainTextEdit)):
            QApplication.focusWidget().copy(); return
        if self.copy_canvas().selection:self.copy_with_mode(self.copy_mode.currentData())
    def copy_with_mode(self,mode):
        canvas=self.copy_canvas()
        if not canvas.selection:return
        cr,ci=copy_geometry(canvas.runs,canvas.selection)
        raw=selection_paragraph_text(cr,ci,mode); text=clean_copy(raw,mode)
        QApplication.clipboard().setText(text);self.statusBar().showMessage('Copied: '+COPY_LABELS[mode],4000)
    def smart_copy_preview(self):
        canvas=self.copy_canvas()
        if not canvas.selection:raise ValueError('Select text on the PDF first.')
        cr,ci=copy_geometry(canvas.runs,canvas.selection)
        raw=selection_text(cr,ci)
        structured=selection_paragraph_text(cr,ci)
        dlg=QDialog(self);dlg.setWindowTitle('Smart copy');dlg.resize(720,480);layout=QVBoxLayout(dlg)
        mode=QComboBox()
        for key,label in COPY_MODES:mode.addItem(label,key)
        full_copy_mode_width(mode)
        mode.setCurrentIndex(max(0,mode.findData(self.copy_mode.currentData())));layout.addWidget(mode)
        layout.addWidget(self.label('Original selection')); original=ReviewText();original.setObjectName('SmartCopyOriginal');original.setPlainText(raw);original.setReadOnly(True);layout.addWidget(original,1)
        layout.addWidget(self.label('Copy result — click yellow words to review'))
        result=ReviewText();result.setObjectName('SmartCopyResult');result.setReadOnly(True);layout.addWidget(result,1)
        review_label=self.label('','muted');layout.addWidget(review_label)
        row=QHBoxLayout();manual=QCheckBox('Edit result manually');reset=QPushButton('Reset choices');row.addWidget(manual);row.addWidget(reset);row.addStretch();layout.addLayout(row)
        decisions={};choices={};chosen_citations=[];break_decisions={};boundaries=[]
        def current_structure():
            return mode_boundaries(selection_paragraph_text(cr,ci,mode.currentData()),mode.currentData())
        citations=citation_candidates(raw,raised_ranges(cr,ci))
        from types import SimpleNamespace
        def paint_original():
            highlights=[];original.choices=[]
            if mode.currentData() in SMART_MODES:
                for choice in boundaries:
                    # Highlight the final glyph of each line; newline-only
                    # selections are not reliably visible in Qt plain text.
                    if not choice.before:continue
                    start=choice.offset-1;end=choice.offset
                    a=len(raw[:start].encode('utf-16-le'))//2;b=len(raw[:end].encode('utf-16-le'))//2
                    cur=QTextCursor(original.document());cur.setPosition(a);cur.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
                    item=QTextEdit.ExtraSelection();item.cursor=cur
                    sep=break_decisions.get(choice.offset,choice.separator)
                    item.format.setBackground(QColor('#dcecff' if sep=='\n' else '#acd4f8'));highlights.append(item)
                    original.choices.append((a,b,SimpleNamespace(key=choice.offset)))
            for c in citations:
                cur=QTextCursor(original.document());cur.setPosition(len(raw[:c.start].encode('utf-16-le'))//2);cur.setPosition(len(raw[:c.end].encode('utf-16-le'))//2,QTextCursor.MoveMode.KeepAnchor)
                item=QTextEdit.ExtraSelection();item.cursor=cur;item.format.setBackground(QColor('#ffd9dc'));highlights.append(item)
            original.setExtraSelections(highlights)
        break_row=QHBoxLayout();layout.addLayout(break_row)
        break_button=QPushButton(f'Review line breaks ({len(boundaries)})');break_button.setObjectName('SmartCopyBreakReview');break_row.addWidget(break_button)
        break_hint=self.label('Blue line ends: click to change join / line / paragraph.','muted');break_row.addWidget(break_hint,1)
        def change_break(offset,separator):
            break_decisions[offset]=separator;decisions.clear();scroll=result.verticalScrollBar().value();update();result.verticalScrollBar().setValue(scroll)
        def choose_break(offset,pos):
            if mode.currentData() not in SMART_MODES:return
            c=next((c for c in boundaries if c.offset==offset),None)
            if c is None:return
            menu=QMenu(dlg)
            for sep,label in LINE_BREAKS.items():
                action=menu.addAction(label);action.setCheckable(True);action.setChecked(break_decisions.get(offset,c.separator)==sep);action.triggered.connect(lambda checked=False,k=offset,v=sep:change_break(k,v))
            menu.exec(pos)
        def review_breaks():
            box=QDialog(dlg);box.setWindowTitle('Review line breaks');box.resize(830,480);v=QVBoxLayout(box)
            v.addWidget(self.label('Choose how to connect each pair of lines. Paragraph breaks add a blank line.'))
            table=QTableWidget(len(boundaries),3);table.setHorizontalHeaderLabels(['End of line','Start of next line','Action']);table.setWordWrap(False);table.setColumnWidth(0,260);table.setColumnWidth(1,260);table.horizontalHeader().setStretchLastSection(True);v.addWidget(table,1)
            combos=[]
            for i,c in enumerate(boundaries):
                for col,txt in enumerate((c.before[-70:],c.after[:70])):
                    item=QTableWidgetItem(txt);item.setToolTip(c.before if col==0 else c.after);item.setFlags(item.flags()&~Qt.ItemFlag.ItemIsEditable);table.setItem(i,col,item)
                combo=QComboBox()
                for sep,label in LINE_BREAKS.items():combo.addItem(label,sep)
                combo.setCurrentIndex(combo.findData(break_decisions.get(c.offset,c.separator)));table.setCellWidget(i,2,combo);combos.append(combo)
            buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(box.accept);buttons.rejected.connect(box.reject);v.addWidget(buttons)
            if box.exec()==QDialog.DialogCode.Accepted:
                break_decisions.clear();break_decisions.update((c.offset,combo.currentData()) for c,combo in zip(boundaries,combos) if combo.currentData()!=c.separator);decisions.clear();update()
        break_button.clicked.connect(review_breaks);original.candidate_clicked.connect(choose_break)
        cite_button=QPushButton(f'Review citation candidates ({len(citations)})');cite_button.setEnabled(bool(citations));row.insertWidget(0,cite_button)
        citation_reviewed=[False]
        def review_citations():
            box=QDialog(dlg);box.setWindowTitle('Citation review');box.resize(740,520);v=QVBoxLayout(box)
            v.addWidget(self.label('Click a highlighted candidate or use the Keep checkbox. Review before applying. Red = remove; green = keep.'))
            preview=ReviewText();preview.setPlainText(raw);preview.setReadOnly(True);v.addWidget(preview,2)
            items=QListWidget();v.addWidget(items,1)
            for c in citations:
                context=raw[max(0,c.start-25):min(len(raw),c.end+25)].replace('\n',' ')
                item=QListWidgetItem(f'Keep {c.text} | {c.kind} | {context}');item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable);item.setCheckState(Qt.CheckState.Unchecked if not citation_reviewed[0] or c in chosen_citations else Qt.CheckState.Checked);items.addItem(item)
            offsets=[(len(raw[:c.start].encode('utf-16-le'))//2,len(raw[:c.end].encode('utf-16-le'))//2) for c in citations]
            from types import SimpleNamespace
            preview.choices=[(a,b,SimpleNamespace(key=i)) for i,(a,b) in enumerate(offsets)]
            def paint():
                highlights=[]
                for i,(a,b) in enumerate(offsets):
                    cur=QTextCursor(preview.document());cur.setPosition(a);cur.setPosition(b,QTextCursor.MoveMode.KeepAnchor)
                    item=QTextEdit.ExtraSelection();item.cursor=cur;item.format.setBackground(QColor('#dcf2e6' if items.item(i).checkState()==Qt.CheckState.Checked else '#ffd9dc'));highlights.append(item)
                preview.setExtraSelections(highlights)
            def select_at():
                pos=preview.textCursor().position()
                for i,(a,b) in enumerate(offsets):
                    if a<=pos<b:items.setCurrentRow(i);break
            def toggle():
                i=items.currentRow()
                if i>=0:
                    item=items.item(i);item.setCheckState(Qt.CheckState.Unchecked if item.checkState()==Qt.CheckState.Checked else Qt.CheckState.Checked)
            preview.candidate_clicked.connect(lambda i,pos:(items.setCurrentRow(i),toggle()))
            def all_keep(keep):
                items.blockSignals(True)
                for i in range(items.count()):items.item(i).setCheckState(Qt.CheckState.Checked if keep else Qt.CheckState.Unchecked)
                items.blockSignals(False);paint()
            controls=QHBoxLayout();v.addLayout(controls)
            for label,fn in [('Remove all',lambda:all_keep(False)),('Keep all',lambda:all_keep(True)),('Toggle selected',toggle)]:
                b=QPushButton(label);b.clicked.connect(fn);controls.addWidget(b)
            controls.addStretch();items.itemChanged.connect(lambda *_:paint());preview.cursorPositionChanged.connect(select_at);paint()
            buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(box.accept);buttons.rejected.connect(box.reject);v.addWidget(buttons)
            if box.exec()==QDialog.DialogCode.Accepted:
                citation_reviewed[0]=True;chosen_citations[:]=[c for i,c in enumerate(citations) if items.item(i).checkState()==Qt.CheckState.Unchecked];cite_button.setText(f'Citation review ({len(chosen_citations)}/{len(citations)} removed)');decisions.clear();update()
        cite_button.clicked.connect(review_citations)
        def update():
            smart=mode.currentData() in SMART_MODES
            base=current_structure();boundaries[:]=break_choices(base)
            source=apply_break_choices(base,break_decisions) if smart else base
            break_button.setText(f'Review line breaks ({len(boundaries)})')
            text,found=review_copy(remove_citations(source,chosen_citations),mode.currentData(),decisions,prepared=True);choices.clear();choices.update((c.key,c) for c in found)
            break_button.setEnabled(smart and bool(boundaries));break_hint.setVisible(smart);paint_original()
            result.show_review(text,found);result.setReadOnly(True)
            manual.blockSignals(True);manual.setChecked(False);manual.blockSignals(False)
            review_label.setText(f'{len(found)} line-end word candidate(s). Yellow words: click to review.' if found else 'No line-end words to review.')
        def choose(key,pos):
            c=choices.get(key)
            if c is None:return
            menu=QMenu(dlg)
            for join,label in ((True,'Join: '+c.joined),(False,'Keep: '+c.retained))+((( 'hyphen','Hyphen: '+c.hyphen),('line','Keep line break')) if c.hyphen else ()):
                action=menu.addAction(label);action.setCheckable(True);action.setChecked(c.join==join);action.triggered.connect(lambda checked=False,k=key,j=join:change(k,j))
            menu.exec(pos)
        def change(key,join):
            decisions[key]=join;scroll=result.verticalScrollBar().value();update();result.verticalScrollBar().setValue(scroll)
        def reset_review():decisions.clear();break_decisions.clear();update()
        def change_mode():
            # Candidate indices can change across policies; never apply a choice to a different word.
            from collections import Counter
            old_counts=Counter((c.joined,c.retained) for c in choices.values())
            old={(c.joined,c.retained):decisions[k] for k,c in choices.items() if k in decisions and old_counts[(c.joined,c.retained)]==1}
            decisions.clear();update()
            counts={}
            for c in choices.values():
                pair=(c.joined,c.retained);counts[pair]=counts.get(pair,0)+1
            decisions.update((k,old[(c.joined,c.retained)]) for k,c in choices.items() if (c.joined,c.retained) in old and counts[(c.joined,c.retained)]==1)
            update()
        def edit_manually(on):
            if on:result.setExtraSelections([]);result.choices=[];result.setReadOnly(False);review_label.setText('Manual editing. Reset or changing mode regenerates the result.')
            else:result.setReadOnly(True);review_label.setText('Manual result retained. Reset choices to restore interactive review.')
        result.candidate_clicked.connect(choose);manual.toggled.connect(edit_manually);reset.clicked.connect(reset_review);mode.currentIndexChanged.connect(change_mode);update()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel); b=buttons.addButton('Copy result',QDialogButtonBox.ButtonRole.AcceptRole);decorate_button(b,'clipboard',True);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            QApplication.clipboard().setText(result.toPlainText());self.copy_mode.setCurrentIndex(self.copy_mode.findData(mode.currentData()));self.statusBar().showMessage('Smart copy complete',4000)
    def selection_changed(self):
        self.update_properties_visibility()
        if not self.canvas.selection:return
        if self.mode=='smart_select' and self.canvas.smart_move and movable_run(self.canvas.runs,self.canvas.selection) is None:
            self.statusBar().showMessage('Native move requires contiguous text in one style run. Shift+drag moves a complete unit.',5000);return
        if self.mode in MARKUPS:self.mark_action(self.mode)
        else:self.statusBar().showMessage(f'{len(self.canvas.selection)} characters selected',3000)
    def select_image_object(self,key):
        with self._preserve_object_view():
            self.set_mode('objects');c=self.copy_canvas();c.object_key=key;c.setFocus();self.image_selected(key);c.update()
    def add_web_menu(self,menu,c,pos):
        if c.page is None:return
        url=web_url(selection_text(c.runs,c.selection)) if c.selection else None
        url=url or web_link_at(c.web_links,c.pdf_point(c.mapFromGlobal(pos)))
        if url:
            menu.addAction('Open link in browser',lambda checked=False,u=url:QDesktopServices.openUrl(QUrl(u)))
            menu.addAction('Copy link address',lambda checked=False,u=url:QApplication.clipboard().setText(u));menu.addSeparator()
    def selection_menu(self,pos):
        menu=QMenu(self);self.add_web_menu(menu,self.canvas,pos);
        key=self.canvas.object_at(self.canvas.mapFromGlobal(pos)) if self.pdf and self.mode not in ('view','select','rect_select') else None
        if key is not None:
            menu.addAction('Select / move object',lambda:self.safe(lambda:self.select_image_object(key)))
            menu.addAction('Size / position...',lambda:self.safe(lambda:(self.select_image_object(key),self.image_geometry())))
            menu.addAction('Delete object',lambda:self.safe(lambda:self.remove_selected_image(key)))
            menu.addSeparator()
        menu.addAction('Copy',lambda:self.safe(self.copy_text)); cm=menu.addMenu('Copy as...')
        for key,label in COPY_MODES:cm.addAction(label,lambda checked=False,k=key:self.safe(lambda:self.copy_with_mode(k)))
        if (self.mode=='move_text' or self.canvas.smart_move) and self.canvas.selection:menu.addAction('Delete selected text',lambda:self.safe(self.delete_selected_text))
        menu.addAction('Smart copy preview...',lambda:self.safe(self.smart_copy_preview));
        if self.workspace=='edit':
            menu.addAction('Edit selected text',lambda:self.safe(self.edit_selection));menu.addAction('Advanced text edit...',lambda:self.safe(self.edit_selection_advanced))
        menu.addSeparator()
        for k in MARKUPS:menu.addAction(k.replace('_',' ').title(),lambda checked=False,m=k:self.safe(lambda:self.mark_action(m)))
        xref=annotation_at(self.pdf.doc[self.index],self.canvas.pdf_point(self.canvas.mapFromGlobal(pos))) if self.pdf else None
        if xref is not None:
            menu.addAction('Select markup',lambda:self.canvas.select_markup(xref));menu.addAction('Delete markup',lambda:self.safe(lambda:self.erase_at(self.index,xref=xref)))
        elif self.canvas.mark_xref is not None:menu.addAction('Delete selected markup',lambda:self.safe(lambda:self.erase_at(self.index,xref=self.canvas.mark_xref)))
        if self.pdf and self.canvas.selection:
            hits=selected_markups(self.pdf.doc[self.index],selection_quads(self.canvas.runs,self.canvas.selection))
            if hits:
                sm=menu.addMenu('Markups on selected text')
                for x,label in hits:
                    sub=sm.addMenu(label+f' (#{x})');sub.addAction('Select',lambda checked=False,k=x:self.canvas.select_markup(k));sub.addAction('Delete',lambda checked=False,k=x:self.safe(lambda:self.erase_at(self.index,xref=k)))
        if self.pdf:menu.addAction(self.tr_ui('Add comment'),lambda:self.safe(lambda:self.comment_at(self.canvas.pdf_point(self.canvas.mapFromGlobal(pos)))))
        menu.addSeparator(); menu.addAction('Manage annotations',lambda:self.safe(self.manage_annotations)); menu.addAction('OCR page',lambda:self.safe(self.ocr_page)); menu.exec(pos)
    def choose_mark_color(self):
        if self.mode not in self.tool_mark_colors:return
        c=QColorDialog.getColor(QColor.fromRgbF(*self.tool_mark_colors[self.mode]),self)
        if c.isValid():
            self.tool_mark_colors[self.mode]=(c.redF(),c.greenF(),c.blueF());self.refresh_color_indicators()
            for canvas in (self.canvas,*self.read_canvases.values()):
                if canvas.mode in ('checkmark','xmark'):canvas.update_tool_cursor()
    def add_check(self,pt):
        kind='X mark' if self.mode=='xmark' else 'Check mark';add_form_mark(self.need(),self.index,pt,kind,self.tool_mark_colors[self.mode],self.opacity.value()/100,self.line_width.value(),self.check_size.value()*72/25.4);self.refresh_moved_page();self.statusBar().showMessage(kind+' added',2500)
    def move_mark(self,xref,delta):
        new=move_form_mark(self.need(),self.index,xref,delta);self.refresh();self.canvas.select_markup(new);self.canvas.setFocus()
    def mark_action(self,kind):
        c=self.copy_canvas()
        if not c.selection:self.set_mode(kind); return
        qs=selection_quads(c.runs,c.selection); color=self.tool_mark_colors[kind]; opacity=self.opacity.value()/100
        if kind=='highlight' and opacity==1:opacity=.35
        if self.multi_read() and c.page is not None:self.index=c.page.number
        markup(self.need(),self.index,qs,kind,color,opacity,self.line_width.value()); self.refresh_read_annotation(self.index) if self.multi_read() else self.refresh(); self.set_mode(self.mode); self.statusBar().showMessage('Markup added',2500)
    def comment_at(self,point):
        p=self.need();index=self.index;page=p.doc[index]
        a=next((a for a in page.annots() or () if a.type[1]=='Text' and a.rect.contains(point)),None)
        if a is not None:return self.edit_comment(index,a.xref)
        txt,ok=QInputDialog.getMultiLineText(self,self.tr_ui('Add comment'),self.tr_ui('Comment'))
        if ok and txt.strip():
            add_comment(p,index,point,txt);self.refresh_read_annotation(index) if self.multi_read() else self.refresh()
    def edit_comment(self,index,xref):
        p=self.need();page=p.doc[index];a=page.load_annot(xref)
        txt,ok=QInputDialog.getMultiLineText(self,self.tr_ui('Edit comment'),self.tr_ui('Comment'),a.info.get('content',''))
        if ok:
            update_comment(p,index,xref,txt);self.refresh_read_annotation(index) if self.multi_read() else self.refresh()
    def manage_annotations(self):
        if self.multi_read():self.load_read_page(self.index);self.activate_read(self.index)
        page=self.need().doc[self.index]; anns=list(page.annots() or [])
        if not anns:raise ValueError('No annotations on this page.')
        labels=[f'{a.type[1]} - {a.info.get("subject") or a.info.get("content") or ""} (#{a.xref})' for a in anns]; choice,ok=QInputDialog.getItem(self,'Annotations','Annotation',labels,0,False)
        if not ok:return
        a=anns[labels.index(choice)]; xref=a.xref
        if is_object(a):
            self.select_image_object(a.info['id']); return
        options=['Change color / opacity / line width','Delete']+(['Edit comment'] if a.type[1]=='Text' else []);action,ok=QInputDialog.getItem(self,self.tr_ui('Annotation'),self.tr_ui('Action'),options,0,False)
        if not ok:return
        if action=='Edit comment':return self.edit_comment(self.index,xref)
        if a.info.get('subject')==MASK_SUBJECT and action!='Delete':raise ValueError('Black masks must remain opaque. Delete and redraw to change the area.')
        if action=='Delete':update_annotation(self.pdf,self.index,xref,(0,0,0),1,delete=True)
        else:
            old=a.colors.get('stroke') or (1,0,0); old=old if len(old)==3 else (1,0,0); c=QColorDialog.getColor(QColor.fromRgbF(*old),self)
            if not c.isValid():return
            value,ok=QInputDialog.getInt(self,'Opacity','Opacity (%)',round(100*a.opacity) if a.opacity>=0 else 100,5,100)
            if not ok:return
            update_annotation(self.pdf,self.index,xref,(c.redF(),c.greenF(),c.blueF()),value/100,self.line_width.value())
        self.refresh_moved_page()
    def font_dir(self):
        path=(self.portable if self.portable is not None else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)))/'fonts'
        path.mkdir(parents=True,exist_ok=True);return path
    def registered_font_paths(self):
        try:return [Path(x) for x in json.loads(self.settings.value('font_references','[]'))]
        except (ValueError,TypeError):return []
    def font_sources(self):
        return (self.font_dir(),*self.registered_font_paths())
    def store_font_paths(self,paths):
        self.settings.setValue('font_references',json.dumps([str(x) for x in paths],ensure_ascii=False))
    def register_font(self):
        paths,_=QFileDialog.getOpenFileNames(self,'Register font files','','Fonts (*.ttf *.otf *.ttc *.otc)')
        existing=self.registered_font_paths()
        for name in paths:
            src=Path(name).resolve();choices=faces(src)
            if not choices:raise ValueError('Cannot read font: '+src.name)
            if not any(editable_embedding(v.fs_type) for v in choices):raise ValueError('No editable embeddable face: '+src.name)
            if src not in existing:existing.append(src)
        self.store_font_paths(existing);return paths
    @staticmethod
    def font_embeddable(face):
        try:face_bytes(face);return True
        except Exception:return False
    def manage_fonts(self):
        dlg=QDialog(self);dlg.setWindowTitle('Registered fonts');dlg.resize(600,420);layout=QVBoxLayout(dlg)
        layout.addWidget(self.label('Installed fonts are detected automatically. Register extra font files by reference; no font file is copied.'))
        items=QListWidget();layout.addWidget(items)
        def reload():
            items.clear();legacy=[p for p in self.font_dir().iterdir() if p.is_file() and p.suffix.lower() in ('.ttf','.otf','.ttc','.otc')]
            for path in sorted(set(self.registered_font_paths()+legacy)):
                label=', '.join(v.label for v in faces(path)) if path.is_file() else 'Missing file'
                item=QListWidgetItem(path.name+' — '+label);item.setToolTip(str(path));item.setData(Qt.ItemDataRole.UserRole,str(path));items.addItem(item)
        def remove():
            item=items.currentItem()
            if not item:return
            path=Path(item.data(Qt.ItemDataRole.UserRole));refs=self.registered_font_paths()
            if path in refs:self.store_font_paths([v for v in refs if v!=path]);reload()
            elif path.parent==self.font_dir() and QMessageBox.question(dlg,APP,'Remove legacy registered copy?')==QMessageBox.StandardButton.Yes:path.unlink();reload()
        row=QHBoxLayout();row.addWidget(self.btn('Register font files',lambda:(self.register_font(),reload())));row.addWidget(self.btn('Remove reference',remove));layout.addLayout(row)
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);close.rejected.connect(dlg.reject);layout.addWidget(close);reload();dlg.exec()
    def edit_selection(self):
        if self.workspace!='edit':return
        p=self.need(); c=self.copy_canvas();sel=c.selection
        if not sel:return self.uneditable_text()
        if c.ocr or p.read_only_fonts:return self.uneditable_text()
        if len({i for i,j,c in sel})!=1:return self.uneditable_text()
        if self.multi_read() and c.page is not None:self.index=c.page.number
        run=c.runs[sel[0][0]]; chars=[ch for i,j,ch in sel]
        if run['alpha']==0 or run['wmode'] or abs(run['direction'][1])>.01 or run['direction'][0]<0:return self.uneditable_text()
        if p.doc[self.index].rotation:return self.uneditable_text()
        original=''.join(c['c'] for c in chars); rect=fitz.Rect(chars[0]['box'])
        for c in chars[1:]:rect|=c['box']
        self.start_inline('direct',chars[0]['origin'],original,run,chars,rect)
    def uneditable_text(self):
        self.statusBar().showMessage('Text cannot be edited directly. Use Add text or a filled shape.',4500)
        return False
    def start_add(self,point):
        if self.need().doc[self.index].rotation:raise ValueError('Rotate the page to upright before adding inline text.')
        self.start_inline('add',point,'')
    def _inline_scroll_position(self):
        area=self.read_scroll if self.multi_read() else self.page_scroll
        h=area.horizontalScrollBar();v=area.verticalScrollBar()
        return area,area.widget(),h.value(),v.value(),self.index,self.read_active
    def _restore_inline_scroll(self,state,settle=False):
        area,content,x,y,index,active=state
        if area.widget() is not content:return
        # Focus changes and ribbon relayout can cause Qt to scroll a child into
        # view. Complete pending layout requests before restoring the viewport.
        # Block only our automatic page tracking, not scrollbar signals (Qt
        # uses those signals to move the scroll contents).
        building=self.read_building;self.read_building=True
        try:
            if settle:
                QApplication.sendPostedEvents(None,QEvent.Type.LayoutRequest)
                if content is not None and content.layout() is not None:content.layout().activate()
                QApplication.sendPostedEvents(None,QEvent.Type.LayoutRequest)
            if self.multi_read() and active is not None and self.read_canvases.get(index) is active:
                self.activate_read(index)
            h=area.horizontalScrollBar();v=area.verticalScrollBar();h.setValue(x);v.setValue(y)
        finally:
            self.read_building=building
            if self.multi_read():self.read_timer.stop()
    def start_inline(self,kind,point,original,run=None,chars=None,rect=None):
        if self.inline:return
        if kind=='direct' and self.workspace!='edit':return
        if kind=='direct' and (not run or run['alpha']==0):return self.uneditable_text()
        self.need().ensure_editable()
        # Inline editing belongs to the actual page widget, not to the hidden
        # single-page canvas. The current tool and reading layout stay active.
        canvas=self.copy_canvas()
        if canvas.page is None:return
        self.index=canvas.page.number
        scroll=self._inline_scroll_position();self.resize_timer.stop()
        field=InlineLine(canvas) if kind=='direct' else InlineParagraph(canvas)
        if kind=='direct':field.setText(original);field.setTextMargins(0,0,0,0)
        else:
            field.setPlainText(original);field.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap);field.document().setDocumentMargin(0);field.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff);field.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.inline={'canvas':canvas,'kind':kind,'point':fitz.Point(point),'index':self.index,'original':original,'run':run,'chars':chars,'rect':rect,'field':field,'viewport':field.viewport() if kind=='add' else None,'fontfile':None,'font_index':0,'family':None,'font_id':-1,'preview':None,'previous_size':self.font_size_spin.value(),'previous_color':self.color}
        self.update_properties_visibility();canvas.editing=True;self.pages.setDragDropMode(QAbstractItemView.DragDropMode.NoDragDrop);canvas.selection=[];canvas.anchor=None;canvas.origin=None;canvas.rubber.hide()
        if run:
            self.font_size_spin.setValue(run['size']);self.color=tuple(fitz.sRGB_to_pdf(run['color']))
        self.color_button.setText(QColor.fromRgbF(*self.color).name());self.set_font_button('Font: automatic');self.inline_font_label.setText('Original: '+run['font'] if run else 'Automatic font');self.inline_font_label.hide();self.inline_font.show();self.inline_cover.setVisible(bool(run));self.inline_cover.blockSignals(True);self.inline_cover.setChecked(False);self.inline_cover.blockSignals(False);self.inline_buttons.show()
        self.font_size_spin.setEnabled(True);self.color_button.setEnabled(True);self.text.setEnabled(False)
        self.help.setText(('Invisible text layer: enable White cover to change visible outlines. ' if run and run['alpha']==0 else '')+'Type on the PDF. Click outside or Enter: Apply. Esc: Cancel.' if run else 'Type on the PDF. Click outside or Ctrl+Enter: Apply. Esc: Cancel. Enter: new line.')
        field.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled,True)
        field.apply_requested.connect(lambda:self.safe(self.commit_inline));field.cancel_requested.connect(self.cancel_inline);field.textChanged.connect(self.update_inline_style)
        field.composition_finished.connect(lambda:QTimer.singleShot(0,self.update_inline_style))
        self.prepare_inline_background()
        if kind=='direct' and not self.inline['preview']:
            index=self.inline['index'];self.end_inline();self.refresh_inline_page(index);self._restore_inline_scroll(scroll);return self.uneditable_text()
        self.update_inline_style();field.show();field.raise_();field.setFocus()
        if kind=='direct':field.selectAll()
        canvas.update();self._restore_inline_scroll(scroll,settle=True)
    def prepare_inline_background(self):
        if not self.inline or self.inline['kind']!='direct':return
        st=self.inline;old=st['preview'];st['preview']=None
        if old:old.doc.close()
        run=st['run'];cover=self.inline_cover.isChecked()
        if run['alpha']!=0 or cover:
            preview=PDF();preview.doc.close();preview.doc=fitz.open(stream=self.pdf.snapshot(),filetype='pdf')
            try:direct_edit(preview,st['index'],run,st['chars'],'',cover=cover,preserve=False)
            except Exception:
                preview.doc.close()
                self.statusBar().showMessage('Background preview unavailable. PDF is unchanged until Apply.',5000)
            else:st['preview']=preview
        page=st['preview'].doc[st['index']] if st['preview'] else self.pdf.doc[st['index']]
        st['canvas'].setPixmap(self.page_pixmap(page));self.update_inline_style()
    def inline_value(self):
        if not self.inline:return ''
        field=self.inline['field'];return field.text() if self.inline['kind']=='direct' else field.toPlainText()
    def update_inline_style(self,*args):
        self.refresh_color_indicators()
        if not self.inline or self.inline['field'].composing() or getattr(self,'updating_inline_style',False):return
        self.updating_inline_style=True;scroll=self._inline_scroll_position()
        try:self._update_inline_style()
        finally:
            self.updating_inline_style=False
            self._restore_inline_scroll(scroll)
    def _update_inline_style(self):
        state=self.inline;canvas=state['canvas'];field=state['field'];run=state['run'];point=state['point']; size=self.font_size_spin.value(); px=max(1,round(size*canvas.width()/max(1,canvas.page_size[0])))
        font=QFont();font.setPixelSize(px)
        if state['family']:font.setFamily(state['family'])
        elif run:
            family=run['font'].split('+')[-1];font.setFamily(family)
            if family.casefold() not in {v.casefold() for v in QFontDatabase.families()} and any(ord(c)>255 for c in self.inline_value()):
                choices=('Yu Mincho','MS Mincho','Hiragino Mincho ProN','Noto Serif CJK JP','Noto Serif JP') if serif(family,run['flags']) else ('Yu Gothic','Meiryo','Hiragino Sans','Noto Sans CJK JP','Noto Sans JP')
                installed={v.casefold():v for v in QFontDatabase.families()}; match=next((installed[v.casefold()] for v in choices if v.casefold() in installed),None)
                if match:font.setFamily(match)
            font.setStyleHint(QFont.StyleHint.Serif if serif(family,run['flags']) else QFont.StyleHint.SansSerif)
            font.setBold(bool(run['flags']&16));font.setItalic(bool(run['flags']&2))
        else:font.setStyleHint(QFont.StyleHint.SansSerif)
        if state.get('face_style'):font.setStyleName(state['face_style']);font.setBold('bold' in state['face_style'].lower());font.setItalic(any(x in state['face_style'].lower() for x in ('italic','oblique')))
        # Style sheet explicitly overrides the app-wide 13px font rule.
        family=font.family().replace('"','').replace(';','');css=f'font-family:"{family}";' if family else ''
        weight='bold' if font.bold() else 'normal'; slant='italic' if font.italic() else 'normal'
        bg='rgba(255,255,255,185)'
        if state['kind']=='add' and self.text_background is not None:
            rgb=[round(v*255) for v in self.text_background];bg=f'rgba({rgb[0]},{rgb[1]},{rgb[2]},{round(self.text_background_opacity*255)})'
        style=f'background:{bg}; color:{QColor.fromRgbF(*self.color).name()}; font-size:{px}px; font-weight:{weight}; font-style:{slant}; {css} border:1px solid #4472c4; border-radius:0px; padding:0px;'
        signature=(style,font.toString())
        if state.get('style_signature')!=signature:
            field.setStyleSheet(style);field.setFont(font);state['style_signature']=signature
        metrics=QFontMetricsF(field.font());position=canvas.screen_point(point);x=round(position.x())-1
        lines=self.inline_value().split('\n'); w=max([metrics.horizontalAdvance(line) for line in lines]+[0])+12
        if state['rect'] is not None:w=max(w,canvas.screen_rect(state['rect']).width()+4)
        w=max(80 if run else 160,round(w));w=max(8,min(w,canvas.width()-max(0,x)))
        h=round(max(metrics.height()+5,(len(lines)*metrics.lineSpacing()+6)))
        if state['kind']=='add' and self.text_background is not None:
            sx=canvas.width()/max(1,canvas.page_size[0]);sy=canvas.height()/max(1,canvas.page_size[1]);bw,bh=self.text_background_min_size;w=max(w,round(bw*sx));h=max(h,round(bh*sy));w=min(w,canvas.width()-max(0,x))
        y=round(position.y()-metrics.ascent()-2) if run else round(position.y())
        x=max(0,x);y=max(0,y);h=max(8,min(h,canvas.height()-y));field.setGeometry(x,y,w,h);field.raise_()
    def choose_font_face(self,original=''):
        dlg=QDialog(self);dlg.setWindowTitle('Choose PDF font');dlg.resize(650,530);layout=QVBoxLayout(dlg)
        layout.addWidget(self.label('Original: '+original if original else 'Installed and registered fonts'))
        search=QLineEdit();search.setPlaceholderText('Search font family or style...');layout.addWidget(search)
        items=QListWidget();layout.addWidget(items,1);preview=self.label('Aa 0123  日本語の文字編集');preview.setMinimumHeight(46);layout.addWidget(preview)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:catalog=sorted(local_faces(self.font_sources()),key=lambda face:face.label.casefold())
        finally:QApplication.restoreOverrideCursor()
        from font_resolver import norm
        target=norm(original)
        def reload():
            items.clear();q=norm(search.text()); matches=[(i,v) for i,v in enumerate(catalog) if not q or q in norm(v.label+' '+v.style+' '+' '.join(v.names))]
            matches.sort(key=lambda pair:(0 if target and target in [norm(n) for n in pair[1].names] else 1,pair[1].label.casefold()))
            auto=QListWidgetItem('Automatic / original font');auto.setData(Qt.ItemDataRole.UserRole,-1);items.addItem(auto)
            for index,face in matches:
                item=QListWidgetItem(face.label+'  |  '+face.style+'  |  '+embedding_label(face.fs_type));item.setData(Qt.ItemDataRole.UserRole,index);item.setToolTip(str(face.path));items.addItem(item)
                if not editable_embedding(face.fs_type):item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
            items.setCurrentRow(0)
        def show_preview(item):
            if not item:return
            n=item.data(Qt.ItemDataRole.UserRole);font=QFont()
            if n is not None and n>=0:
                face=catalog[n];family=next((v for v in face.names if v in QFontDatabase.families()),face.label);font.setFamily(family);font.setStyleName(face.style)
            font.setPointSize(18);preview.setFont(font);preview.setStyleSheet('font-size:24px;')
        search.textChanged.connect(reload);items.currentItemChanged.connect(lambda item,old:show_preview(item));items.itemDoubleClicked.connect(lambda item:dlg.accept() if item.flags() & Qt.ItemFlag.ItemIsEnabled else None)
        browse=QPushButton('Browse font file...');layout.addWidget(browse);chosen=[]
        def browse_file():
            path,_=QFileDialog.getOpenFileName(dlg,'Choose font','','Fonts (*.ttf *.otf *.ttc *.otc)')
            if not path:return
            options=[f for f in faces(path) if editable_embedding(f.fs_type)]
            if not options:QMessageBox.warning(dlg,APP,'No face allows editable outline embedding.');return
            labels=[v.label+f' [{v.index}]' for v in options];label,ok=QInputDialog.getItem(dlg,'Font face','Face',labels,0,False)
            if ok:chosen.append(options[labels.index(label)]);dlg.accept()
        browse.clicked.connect(browse_file);buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons);reload()
        if dlg.exec()!=QDialog.DialogCode.Accepted:return False,None
        if chosen:return True,chosen[0]
        item=items.currentItem();n=item.data(Qt.ItemDataRole.UserRole) if item else -1
        return True,catalog[n] if n>=0 and editable_embedding(catalog[n].fs_type) else None
    def choose_inline_font(self):
        if not self.inline:return
        st=self.inline;ok,face=self.choose_font_face(st['run']['font'] if st['run'] else '')
        if not ok:return
        if face is None:
            if st['font_id']>=0:QFontDatabase.removeApplicationFont(st['font_id'])
            st.update(fontfile=None,font_index=0,family=None,font_id=-1,face_style=None);self.set_font_button('Font: automatic');self.update_inline_style();return
        data=face_bytes(face);from PySide6.QtCore import QByteArray
        ident=QFontDatabase.addApplicationFontFromData(QByteArray(data));families=QFontDatabase.applicationFontFamilies(ident) if ident>=0 else []
        if st['font_id']>=0:QFontDatabase.removeApplicationFont(st['font_id'])
        st.update(fontfile=str(face.path),font_index=face.index,family=families[0] if families else face.label,font_id=ident,face_style=face.style);self.set_font_button(face.label);self.update_inline_style()
    def end_inline(self):
        state=self.inline
        if not state:return
        scroll=self._inline_scroll_position();self.inline=None;state['field'].hide();state['field'].deleteLater()
        if state['preview']:state['preview'].doc.close()
        if state['font_id']>=0:QFontDatabase.removeApplicationFont(state['font_id'])
        canvas=state['canvas'];canvas.editing=False;self.pages.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove);canvas.setFocus();canvas.update();self.inline_buttons.hide();self.inline_font.hide();self.inline_font_label.hide();self.inline_cover.hide();self.set_mode(self.mode);self._restore_inline_scroll(scroll)
    def refresh_inline_page(self,index,rollback=False):
        # In-place repaint: never rebuild the reading widgets, refit, or jump
        # to the top of the page when an inline draft is applied/cancelled.
        scroll=self._inline_scroll_position()
        if self.multi_read():
            if rollback:
                self.layer_cache.clear()
                for i,c in self.read_canvases.items():
                    if i!=index and c.page is not None:
                        c.page=None;self.load_read_page(i)
            self.refresh_read_annotation(index)
        else:
            self.layer_cache.pop(index,None)
            page=self.pdf.doc[index];c=self.canvas
            c.setPixmap(self.page_pixmap(page));layer=runs(page);c.set_layer(page,layer,is_ocr_layer(layer))
            item=self.pages.item(index)
            if item is not None:item.setIcon(QIcon(pixmap(page,min(100/page.rect.width,132/page.rect.height))))
            self.title()
        self.update_properties_visibility();self._restore_inline_scroll(scroll)
    def _close_inline_and_refresh(self,st,scroll):
        # One viewport transaction covers both removing the editor and repainting
        # its page. Neither step may redefine the saved scroll position.
        self.end_inline();self.refresh_inline_page(st['index'])
        self._restore_inline_scroll(scroll,settle=True)
    def cancel_inline(self):
        if self.inline:
            st=self.inline;scroll=self._inline_scroll_position()
            self.font_size_spin.setValue(st['previous_size']);self.color=st['previous_color'];self.color_button.setText(QColor.fromRgbF(*self.color).name())
            self._close_inline_and_refresh(st,scroll);self.statusBar().showMessage('Text edit cancelled',2500)
    def finish_inline(self):
        if not self.inline:return True
        try:return bool(self.commit_inline())
        except Exception as exc:QMessageBox.warning(self,APP,str(exc));return False
    def commit_inline(self):
        if not self.inline:return True
        st=self.inline;field=st['field'];scroll=self._inline_scroll_position()
        if field.composing():
            QApplication.inputMethod().commit()
            if field.composing():
                self.statusBar().showMessage('Finish the IME conversion before applying text.',4000);return False
        text=self.inline_value();p=self.need()
        if (st['kind']=='add' and not text.strip()) or (st['kind']=='direct' and text==st['original'] and abs(self.font_size_spin.value()-st['run']['size'])<.006 and self.color==tuple(fitz.sRGB_to_pdf(st['run']['color'])) and not st['fontfile']):
            self._close_inline_and_refresh(st,scroll);return True
        try:
            if st['kind']=='direct':
                used=direct_edit(p,st['index'],st['run'],st['chars'],text,self.font_size_spin.value(),self.color,self.inline_cover.isChecked(),fontfile=st['fontfile'],font_index=st['font_index'],font_dirs=self.font_sources())
            else:used=add_inline_text(p,st['index'],st['point'],text,self.font_size_spin.value(),self.color,st['fontfile'],st['font_index'],self.font_sources(),background=self.text_background,background_opacity=self.text_background_opacity,background_min_size=self.text_background_min_size)
        except Exception:
            # PDF.change may have replaced the document during rollback.
            # Restore the draft canvas and rebind loaded pages without losing
            # the draft, the active tool, or its position.
            self.refresh_inline_page(st['index'],rollback=True)
            self.prepare_inline_background();self._restore_inline_scroll(scroll,settle=True);raise
        self._close_inline_and_refresh(st,scroll);self.statusBar().showMessage('Text applied: '+used,6000);return True
    def edit_selection_advanced(self):
        if self.workspace!='edit':return
        p=self.need();canvas=self.copy_canvas();sel=canvas.selection
        if self.multi_read() and canvas.page is not None:self.index=canvas.page.number
        if not sel:return self.uneditable_text()
        if canvas.ocr or p.read_only_fonts:return self.uneditable_text()
        if len({i for i,j,c in sel})!=1:return self.uneditable_text()
        run=canvas.runs[sel[0][0]]
        if run['alpha']==0:return self.uneditable_text()
        chars=[c for i,j,c in sel]; original=''.join(c['c'] for c in chars)
        dlg=QDialog(self); dlg.setWindowTitle('Direct text edit'); dlg.resize(590,360); layout=QVBoxLayout(dlg); form=QFormLayout(); field=QLineEdit(original); form.addRow('Text',field); font_label=QLabel(run['font']); form.addRow('Original font',font_label); size=QDoubleSpinBox(); size.setRange(1,200); size.setDecimals(2); size.setValue(run['size']); form.addRow('Font size',size); align=QComboBox(); align.addItems(['left','center','right']); form.addRow('Alignment',align)
        dx=QDoubleSpinBox(); dy=QDoubleSpinBox()
        for w in (dx,dy):w.setRange(-2000,2000); w.setDecimals(2)
        form.addRow('Horizontal offset (pt)',dx); form.addRow('Vertical offset (pt)',dy)
        color=list(fitz.sRGB_to_pdf(run['color'])); button=QPushButton(QColor.fromRgbF(*color).name())
        def change_color():
            c=QColorDialog.getColor(QColor.fromRgbF(*color),dlg)
            if c.isValid():color[:]=[c.redF(),c.greenF(),c.blueF()]; button.setText(c.name())
        button.clicked.connect(change_color); form.addRow('Color',button)
        font_path=[None,0]; font_button=QPushButton('Automatic: embedded / matching local font')
        def choose_font():
            ok,face=self.choose_font_face(run['font'])
            if not ok:return
            if face is None:font_path[:]=[None,0];font_button.setText('Automatic: embedded / matching local font');return
            face_bytes(face);font_path[:]=[str(face.path),face.index];font_button.setText(face.label)
        font_button.clicked.connect(lambda:self.safe(choose_font)); form.addRow('Replacement font',font_button)
        form.addRow('',self.btn('Register / manage fonts',self.manage_fonts)); layout.addLayout(form)
        preserve=QCheckBox('Preserve unchanged leading characters and original spacing');preserve.setChecked(True);layout.addWidget(preserve)
        cover=QCheckBox('White cover over original area (visual mask, not secure redaction)'); layout.addWidget(cover)
        if run['alpha']==0:layout.addWidget(self.label('Invisible text layer: visible glyphs may be outlines or images. White cover is required; it may obscure nearby lines.','muted'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject); layout.addWidget(buttons); field.selectAll(); field.setFocus()
        if dlg.exec()==QDialog.DialogCode.Accepted:
            used=direct_edit(p,self.index,run,chars,field.text(),size.value(),tuple(color),cover.isChecked(),align.currentText(),dx.value(),dy.value(),font_path[0],font_path[1],self.font_sources(),preserve.isChecked()); self.refresh(preserve_read_position=True); self.statusBar().showMessage('Text edited: '+used,7000)
    def ocr_folder(self):
        return (self.portable if self.portable is not None else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)))/'ocr'/'tessdata'
    def ocr_packs(self):
        folder=self.ocr_folder();dlg=QDialog(self);dlg.setWindowTitle('OCR language packs');layout=QVBoxLayout(dlg)
        layout.addWidget(QLabel('Optional offline OCR data. No PDF is uploaded.'))
        status=QLabel();layout.addWidget(status)
        combo=QComboBox();combo.addItems(list(MODELS));layout.addWidget(combo)
        def reload():
            status.setText('\n'.join(f'{k}: '+('Installed (app)' if (folder/(k+'.traineddata')).is_file() else 'Available (system)' if find_data(k) else 'Not installed') for k in MODELS))
        def install(manual=False):
            lang=combo.currentText();source=None
            if manual:
                source,_=QFileDialog.getOpenFileName(dlg,'Import '+lang+'.traineddata','','OCR data (*.traineddata)')
                if not source:return
            try:self.install_ocr_models([lang],source,dlg)
            except Cancelled:pass
            except Exception as e:QMessageBox.warning(dlg,APP,str(e))
            reload()
        def remove():
            p=folder/(combo.currentText()+'.traineddata')
            if p.exists():p.unlink()
            reload()
        layout.addWidget(self.btn('Download official model',lambda:install(False)))
        layout.addWidget(self.btn('Import local .traineddata',lambda:install(True)))
        layout.addWidget(self.btn('Remove app model',remove))
        layout.addWidget(self.btn('Close',dlg.accept));reload();dlg.exec()
    def install_ocr_models(self,langs,source=None,parent=None):
        progress=QProgressDialog('Downloading OCR language data...','Cancel',0,0,parent or self)
        progress.setWindowModality(Qt.WindowModality.ApplicationModal);progress.setMinimumDuration(0);progress.setAutoClose(False);progress.setAutoReset(False);progress.show()
        try:
            for lang in langs:
                progress.setLabelText('Installing '+lang+'...')
                def tick(n):
                    progress.setLabelText(f'Installing {lang}: {n/1048576:.1f} MB');QApplication.processEvents();return not progress.wasCanceled()
                install_model(lang,self.ocr_folder(),source,tick)
        finally:progress.close()
    def ocr_page(self):
        p=self.need();dlg=QDialog(self);dlg.setWindowTitle('OCR / searchable PDF');form=QFormLayout(dlg)
        lang=QComboBox();lang.addItems(['eng+jpn','eng','jpn','jpn+jpn_vert','eng+jpn+jpn_vert']);form.addRow('Language',lang)
        scope=QComboBox();scope.addItems(['Current page','Selected pages','All pages']);form.addRow('Pages',scope)
        dpi=QComboBox();dpi.addItems(['200','250','300','400']);dpi.setCurrentText('250');form.addRow('Resolution (DPI)',dpi)
        persist=QCheckBox('Save invisible text layer in document');persist.setChecked(True);form.addRow(persist)
        skip=QCheckBox('Skip pages with existing text');skip.setChecked(True);form.addRow(skip)
        def update_skip(on):
            if on:skip.setChecked(True)
            skip.setEnabled(not on)
        persist.toggled.connect(update_skip);update_skip(True)
        form.addRow(QLabel('Persistent OCR skips existing text to avoid duplicates. Save the PDF afterward.'))
        form.addRow(self.btn('Manage language packs...',self.ocr_packs));buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
        if dlg.exec()!=QDialog.DialogCode.Accepted:return
        language=lang.currentText();resolution=int(dpi.currentText());folder=self.ocr_folder();path=find_data(language,folder)
        if not path:
            needed=missing_models(language,folder)
            if QMessageBox.question(self,APP,'Download optional OCR data: '+', '.join(needed)+'? (Official Tesseract models; no PDF upload.)')!=QMessageBox.StandardButton.Yes:return
            try:self.install_ocr_models(needed)
            except Cancelled:return
            path=find_data(language,folder)
        if not path:raise ValueError('OCR language data not available.')
        indices=[self.index] if scope.currentIndex()==0 else self.selected_pages() if scope.currentIndex()==1 else list(range(len(p.doc)))
        progress=QProgressDialog('Recognizing text...','Cancel',0,len(indices),self);progress.setWindowModality(Qt.WindowModality.ApplicationModal);progress.setMinimumDuration(0);progress.setAutoClose(False);progress.setAutoReset(False);progress.show()
        def tick(n,total,i):
            progress.setMaximum(total);progress.setValue(n);progress.setLabelText('Finishing OCR...' if i is None else f'OCR page {i+1} ({n+1}/{total})');QApplication.processEvents();return not progress.wasCanceled()
        try:
            if persist.isChecked():
                done,skipped,empty=batch_searchable(p,indices,language,path,resolution,tick);self.refresh()
            else:
                done=[];skipped=[];empty=[];cache={}
                for n,i in enumerate(indices):
                    if not tick(n,len(indices),i):raise Cancelled()
                    page=p.doc[i]
                    if skip.isChecked() and has_text(page):skipped.append(i);continue
                    if page.rect.width*page.rect.height*(resolution/72)**2>60_000_000:raise ValueError('Page too large for OCR at this DPI.')
                    tp=page.get_textpage_ocr(language=language,dpi=resolution,full=True,tessdata=path);layer=runs(page,tp)
                    if layer:cache[i]=(layer,True);done.append(i)
                    else:empty.append(i)
                if not tick(len(indices),len(indices),None):raise Cancelled()
                self.layer_cache.update(cache)
            self.set_mode('select');self.render_page();self.statusBar().showMessage(f'OCR: {len(done)} recognized, {len(skipped)} skipped, {len(empty)} no text. '+('Save PDF to retain the layer.' if persist.isChecked() else 'Session only.'),10000)
        except Cancelled:
            self.refresh();self.statusBar().showMessage('OCR cancelled; no partial changes saved.',5000)
        except Exception:
            self.refresh();raise
        finally:progress.close()
    def choose_color(self):
        c=QColorDialog.getColor(QColor.fromRgbF(*self.color),self)
        if c.isValid():self.color=(c.redF(),c.greenF(),c.blueF()); self.color_button.setText(c.name()); self.refresh_color_indicators();self.update_inline_style()
    def choose_text_background(self):
        dlg=QDialog(self);dlg.setWindowTitle('Text background');form=QFormLayout(dlg)
        enabled=QCheckBox('Fill behind new text');enabled.setChecked(self.text_background is not None)
        color=[self.text_background or (1,1,1)];button=QPushButton(QColor.fromRgbF(*color[0]).name())
        def choose():
            c=QColorDialog.getColor(QColor.fromRgbF(*color[0]),dlg)
            if c.isValid():color[0]=(c.redF(),c.greenF(),c.blueF());button.setText(c.name());enabled.setChecked(True)
        button.clicked.connect(choose);opacity=QSpinBox();opacity.setRange(0,100);opacity.setValue(round(self.text_background_opacity*100));opacity.setSuffix('%')
        form.addRow(enabled);form.addRow('Color',button);form.addRow('Opacity',opacity)
        dims=[]
        for label,value in zip(('Minimum width','Minimum height'),self.text_background_min_size):
            spin=QDoubleSpinBox();spin.setRange(0,1000);spin.setDecimals(1);spin.setSuffix(' mm');spin.setSpecialValueText('Auto');spin.setValue(value*25.4/72);form.addRow(label,spin);dims.append(spin)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            self.text_background=color[0] if enabled.isChecked() else None;self.text_background_opacity=opacity.value()/100;self.text_background_min_size=tuple(spin.value()*72/25.4 for spin in dims)
            self.text_bg_button.setText('Background: '+(QColor.fromRgbF(*color[0]).name() if self.text_background is not None else 'none'));self.update_inline_style()
    def choose_shape_style(self):
        dlg=QDialog(self);dlg.setWindowTitle('Shape style');form=QFormLayout(dlg);values=[]
        for name,current,default in [('Fill',self.shape_fill,(1,1,1)),('Outline',self.shape_stroke,(.267,.447,.769))]:
            on=QCheckBox(name);on.setChecked(current is not None);value=[current if current is not None else default];button=QPushButton(QColor.fromRgbF(*value[0]).name())
            def choose(checked=False,v=value,b=button,cbox=on):
                c=QColorDialog.getColor(QColor.fromRgbF(*v[0]),dlg)
                if c.isValid():v[0]=(c.redF(),c.greenF(),c.blueF());b.setText(c.name());cbox.setChecked(True)
            button.clicked.connect(choose);form.addRow(on,button);values.append((on,value))
        width=QDoubleSpinBox();width.setRange(.3,20);width.setValue(self.shape_width);width.setSuffix(' pt');form.addRow('Outline width',width)
        opacity=QSpinBox();opacity.setRange(5,100);opacity.setValue(round(self.shape_opacity*100));opacity.setSuffix('%');form.addRow('Opacity',opacity)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);form.addRow(buttons)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            fill,stroke=[v[0] if on.isChecked() else None for on,v in values]
            if fill is None and stroke is None:self.statusBar().showMessage('Choose fill or outline.',4000);return
            self.shape_fill=fill;self.shape_stroke=stroke;self.shape_width=width.value();self.shape_opacity=opacity.value()/100;self.refresh_color_indicators()
    @contextmanager
    def _preserve_object_view(self):
        if self._object_view_depth:
            yield
            return
        state=self._inline_scroll_position();doc=self.pdf;layout=self.read_layout
        self._object_view_depth+=1;self.resize_timer.stop();self.read_timer.stop()
        try:
            yield
        finally:
            try:
                self.resize_timer.stop()
                if self.pdf is doc and self.read_layout==layout:
                    self._restore_inline_scroll(state,settle=True)
            finally:
                self.resize_timer.stop()
                self._object_view_depth-=1

    def apply_region(self,rect):
        p=self.need(); c=self.copy_canvas(); page=p.doc[self.index]; sx=page.rect.width/c.width(); sy=page.rect.height/c.height(); r=fitz.Rect(rect.left()*sx,rect.top()*sy,(rect.right()+1)*sx,(rect.bottom()+1)*sy)*page.derotation_matrix; mode=self.mode; i=self.index
        if mode=='figure_copy':
            from figure_dialog import FigureDialog
            FigureDialog(self,p.doc,i,r).exec();return
        if mode=='text':self.start_add(r.tl);return
        if mode=='replace':
            txt=self.text.toPlainText()
            if not txt.strip():raise ValueError('Enter replacement text in the ribbon.')
            p.text(i,r,txt,self.font_size_spin.value(),self.color,replace=mode=='replace')
        elif mode in ('image','stamp','signature','signature_once'):
            with self._preserve_object_view():
                source_svg=None;path=None;registration=None;handwriting=False
                if mode=='signature_once':
                    from signature_dialog import SignatureDialog
                    dlg=SignatureDialog(self,one_time=True)
                    if dlg.exec()!=QDialog.DialogCode.Accepted or not dlg.result:return
                    source_svg=dlg.result
                elif mode=='image': path,_=QFileDialog.getOpenFileName(self,'Image or signature','',IMAGE_FILTER)
                elif mode=='signature':
                    pending=getattr(self,'_pending_handwriting',None)
                    if pending is None or pending[0] is not p:return
                    _,path,source_svg,registration=pending;handwriting=True
                else:path=self.manage_templates(choose=True)
                if not path and source_svg is None:return
                if self.multi_read():self.activate_read(i)
                original_doc=p.doc
                try:
                    key=add_object(p,i,r,path,source_svg=source_svg,opacity=self.stamp_opacity.value()/100 if mode=='stamp' else 1.0,remove_white=mode=='stamp' and self.stamp_white.isChecked())
                finally:
                    # The temporary image-resource page invalidates MuPDF Page
                    # objects on every canvas, even on other visible pages.
                    if p.doc is original_doc and self.multi_read():
                        for j,other in self.read_canvases.items():
                            if other.page is not None:other.page=p.doc[j]
                    elif p.doc is not original_doc:self.refresh(preserve_read_position=True)
                self.refresh_moved_page();self.select_image_object(key)
                if registration is not None:
                    try:self.write_signature_template(registration,source_svg)
                    except OSError as e:
                        QMessageBox.warning(self,APP,'Signature inserted, but registration failed: '+str(e));return
                self.statusBar().showMessage(('Signature inserted and registered.' if registration is not None else 'Signature inserted.') if handwriting else 'One-time signature placed (not registered).' if mode=='signature_once' else 'Image placed. Use Save as signature… to reuse it.',6000)
            return
        elif mode in ('shape_rect','shape_ellipse'):
            key=add_shape(p,i,r,'rectangle' if mode=='shape_rect' else 'ellipse',self.shape_fill,self.shape_stroke,self.shape_width,self.shape_opacity);self.refresh_moved_page();self.select_image_object(key);return
        elif mode=='black_mask':
            add_mask(p,i,r);self.refresh_moved_page();self.statusBar().showMessage('Reversible mask added. Use Confidential export before sharing.',6000);return
        elif mode=='redact':
            if QMessageBox.question(self,APP,'Remove text and covered image/graphics from this area?')!=QMessageBox.StandardButton.Yes:return
            p.redact(i,r)
        elif mode=='crop':p.crop(i,r)
        elif mode in ('highlight','rectangle','note'):p.annotate(i,r,mode,self.text.toPlainText(),color=self.tool_mark_colors.get(mode,self.tool_mark_colors['rectangle']),opacity=self.opacity.value()/100,width=self.line_width.value())
        else:return
        if mode=='crop':self.refresh(preserve_read_position=True)
        else:self.refresh_moved_page()
        self.statusBar().showMessage('Edit applied. Save to write changes.',4000)
    def stamp_dir(self):
        folder=(self.portable if self.portable is not None else Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)))/'stamps'; folder.mkdir(parents=True,exist_ok=True); return folder
    def signature_dir(self):
        folder=self.stamp_dir().parent/'signatures';folder.mkdir(parents=True,exist_ok=True);return folder
    def handwriting_sign(self):
        try:return self._handwriting_sign()
        finally:self.action_map['signature'].setChecked(self.mode=='signature')
    def _handwriting_sign(self):
        from signature_dialog import SignatureDialog
        p=self.need()
        with self._preserve_object_view():
            dlg=SignatureDialog(self,registered_picker=lambda:self.manage_templates(choose=True,kind='signature'))
            if dlg.exec()!=QDialog.DialogCode.Accepted:return
            path=dlg.registered_path;svg=None if path else dlg.result
            if not path and not svg:return
            dst=None
            if not path and dlg.register_on_insert:
                name,ok=QInputDialog.getText(self,'Register handwriting / signature','Template name',text=Path(dlg.photo_path).stem if dlg.photo_path else 'Signature')
                if not ok:return
                dst=self.template_destination(name,'.svg','signature')
                if dst.exists() and QMessageBox.question(self,APP,'Replace existing template?')!=QMessageBox.StandardButton.Yes:return
            self.set_mode('signature')
            if self.mode!='signature':return
            self._pending_handwriting=(p,path,svg,dst)
            self.statusBar().showMessage('Drag a rectangle on the PDF to insert. Esc cancels.',8000)
    def write_signature_template(self,dst,data):
        fd,tmp=tempfile.mkstemp(prefix='.signature-',suffix='.tmp',dir=dst.parent)
        try:
            with os.fdopen(fd,'wb') as out:out.write(data)
            os.replace(tmp,dst)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    def register_signature(self):
        with self._preserve_object_view():
            box=QMessageBox(self);box.setWindowTitle('Register signature');box.setText('How would you like to register your signature?');box.setInformativeText('Create a smooth vector signature from a photo or use an existing image / SVG unchanged.')
            vector=box.addButton('Photo to Vector Signature',QMessageBox.ButtonRole.AcceptRole);raw=box.addButton('Register as is…',QMessageBox.ButtonRole.ActionRole);box.addButton(QMessageBox.StandardButton.Cancel);decorate_button(vector,'signature',True);decorate_button(raw,'image');box.setDefaultButton(vector);box.exec()
            if box.clickedButton() is vector:return self.photo_signature()
            if box.clickedButton() is raw:return self._register_stamp(kind='signature')
    def register_stamp(self):
        with self._preserve_object_view():return self._register_stamp()
    def _register_stamp(self,kind='stamp'):
        path,_=QFileDialog.getOpenFileName(self,'Register '+kind,'',IMAGE_FILTER)
        if not path:return
        image_data(path)  # validate before copying
        name,ok=QInputDialog.getText(self,'Register template','Template name',text=Path(path).stem)
        if not ok:return
        dst=self.template_destination(name,Path(path).suffix.lower(),kind)
        if dst.exists() and QMessageBox.question(self,APP,'Replace existing template?')!=QMessageBox.StandardButton.Yes:return
        if Path(path).resolve()!=dst.resolve():shutil.copy2(path,dst)
        self.statusBar().showMessage('Template registered',4000)
    def photo_signature(self):
        from signature_dialog import SignatureDialog
        with self._preserve_object_view():
            dlg=SignatureDialog(self)
            if dlg.exec()!=QDialog.DialogCode.Accepted or not dlg.result:return
            name,ok=QInputDialog.getText(self,'Register vector signature','Template name',text=Path(dlg.photo_path).stem if dlg.photo_path else 'Signature')
            if not ok:return
            dst=self.template_destination(name,'.svg','signature')
            if dst.exists() and QMessageBox.question(self,APP,'Replace existing template?')!=QMessageBox.StandardButton.Yes:return
            fd,tmp=tempfile.mkstemp(prefix='.signature-',suffix='.tmp',dir=dst.parent)
            try:
                with os.fdopen(fd,'wb') as out:out.write(dlg.result)
                os.replace(tmp,dst)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            self.statusBar().showMessage('Vector signature registered. Choose it from Saved signatures.',6000)
    def save_selected_signature(self):
        c=self.copy_canvas();key=c.object_key
        if c.page is None or key is None:
            raise ValueError('Select an inserted signature or image first.')
        with self._preserve_object_view():
            page=self.need().doc[c.page.number]
            vector=template_vector(page,key);data=vector if vector is not None else template_png(page,key)
            name,ok=QInputDialog.getText(self,self.tr_ui('Save as signature…'),self.tr_ui('Template name'),text=get_object(page,key).info.get('content') or 'Signature')
            if not ok:return
            dst=self.template_destination(name,'.svg' if vector is not None else '.png','signature')
            if dst.exists() and QMessageBox.question(self,APP,self.tr_ui('Replace existing template?'))!=QMessageBox.StandardButton.Yes:return
            # Atomic replacement; never overwrite a user's template with a partial write.
            fd,tmp=tempfile.mkstemp(prefix='.signature-',suffix='.tmp',dir=dst.parent)
            try:
                with os.fdopen(fd,'wb') as out:out.write(data)
                os.replace(tmp,dst)
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            self.statusBar().showMessage(self.tr_ui('Signature saved for reuse'),5000)

    def template_destination(self,name,suffix,kind='stamp'):
        name=name.strip()
        if not name or name in ('.','..') or any(c in name for c in '/\\:*?"<>|') or name.endswith('.'):
            raise ValueError('Invalid template name.')
        return (self.signature_dir() if kind=='signature' else self.stamp_dir())/(name+suffix)
    def manage_templates(self,choose=False,kind='stamp'):
        with self._preserve_object_view():return self._manage_templates(choose,kind)
    def _manage_templates(self,choose=False,kind='stamp'):
        dlg=QDialog(self); dlg.setWindowTitle(('Choose ' if choose else 'Manage ')+('signature' if kind=='signature' else 'stamp')+' templates'); dlg.resize(460,440); layout=QVBoxLayout(dlg); items=QListWidget(); items.setIconSize(QSize(100,64)); layout.addWidget(items)
        legacy=None
        if kind=='signature':
            legacy=QCheckBox('Show legacy / stamp templates');legacy.setChecked(not any(p.is_file() and p.suffix.lower() in SUFFIXES for p in self.signature_dir().iterdir()));layout.addWidget(legacy)
        def reload():
            items.clear()
            paths=sorted(self.signature_dir().iterdir()) if kind=='signature' else sorted(self.stamp_dir().iterdir())
            if legacy is not None and legacy.isChecked():paths+=sorted(self.stamp_dir().iterdir())
            for path in paths:
                if not path.is_file() or path.suffix.lower() not in SUFFIXES:continue
                try:
                    data,_,_=image_data(path); pm=QPixmap(); pm.loadFromData(data); icon=QIcon(pm)
                except Exception:continue
                item=QListWidgetItem(icon,path.stem+'  ('+path.suffix[1:].upper()+')'+('  [Legacy / stamp]' if kind=='signature' and path.parent==self.stamp_dir() else '')); item.setData(Qt.ItemDataRole.UserRole,str(path)); items.addItem(item)
            if items.count():items.setCurrentRow(0)
        def current():
            item=items.currentItem(); return Path(item.data(Qt.ItemDataRole.UserRole)) if item else None
        def register():
            (self.register_signature if kind=='signature' else self.register_stamp)();reload()
        def rename():
            path=current()
            if not path:return
            name,ok=QInputDialog.getText(dlg,'Rename template','Name',text=path.stem)
            if ok:
                dst=self.template_destination(name,path.suffix,'signature' if path.parent==self.signature_dir() else 'stamp')
                if dst!=path and dst.exists():raise ValueError('Template already exists.')
                path.rename(dst); reload()
        def remove():
            path=current()
            if path and QMessageBox.question(dlg,APP,'Delete template? Existing PDF placements will remain.')==QMessageBox.StandardButton.Yes:path.unlink(); reload()
        h=QHBoxLayout()
        if legacy is not None:legacy.toggled.connect(lambda _:reload())
        for label,fn in [('Register',register),('Rename',rename),('Delete',remove)]:h.addWidget(self.btn(label,fn))
        layout.addLayout(h)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel if choose else QDialogButtonBox.StandardButton.Close)
        buttons.accepted.connect(dlg.accept); buttons.rejected.connect(dlg.reject); layout.addWidget(buttons)
        if choose:items.itemDoubleClicked.connect(lambda item:dlg.accept())
        reload(); result=dlg.exec()
        return str(current()) if choose and result==QDialog.DialogCode.Accepted and current() else None
    def refresh_moved_page(self):
        if self.multi_read():self.refresh_read_annotation(self.index);return
        self.layer_cache.pop(self.index,None)
        page=self.pdf.doc[self.index];item=self.pages.item(self.index)
        if item is not None:item.setIcon(QIcon(pixmap(page,min(100/page.rect.width,132/page.rect.height))))
        self.render_page();self.title()
    def reselect_moved_text(self,run,expected):
        canvas=self.copy_canvas();delta=expected-run['origin'];targets=[(c['c'],c['origin']+delta) for c in run['chars'] if not c.get('synthetic')]; selected=[]
        for item in canvas.items:
            c=item[2]
            if not c.get('synthetic') and any(c['c']==value and abs(c['origin']-point)<.06 for value,point in targets):selected.append(item)
        # Synthetic spaces are absent from native glyph matching but must be
        # restored between matched glyphs for subsequent unmodified drags.
        if selected and len({i for i,j,c in selected})==1:
            i=selected[0][0];lo=min(j for _,j,c in selected);hi=max(j for _,j,c in selected)
            keys={item[:2] for item in selected}
            candidate=[item for item in canvas.items if item[0]==i and lo<=item[1]<=hi]
            if all(item[:2] in keys or item[2].get('synthetic') for item in candidate):selected=candidate
        canvas.selection=selected;canvas.update()
    def delete_selected_text(self):
        if self.workspace!='edit':return
        from text_layer import delete_native_text
        canvas=self.copy_canvas()
        if self.multi_read() and canvas.page is not None:self.index=canvas.page.number
        if canvas.ocr:raise ValueError('OCR text cannot be deleted as native text.')
        run=movable_run(canvas.runs,canvas.selection)
        if run is None:raise ValueError('Select a native text unit first.')
        p=self.need();doc=p.doc
        try:delete_native_text(p,self.index,run)
        except ValueError as e:
            if p.doc is not doc:self.refresh(preserve_read_position=True)
            self.statusBar().showMessage(str(e),8000);return
        self.refresh_moved_page();self.update_properties_visibility();self.statusBar().showMessage('Text deleted. Undo to restore.',5000)
    def move_text_run(self,run,delta):
        if self.workspace!='edit':return
        expected=run['origin']+delta;p=self.need();doc=p.doc
        try: used=move_text(p,self.index,run,delta.x,delta.y)
        except (NativeMoveUnavailable, ValueError) as e:
            if p.doc is not doc:self.refresh(preserve_read_position=True)
            self.statusBar().showMessage(str(e),8000);self.copy_canvas().update();return
        self.refresh_moved_page();self.reselect_moved_text(run,expected);canvas=self.copy_canvas();canvas.smart_move=self.mode=='smart_select' and bool(canvas.selection);self.update_properties_visibility();canvas.update();self.statusBar().showMessage('Text moved: '+used,5000)
    def align_selected(self,mode):
        p=self.need();page=p.doc[self.index];margin=self.align_margin.value()*72/25.4
        if self.mode=='objects' and self.copy_canvas().object_key:
            c=self.copy_canvas();self.index=c.page.number;page=p.doc[self.index]
            key=c.object_key;r=get_object(page,key).rect*page.rotation_matrix
            self.move_image(key,aligned_rect(r,page.rect,mode,margin=margin)*page.derotation_matrix);return
        if self.workspace!='edit':return
        canvas=self.copy_canvas()
        if self.multi_read() and canvas.page is not None:self.index=canvas.page.number;page=p.doc[self.index]
        run=movable_run(canvas.runs,canvas.selection) if not canvas.ocr else None
        if run is None:raise ValueError('Select contiguous native text or an image first.')
        target=aligned_rect(run['box'],page.rect*page.derotation_matrix,mode,margin=margin);expected=run['origin']+target.tl-run['box'].tl;doc=p.doc
        try:used=move_text(p,self.index,run,align=mode,margin=margin)
        except (NativeMoveUnavailable, ValueError) as e:
            if p.doc is not doc:self.refresh(preserve_read_position=True)
            self.statusBar().showMessage(str(e),8000);self.copy_canvas().update();return
        self.refresh_moved_page();self.reselect_moved_text(run,expected);canvas=self.copy_canvas();canvas.smart_move=self.mode=='smart_select' and bool(canvas.selection);self.update_properties_visibility();canvas.update();self.statusBar().showMessage('Text aligned: '+used,5000)
    def image_selected(self,key):
        if not hasattr(self,'object_info'):return
        c=self.copy_canvas();found=next(((r,n) for k,r,n in c.objects if k==key),None)
        r=found[0]*c.rotation if found else None
        if hasattr(self,'save_signature_button'):
            self.save_signature_button.setEnabled(bool(found and c.page is not None and str(key).startswith('BPImage-')));self.save_signature_button.setVisible(self.save_signature_button.isEnabled())
        self.object_opacity_button.setVisible(bool(found and str(key).startswith('BPImage-')))
        self.object_info.setText(f'{found[1]} | {r.width*25.4/72:.1f} x {r.height*25.4/72:.1f} mm' if found else 'No object selected')
        if self.mode=='objects':self.update_properties_visibility()
    def adjust_stamp_opacity(self):
        p=self.need();c=self.copy_canvas();key=c.object_key
        if not key or not str(key).startswith('BPImage-'):return
        i=c.page.number;page=p.doc[i];old=object_opacity(page,key)
        dlg=QDialog(self);dlg.setWindowTitle('Stamp opacity');layout=QVBoxLayout(dlg)
        slider=QSlider(Qt.Orientation.Horizontal);slider.setRange(0,100);slider.setValue(round(old*100));label=QLabel(str(slider.value())+'%');layout.addWidget(label);layout.addWidget(slider)
        # Preview on an independent PDF so Cancel never changes the document or Undo history.
        preview=QLabel();layout.addWidget(preview)
        clone=fitz.open(stream=p.snapshot(),filetype='pdf')
        def render(v):
            from image_objects import _set_opacity
            pg=clone[i];a=get_object(pg,key);_set_opacity(clone,a,v/100);pg=clone.reload_page(pg)
            clip=(get_object(pg,key).rect*pg.rotation_matrix)&pg.rect
            scale=min(2,440/max(clip.width,clip.height));pix=pg.get_pixmap(matrix=fitz.Matrix(scale,scale),clip=clip)
            pm=QPixmap();pm.loadFromData(pix.tobytes('png'));preview.setPixmap(pm);label.setText(str(v)+'%')
        slider.valueChanged.connect(render);render(slider.value())
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons)
        try:accepted=dlg.exec()==QDialog.DialogCode.Accepted
        finally:clone.close()
        if accepted and abs(slider.value()/100-old)>0.0001:
            set_object_opacity(p,i,key,slider.value()/100);self.refresh_moved_page();self.select_image_object(key)

    def image_geometry(self):
        p=self.need();c=self.copy_canvas();key=c.object_key
        if c.page is not None:self.index=c.page.number
        if not key:raise ValueError('Select an image in Move / resize object mode.')
        page=p.doc[self.index]; r=get_object(page,key).rect*page.rotation_matrix; units=25.4/72
        dlg=QDialog(self); dlg.setWindowTitle('Image size / position'); layout=QVBoxLayout(dlg); form=QFormLayout(); controls=[]
        for label,value,limit in [('Left',r.x0,page.rect.width),('Top',r.y0,page.rect.height),('Width',r.width,page.rect.width),('Height',r.height,page.rect.height)]:
            spin=QDoubleSpinBox(); spin.setDecimals(2); spin.setSuffix(' mm'); spin.setRange(.36 if label in ('Width','Height') else 0,limit*units); spin.setValue(value*units); controls.append(spin); form.addRow(label,spin)
        layout.addLayout(form); lock=QCheckBox('Keep aspect ratio'); lock.setChecked(not is_shape(get_object(page,key))); layout.addWidget(lock); ratio=r.width/r.height
        def sync(source,target,scale):
            if lock.isChecked():
                target.blockSignals(True); target.setValue(source.value()*scale); target.blockSignals(False)
        x,y,w,h=controls; w.valueChanged.connect(lambda _:sync(w,h,1/ratio)); h.valueChanged.connect(lambda _:sync(h,w,ratio))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons)
        if dlg.exec()==QDialog.DialogCode.Accepted:
            a,b,c,d=[v.value()/units for v in controls]; new=fitz.Rect(a,b,a+c,b+d)*page.derotation_matrix; self.move_image(key,new)
    def move_image(self,key,r):
        p=self.need();c=self.copy_canvas();doc=p.doc
        if c.page is not None:self.index=c.page.number
        try:move_object(p,self.index,key,r)
        except Exception:
            if p.doc is not doc:self.refresh(preserve_read_position=True)
            raise
        with self._preserve_object_view():
            self.refresh_moved_page();c=self.copy_canvas();c.object_key=key;self.image_selected(key);c.setFocus();c.update()
    def remove_selected_image(self,key=None):
        c=self.copy_canvas();key=key or c.object_key
        if c.page is not None:self.index=c.page.number
        if not key:raise ValueError('Select an image in Move / resize object mode.')
        delete_object(self.need(),self.index,key); self.refresh_moved_page();self.image_selected(None)
    def numbers(self):
        self.need().page_numbers(); self.refresh()
    def forms(self):
        p=self.need(); page=p.doc[self.index]; ws=list(page.widgets() or [])
        if not ws:raise ValueError('No PDF form fields on this page.')
        labels=[f'{w.field_name} ({w.field_type_string}) [{w.xref}]' for w in ws]; label,ok=QInputDialog.getItem(self,'Fill form','Field',labels,0,False)
        if not ok:return
        w=ws[labels.index(label)]
        if w.field_type not in (fitz.PDF_WIDGET_TYPE_TEXT,fitz.PDF_WIDGET_TYPE_COMBOBOX,fitz.PDF_WIDGET_TYPE_LISTBOX):raise ValueError('This version supports text and choice fields only.')
        val,ok=QInputDialog.getText(self,'Fill form',w.field_name,text=str(w.field_value or ''))
        if ok:p.form(self.index,w.xref,val); self.refresh()
    def find_text(self):
        p=self.need(); text,ok=QInputDialog.getText(self,'Find text','Search text')
        if not ok or not text:return
        hits=[(i,len(page.search_for(text))) for i,page in enumerate(p.doc)]; hits=[x for x in hits if x[1]]
        if not hits:raise ValueError('No match.')
        labels=[f'Page {i+1} - {n} match(es)' for i,n in hits]; label,ok=QInputDialog.getItem(self,'Search results','Go to page',labels,0,False)
        if ok:
            i=hits[labels.index(label)][0];self.select_page(i);boxes=p.doc[i].search_for(text);c=self.read_canvases.get(i) if self.multi_read() else self.canvas
            if self.multi_read():self.load_read_page(i);self.activate_read(i)
            if c is not None:c.selection=[item for item in c.items if any(b.contains((item[2]['box'].tl+item[2]['box'].br)/2) for b in boxes)];c.update()
    def compare(self):
        a,_=QFileDialog.getOpenFileName(self,'Before PDF','','PDF (*.pdf)');
        if not a:return
        b,_=QFileDialog.getOpenFileName(self,'After PDF','','PDF (*.pdf)');
        if not b:return
        with fitz.open(a) as before, fitz.open(b) as after:
            d=QDialog(self); d.setWindowTitle('PDF comparison'); d.resize(1100,800); l=QVBoxLayout(d)
            nav=QHBoxLayout(); nav.addWidget(QLabel('Page')); n=QSpinBox(); n.setRange(1,max(len(before),len(after))); nav.addWidget(n); nav.addStretch(); l.addLayout(nav)
            h=QHBoxLayout(); views=[]
            for name in ('Before','After'):
                col=QVBoxLayout(); col.addWidget(QLabel(name)); scroll=QScrollArea(); scroll.setAlignment(Qt.AlignmentFlag.AlignCenter); v=QLabel(); v.setAlignment(Qt.AlignmentFlag.AlignCenter); scroll.setWidget(v); col.addWidget(scroll); h.addLayout(col); views.append(v)
            l.addLayout(h,3)
            def update(v):
                for doc,label in zip((before,after),views):
                    if v>len(doc):label.setText('No page'); label.setFixedSize(420,250)
                    else:
                        page=doc[v-1]; pm=pixmap(page,min(450/page.rect.width,540/page.rect.height)); label.setPixmap(pm); label.setFixedSize(pm.size())
            n.valueChanged.connect(update); update(1)
            txt=QPlainTextEdit(compare_text(a,b)); txt.setReadOnly(True); l.addWidget(QLabel('Text differences (- removed / + added)')); l.addWidget(txt,1); close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close); close.rejected.connect(d.reject); l.addWidget(close); d.exec()
    def confidential_export(self):
        p=self.need()
        n=mask_count(p.doc)
        if not n:raise ValueError('Add at least one reversible Black mask first.')
        msg=f'{n} black mask(s) on {len(p.doc)} page(s). Export creates a NEW image-only PDF with masks permanently burned into the pixels. All text selection, links, forms, signatures and interactive annotations are lost in the copy. The working PDF stays unchanged.'
        if QMessageBox.question(self,'Confidential export',msg)!=QMessageBox.StandardButton.Yes:return
        dpi,ok=QInputDialog.getItem(self,'Confidential export','Resolution (DPI)',['150','200','300','400','600'],2,False)
        if not ok:return
        suggested=str(p.path.with_name(p.path.stem+'_redacted.pdf')) if p.path else 'Redacted.pdf'
        path,_=QFileDialog.getSaveFileName(self,'Save confidential copy',suggested,'PDF (*.pdf)')
        if not path:return
        if not path.lower().endswith('.pdf'):path+='.pdf'
        if any(same_path(t.pdf.path,path) for w in Window.instances for t in w.documents):raise ValueError('Choose a new filename, not a PDF already open.')
        progress=QProgressDialog('Rendering redacted copy...','Cancel',0,len(p.doc),self);progress.setWindowModality(Qt.WindowModality.WindowModal);progress.setMinimumDuration(0)
        def tick(i,total):
            progress.setValue(i);QApplication.processEvents()
            if progress.wasCanceled():raise ValueError('Confidential export cancelled.')
        try:export_secure(p,path,int(dpi),tick);progress.setValue(len(p.doc))
        finally:progress.close()
        QMessageBox.information(self,'Confidential export','Image-only disclosure copy saved. Original working document is unchanged. Review the exported pages before sharing.')
    def export(self):
        p=self.need(); path,_=QFileDialog.getSaveFileName(self,'Export PNG','','PNG (*.png)')
        if path:p.doc[self.index].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(path if path.lower().endswith('.png') else path+'.png')
    def compress(self):
        files,_=QFileDialog.getOpenFileNames(self,'Select PDFs','','PDF (*.pdf)')
        if not files:return
        out=QFileDialog.getExistingDirectory(self,'Output directory')
        if not out:return
        results=[]
        for file in files:
            dst=Path(out)/(Path(file).stem+'_optimized.pdf')
            if dst.exists():results.append(f'Skipped existing: {dst.name}'); continue
            try:
                with fitz.open(file) as doc:
                    if doc.needs_pass:raise ValueError('Encrypted PDF')
                    from save_safety import signed_pdf_policy
                    if signed_pdf_policy(doc):raise ValueError('Skipped: digitally signed PDF')
                    if preview_print_fonts(doc):raise ValueError('Read-only: Preview / Print fonts')
                    doc.save(dst,garbage=4,deflate=True)
                results.append(f'{dst.name}: {Path(file).stat().st_size:,} -> {dst.stat().st_size:,} bytes')
            except Exception as e:results.append(f'{Path(file).name}: {e}')
        QMessageBox.information(self,APP,'\n'.join(results))

class StudioApplication(QApplication):
    window=None
    pending=[]
    update_closing=False
    def close_for_update(self):
        windows=list(Window.instances)
        count=sum(len(w.documents) for w in windows)
        prompt=f'Close all {count} open PDF(s) and install the update?\nYou will be asked to save any unsaved changes.'
        if count and QMessageBox.question(self.window,DISPLAY_NAME,prompt,
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel,QMessageBox.StandardButton.Cancel)!=QMessageBox.StandardButton.Yes:return False
        self.update_closing=True
        try:
            for w in windows:
                if not w.prepare_close_documents():return False
            controller=getattr(self,'update_controller',None)
            if sys.platform in ('win32','darwin') and controller and controller.pending:
                try:controller.launch_pending(preclose=True)
                except Exception as exc:QMessageBox.warning(self.window,DISPLAY_NAME,str(exc));return False
            for w in windows:w._update_close_approved=True
            for w in windows:
                if not w.close():return False
            return not Window.instances
        finally:
            if Window.instances:
                self.update_closing=False
                for w in Window.instances:w._update_close_approved=False
    def event(self,e):
        if e.type()==QEvent.Type.FileOpen:
            path=e.file()
            if path and path.lower().endswith('.pdf'):
                w=self.activeWindow();w=w if isinstance(w,Window) else next(iter(Window.instances),None)
                if w:QTimer.singleShot(0,lambda:w.safe(lambda:w.open(path)))
                else:self.pending.append(path)
                return True
        return super().event(e)

def main():
    probe=os.environ.pop(PROBE,'')=='1'
    app=StudioApplication(sys.argv); app.setApplicationName(DEV_NAME if is_dev() else APP); app.setOrganizationName('Bayspair'); app.setStyle('Fusion'); app.setStyleSheet(STYLE); app.setWindowIcon(QIcon(str(ROOT/'icon.png'))); app.button_polish=ButtonPolish(app); app.installEventFilter(app.button_polish)
    router=None
    if sys.platform=='win32' and getattr(sys,'frozen',False) and not probe:
        from instance_router import InstanceRouter
        router=InstanceRouter(app)
        try:role=router.start([v for v in sys.argv[1:] if v.lower().endswith('.pdf')])
        except Exception as exc:QMessageBox.warning(None,DISPLAY_NAME,str(exc));return
        if role!='primary':
            if role=='busy':QMessageBox.information(None,DISPLAY_NAME,'The editor is closing or updating. Please reopen the PDF after the update finishes.')
            return
    app.instance_router=router
    w=Window(); app.window=w
    if probe:w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True)
    w.show()
    paths=app.pending+[v for v in sys.argv[1:] if v.lower().endswith('.pdf')]
    if paths:QTimer.singleShot(0,lambda:[w.safe(lambda p=p:w.open(p)) for p in paths])
    app.update_controller=None if is_dev() else UpdateController(app,w.settings)
    if probe and app.update_controller:
        app.update_controller.timer.stop()
        if sys.platform=='darwin' and getattr(sys,'frozen',False):
            from mac_pdf_default import check_api,current_default,log
            try:check_api();current_default()
            except Exception as exc:
                log('Frozen association self-test failed: '+repr(exc));traceback.print_exc();sys.exit(1)
    elif app.update_controller and app.update_controller.kind in ('windows-installer','macos'):QTimer.singleShot(1600,w.offer_pdf_default)
    if os.environ.get(MARKER):
        def startup_ready():
            mark_started(VERSION)
            if probe:app.quit()
        QTimer.singleShot(1000,startup_ready)
    code=app.exec()
    if router:router.close()
    try:
        if app.update_controller:app.update_controller.launch_pending()
    except Exception as exc:
        QMessageBox.warning(None,DISPLAY_NAME,str(exc))
    sys.exit(code)
if __name__=='__main__':main()
