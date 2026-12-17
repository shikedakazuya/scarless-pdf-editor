# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Qt smoke test, executed on the target computer before packaging."""
import os, sys, tempfile
from contextlib import ExitStack
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import pymupdf as f
from PySide6.QtCore import QPointF, QPoint, QEvent, QSettings
from PySide6.QtGui import QWheelEvent, QMouseEvent
from app import StudioApplication, Window, APP, STYLE
from engine import PDF
from image_objects import add_object, list_objects
from test_image_objects import SVG

app=StudioApplication([]); app.setApplicationName(APP); app.setOrganizationName('Bayspair'); app.setStyleSheet(STYLE)
# The build smoke test must not modify preferences of the installed application.
settings_tmp=tempfile.TemporaryDirectory()
Window.make_settings=lambda self:QSettings(str(Path(settings_tmp.name)/'test.ini'),QSettings.Format.IniFormat)
w=Window(); app.window=w; w.safe=lambda fn:fn(); w.show(); app.processEvents()
# QWidget.size() must remain callable; the font-size widget has its own name.
assert callable(w.size) and w.size().width()>0
assert w.font_size_spin.value()>0
# Catch accidental overrides of Qt API names on the actual target Qt version.
from PySide6.QtWidgets import QMainWindow
intentional_overrides={'resizeEvent','closeEvent','dragEnterEvent','dropEvent','eventFilter'}
qt_names=set(dir(QMainWindow))
# Inspect only names declared by the app, not signal instances injected by Shiboken.
import ast
window_ast=next(n for n in ast.parse(Path(__file__).with_name('app.py').read_text(encoding='utf-8')).body if isinstance(n,ast.ClassDef) and n.name=='Window')
method_names={n.name for n in window_ast.body if isinstance(n,ast.FunctionDef) and not n.name.startswith('_')}
attribute_names={n.attr for n in ast.walk(window_ast) if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='self' and isinstance(n.ctx,ast.Store)}
assert not ((method_names-intentional_overrides)&qt_names), ('Qt method collision', (method_names-intentional_overrides)&qt_names)
assert not (attribute_names&qt_names), ('Qt instance attribute collision', attribute_names&qt_names)
for name in ('size','move','render','scroll','actions','find'):
    assert callable(getattr(w,name)), ('Qt API shadowed',name)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel
from toolbar_layout import TOOLBAR_ITEMS, PAGE_TOOLBAR_ITEMS
assert w.main_toolbar.toolButtonStyle()==Qt.ToolButtonStyle.ToolButtonIconOnly
assert not w.header.findChild(QLabel,'BayspairBrand').pixmap().isNull()
from unittest.mock import patch
from PySide6.QtTest import QTest
from PySide6.QtGui import QDesktopServices
with patch.object(QDesktopServices,'openUrl',return_value=True) as website:
    QTest.mouseClick(w.brand_logo,Qt.MouseButton.LeftButton);assert website.call_args.args[0].toString()=='https://bayspair.com/'
# Update notices: mock the already-verified feed, never use the network.
from update_ui import UpdateController
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox
# Default PDF app prompt: mock the native association API on each OS.
# Source builds are not installed apps; fake the managed installation path.
# Never modify the real registry or Launch Services during a smoke test.
if sys.platform in ('win32','darwin'):
    with ExitStack() as stack:
        if sys.platform=='darwin':
            installed=stack.enter_context(patch('mac_pdf_default.installed_bundle',return_value=Path('/Applications/Scarless PDF Editor.app')))
            default=stack.enter_context(patch('mac_pdf_default.is_default',return_value=False))
            accept_label='Set as Default'
        else:
            installed=stack.enter_context(patch('windows_pdf_default.installed_root',return_value=Path('managed/app')))
            default=stack.enter_context(patch('windows_pdf_default.default_executable',return_value=None))
            accept_label='Open Settings'
        open_settings=stack.enter_context(patch.object(w,'open_pdf_default_settings'))
        # Check the actual native-platform button, not just that a dialog opened.
        def choose_default_button(label):
            clicked=[]
            timer=QTimer();timer.setInterval(10)
            def choose():
                box=app.activeModalWidget()
                if isinstance(box,QMessageBox):
                    timer.stop()
                    button=next((b for b in box.buttons() if b.text()==label),None)
                    if button is None:
                        box.reject() # fail clearly rather than hanging the build
                    else:
                        clicked.append(label);button.click()
            timer.timeout.connect(choose);timer.start()
            try:w.offer_pdf_default()
            finally:timer.stop()
            assert clicked==[label], ('PDF association prompt/button missing',sys.platform,label)
        w.settings.remove('association/dont_ask')
        choose_default_button(accept_label);open_settings.assert_called_once()
        if sys.platform=='darwin':
            with patch('mac_pdf_default.log'),patch('mac_pdf_default.is_default',side_effect=RuntimeError('lookup unavailable')):
                choose_default_button('Not now')
            open_settings.assert_called_once()
        choose_default_button('Not now');open_settings.assert_called_once()
        # A non-installed app must not prompt.
        saved_root=installed.return_value;installed.return_value=None
        with patch('app.QMessageBox') as unexpected:
            w.offer_pdf_default();unexpected.assert_not_called()
        installed.return_value=saved_root
        saved_default=default.return_value
        default.return_value=True if sys.platform=='darwin' else str(saved_root.parent/'ScarlessLauncher.exe')
        with patch('app.QMessageBox') as unexpected:
            w.offer_pdf_default();unexpected.assert_not_called()
        default.return_value=saved_default
        choose_default_button("Don't ask again")
        assert w.settings.value('association/dont_ask',False,type=bool)
        with patch('app.QMessageBox') as unexpected:
            w.offer_pdf_default();unexpected.assert_not_called()
        open_settings.assert_called_once()
        w.settings.remove('association/dont_ask')
    if sys.platform=='darwin':
        # Exercise the real dispatch method, without asking macOS to change anything.
        with patch('mac_pdf_default.request_default') as request:
            w.open_pdf_default_settings();request.assert_called_once()
            assert callable(request.call_args.args[0])
            with patch('mac_pdf_default.is_default',return_value=True),patch('app.QMessageBox.information') as success:
                request.call_args.args[0]('');app.processEvents();success.assert_called_once()
                assert not w._association_pending
            with patch.object(w,'_association_failure') as failure,patch('mac_pdf_default.is_default',return_value=False),patch('mac_pdf_default.log'):
                w._verify_pdf_default(5);failure.assert_called_once()
            with patch.object(w,'_association_failure') as failure:
                w.pdf_default_result('denied');failure.assert_called_once_with('denied')
with patch('update_ui.channel',return_value='source'):
    uc=UpdateController(app,w.settings)
uc.timer.stop();uc.kind='windows-portable';app.update_controller=uc
# Update dialogs remain English even if the editor language is Japanese.
old_language=w.settings.value('preferences/language','en');w.settings.setValue('preferences/language','ja')
assert uc.text('Update Now','更新')=='Update Now'
w.settings.setValue('preferences/language',old_language)
assert w.update_notice_button.isHidden()
release={'version':'0.4.42','size':1048576,'notes':'Update notification test'}
w.settings.setValue('updates/last_check',9999999999.)
with patch.object(uc,'check') as check:
    uc.auto_check();check.assert_called_once_with(False) # each startup, not daily
with patch.object(uc,'offer_update') as offer:
    uc.messages.put(('checked',False,b'feed',release));uc.poll();offer.assert_called_once_with(b'feed',release)
assert w.update_notice_button.isVisible() and not w.update_notice_button.icon().pixmap(24,24).isNull()
assert '0.4.42' in w.update_notice_button.toolTip() and '0.4.42' in w.action_map['updates'].text()
# Actual QMessageBox: skip just this version, without downloading.
clicked=[]
def suppress_notice():
    box=app.activeModalWidget()
    if isinstance(box,QMessageBox):
        try:
            next(b for b in box.buttons() if b.text()=='Skip this version').click();clicked.append(True)
        finally:box.done(0)
QTimer.singleShot(0,suppress_notice)
with patch.object(uc,'start_download') as start:
    uc.offer_update(b'feed',release);start.assert_not_called()
assert clicked and not uc.popup_enabled(release)
with patch.object(uc,'offer_update') as offer:
    uc.messages.put(('checked',False,b'feed',release));uc.poll();offer.assert_not_called()
    assert w.update_notice_button.isVisible() # popup suppression is not auto-check suppression
    newer=dict(release,version='0.4.46');uc.messages.put(('checked',False,b'feed',newer));uc.poll();offer.assert_called_once_with(b'feed',newer)
    offer.reset_mock();uc.messages.put(('checked',True,b'feed',release));uc.poll();offer.assert_called_once_with(b'feed',release)
with patch.object(uc,'check') as check:
    w.update_notice_button.click();check.assert_called_once_with(True)
# Prepared update uses a different badge / tooltip and no new automatic prompt.
uc.messages.put(('ready',Path('dummy'),False));uc.poll();assert 'Update ready on quit' in w.update_notice_button.toolTip()
uc.pending=None
uc.messages.put(('checked',False,b'feed',None));uc.poll();assert w.update_notice_button.isHidden()
assert w.action_map['updates'].text()=='Check for updates'
uc.kind='store';uc.available=release;uc.sync_indicator();assert w.update_notice_button.isHidden()
w.settings.remove('updates');w.settings.sync();del app.update_controller;uc.deleteLater();app.processEvents()
# Multi-document update close preflight: cancel leaves every tab and window intact.
extra=Window();extra.add_document(PDF());extra.add_document(PDF());extra.show();app.processEvents()
with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Cancel):
    assert not app.close_for_update()
assert len(extra.documents)==2 and extra in Window.instances
with patch.object(extra,'discard_ok',side_effect=[True,False]):
    assert not extra.prepare_close_documents()
assert len(extra.documents)==2
with patch.object(extra,'discard_ok',return_value=True):extra.close()
w.activateWindow();app.processEvents()

assert w.layout_buttons['continuous'].isChecked() and w.workspace=='view' and w.mode=='view'
assert w.workspace_buttons['view'].isChecked() and not w.workspace_buttons['edit'].isChecked()
assert w.copy_mode_label.text()=='Mode'
assert w.action_map['controls'] in w.menuBar().actions()[0].menu().actions()
assert w.mouse_binding('pan')=='middle:none'
assert w.mouse_matches('move_added',Qt.KeyboardModifier.ControlModifier)
w.settings.setValue('mouse/move_added','ctrl+alt');assert w.mouse_matches('move_added',Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.AltModifier);assert not w.mouse_matches('move_added',Qt.KeyboardModifier.ControlModifier);w.settings.remove('mouse/move_added')
assert w.canvas.text()=='Open or drop a PDF here'
with patch.object(w,'open') as opening:
    QTest.mouseClick(w.canvas,Qt.MouseButton.LeftButton);opening.assert_called_once()
w.add_document(PDF());assert w.workspace=='view' and w.multi_read() and not w.action_map['direct'].isEnabled()
for quality in ('standard','high','ultra'):
    w.settings.setValue('preferences/quality',quality);w.render_page(True);c=w.read_canvases[0];assert not c.pixmap().isNull();assert abs(c.pixmap().deviceIndependentSize().width()-c.width())<=1
w.settings.setValue('preferences/quality','high')
w.fit=False;w.scale=1.7;w.render_page();app.processEvents()
h=w.read_scroll.horizontalScrollBar();v=w.read_scroll.verticalScrollBar();h.setValue(h.maximum()//2);v.setValue(v.maximum()//2);app.processEvents()
view_state=(w.read_scroll.widget(),h.value(),v.value(),w.scale,w.index,w.fit,w.read_layout)
w.workspace_buttons['edit'].click();app.processEvents();assert w.workspace=='edit' and w.action_map['direct'].isEnabled() and w.multi_read() and w.mode=='smart_select'
assert (w.read_scroll.widget(),h.value(),v.value(),w.scale,w.index,w.fit,w.read_layout)==view_state
w.workspace_buttons['view'].click();app.processEvents();assert w.workspace=='view' and w.multi_read()
assert (w.read_scroll.widget(),h.value(),v.value(),w.scale,w.index,w.fit,w.read_layout)==view_state
w.choose_read_layout('spread');app.processEvents();widget=w.read_scroll.widget();w.choose_workspace('edit');app.processEvents();assert w.read_scroll.widget() is widget and w.read_layout=='spread' and w.multi_read();w.choose_workspace('view')
w.choose_read_layout('single');app.processEvents();h=w.page_scroll.horizontalScrollBar();v=w.page_scroll.verticalScrollBar();h.setValue(h.maximum()//2);v.setValue(v.maximum()//2);app.processEvents();state=(h.value(),v.value(),w.scale,w.index,w.fit)
w.choose_workspace('edit');app.processEvents();assert not w.multi_read() and (h.value(),v.value(),w.scale,w.index,w.fit)==state
w.choose_workspace('view');app.processEvents();assert not w.multi_read() and (h.value(),v.value(),w.scale,w.index,w.fit)==state
w.set_mode('direct');assert w.mode=='view'
w.close_pdf()
# Remaining legacy interaction checks explicitly opt in to the Edit workspace
# and single-page default. Test the real View defaults separately below.
w.settings.setValue('preferences/workspace','edit');w.settings.setValue('preferences/layout','single');w.choose_workspace('edit');w.choose_read_layout('single')
assert w.layout_buttons['single'].isChecked()
for k,b in w.layout_buttons.items():assert not b.icon().pixmap(24,24).isNull(),k
for key in TOOLBAR_ITEMS:
    if key!='|':
        a=w.action_map[key]; assert not a.icon().pixmap(24,24).isNull(),key; assert a.toolTip(),key; assert w.main_toolbar.widgetForAction(a) is not None,key
for key in PAGE_TOOLBAR_ITEMS:
    a=w.action_map[key]; assert not a.icon().pixmap(18,18).isNull() and a.toolTip() and w.page_tools.widgetForAction(a) is not None,key
# Test actual raster icon output, not only a non-null QIcon object.
from PySide6.QtWidgets import QToolButton
from PySide6.QtGui import QFontMetrics
from smart_copy import MODES
for bar,keys in [(w.main_toolbar,TOOLBAR_ITEMS),(w.page_tools,PAGE_TOOLBAR_ITEMS)]:
    for key in keys:
        if key=='|':continue
        b=bar.widgetForAction(w.action_map[key]);assert isinstance(b,QToolButton),key
        assert b.toolButtonStyle()==Qt.ToolButtonStyle.ToolButtonIconOnly,key
        image=b.icon().pixmap(24,24).toImage();assert not image.isNull(),key
        assert any(image.pixelColor(x,y).alpha()>0 for y in range(image.height()) for x in range(image.width())),key
assert not w.sidebar_toggle.icon().pixmap(19,19).isNull()
assert not w.windowIcon().pixmap(32,32).isNull()
assert w.copy_mode.count()==len(MODES) and w.copy_mode.isHidden()
assert w.smart_copy_button.text()=='Smart Copy' and w.smart_figure_button.text()=='Smart Figure Copy'
for button in (w.smart_copy_button,w.smart_figure_button,w.color_button,w.text_bg_button):
    assert not button.icon().pixmap(16,16).isNull(), button.text()
    button.ensurePolished();assert button.font().bold(), button.text()
for i,(key,label) in enumerate(MODES):
    button=w.copy_mode_buttons[key];button.click();app.processEvents()
    assert w.copy_mode.currentText()==label and w.copy_mode.currentData()==key
    assert button.isChecked() and sum(b.isChecked() for b in w.copy_mode_buttons.values())==1
    assert button.toolTip()==label and not button.icon().pixmap(20,20).isNull()
    assert w.settings.value('copy_mode')==key
w.copy_mode.setCurrentIndex(0);assert w.copy_mode_buttons['original'].isChecked()
# The actual colored pixels in a toolbar action update with that tool only.
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog
from PySide6.QtCore import QSize
def swatch(key,dpr=1):
    im=w.action_map[key].icon().pixmap(QSize(20,20),float(dpr)).toImage()
    return im.pixelColor(im.width()//2,int(im.height()*.91)).name()
for key in ('checkmark','xmark','circle'):
    assert w.tool_mark_colors[key]==(0,0,0) and swatch(key)=='#000000',key
assert swatch('highlight')==QColor.fromRgbF(*w.tool_mark_colors['highlight']).name()
w.set_mode('checkmark')
with patch.object(QColorDialog,'getColor',return_value=QColor('#2378ab')):w.choose_mark_color()
assert swatch('checkmark')=='#2378ab' and swatch('checkmark',2)=='#2378ab' and swatch('xmark')=='#000000'
with patch.object(QColorDialog,'getColor',return_value=QColor('black')):w.choose_mark_color()
w.set_mode('view')
assert w.page_tools.height()==29 and w.main_toolbar.widgetForAction(w.action_map['left']) is not None and w.main_toolbar.widgetForAction(w.action_map['right']) is not None
w.set_mode('direct'); assert w.action_map['direct'].isChecked() and not w.action_map['view'].isChecked()
w.set_mode('view')
# Page ordering actions and QWidget window movement are separate operations.
w.replace_document(PDF());w.pdf.doc[0].insert_text((50,70),'First page');w.pdf.blank(1);w.pdf.doc[1].insert_text((50,70),'Second page');w.refresh();w.select_page(0)
w.action_map['down'].trigger();assert w.index==1 and 'First page' in w.pdf.doc[1].get_text()
w.action_map['up'].trigger();assert w.index==0 and 'First page' in w.pdf.doc[0].get_text()
w.move(25,30);assert 'First page' in w.pdf.doc[0].get_text()
w.pdf.dirty=False;w.close_pdf()
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp)/'stamp.svg'; path.write_text(SVG)
    w.replace_document(PDF()); w.fit=False; w.scale=1; w.render_page()
    key=add_object(w.pdf,0,f.Rect(50,50,150,100),path);w.refresh();w.set_mode('objects');app.processEvents()
    c=w.canvas; pos=c.screen_rect(f.Rect(50,50,150,100)).center()
    w.set_mode('smart_select');QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=pos.toPoint());assert w.mode=='objects' and c.object_key==key
    QTest.keyClick(c,Qt.Key.Key_Right);assert abs(list_objects(w.pdf.doc[0])[0][1].x0-51)<.01
    QTest.keyClick(c,Qt.Key.Key_Left);assert abs(list_objects(w.pdf.doc[0])[0][1].x0-50)<.01
    c.object_press(pos);c.object_move(pos+QPointF(40,50));app.processEvents();c.object_release();app.processEvents()
    rect=list_objects(w.pdf.doc[0])[0][1]; assert rect.x0>85 and rect.y0>95,rect
    c.object_key=key; box=c.object_box(); start=box.bottomRight();c.object_press(start);c.object_move(start+QPointF(50,25));app.processEvents();c.object_release()
    new=list_objects(w.pdf.doc[0])[0][1]; assert new.width>rect.width+30 and abs(new.width/new.height-2)<.03,new
    out=Path(tmp)/'output.pdf';w.pdf.save(out);w.replace_document(PDF(out));w.set_mode('objects');w.canvas.object_key=key;w.remove_selected_image();assert not list_objects(w.pdf.doc[0]);w.history(False);assert list_objects(w.pdf.doc[0]);w.pdf.dirty=False
# Ctrl-wheel zoom and middle-button drag should not invoke the selected edit mode.
w.set_mode('direct');w.fit=False;w.scale=2;w.render_page();app.processEvents()
vp=w.page_scroll.viewport();h=w.page_scroll.horizontalScrollBar();v=w.page_scroll.verticalScrollBar();h.setValue(h.maximum()//2);v.setValue(v.maximum()//2)
anchor=vp.rect().center();global_pos=vp.mapToGlobal(anchor);before=w.canvas.mapFrom(vp,anchor);u=before.x()/w.canvas.width();vv=before.y()/w.canvas.height()
wheel=QWheelEvent(QPointF(anchor),QPointF(global_pos),QPoint(),QPoint(0,120),Qt.MouseButton.NoButton,Qt.KeyboardModifier.ControlModifier,Qt.ScrollPhase.NoScrollPhase,False)
assert w.eventFilter(vp,wheel);app.processEvents()
# Wheel zoom uses 12% per notch since v0.4.67, not the former 20%.
assert abs(w.scale-2.24)<.001, ("Wheel zoom",w.scale,2.24)
new=w.canvas.mapFrom(vp,anchor);assert abs(new.x()/w.canvas.width()-u)<.02 and abs(new.y()/w.canvas.height()-vv)<.02
h.setValue(h.maximum()//2);v.setValue(v.maximum()//2);h0,v0=h.value(),v.value()
def mouse(t,local,glob,button,buttons):return QMouseEvent(t,QPointF(local),QPointF(glob),button,buttons,Qt.KeyboardModifier.NoModifier)
assert w.eventFilter(vp,mouse(QEvent.Type.MouseButtonPress,anchor,global_pos,Qt.MouseButton.MiddleButton,Qt.MouseButton.MiddleButton))
assert w.eventFilter(vp,mouse(QEvent.Type.MouseMove,anchor+QPoint(30,40),global_pos+QPoint(30,40),Qt.MouseButton.NoButton,Qt.MouseButton.MiddleButton))
assert h.value()==h0-30 and v.value()==v0-40,(h.value(),v.value(),h0,v0)
assert w.eventFilter(vp,mouse(QEvent.Type.MouseButtonRelease,anchor+QPoint(30,40),global_pos+QPoint(30,40),Qt.MouseButton.MiddleButton,Qt.MouseButton.NoButton));assert w.pan_state is None and w.mode=='direct'
# Shift-wheel moves horizontally, not vertically.
h.setValue(h.maximum()//2);v.setValue(v.maximum()//2);h0,v0=h.value(),v.value()
wheel=QWheelEvent(QPointF(anchor),QPointF(global_pos),QPoint(),QPoint(0,120),Qt.MouseButton.NoButton,Qt.KeyboardModifier.ShiftModifier,Qt.ScrollPhase.NoScrollPhase,False)
assert w.eventFilter(vp,wheel);assert h.value()<h0 and v.value()==v0
# Inline draft, live font-size/color, zoom and cancel, then apply and save.
from text_layer import runs
from PySide6.QtTest import QTest
w.pdf.dirty=False;w.replace_document(PDF());w.pdf.doc[0].insert_text((60,80),'Original text',fontsize=12);w.pdf.blank(1);w.refresh();w.fit=False;w.scale=1.5;w.render_page();w.set_mode('direct')
c=w.canvas; pos=c.screen_rect(c.runs[0]['chars'][2]['box']).center().toPoint()
QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=pos);app.processEvents();assert w.inline is not None and w.inline_value()=='Original text'
field=w.inline['field'];field.setText('Edited text');w.font_size_spin.setValue(18);w.color=(.2,.4,.6);w.update_inline_style();app.processEvents()
assert field.font().pixelSize()>=26 and '#336699' in field.styleSheet();assert 'Original text' in w.pdf.doc[0].get_text();assert 'Edited text' not in w.pdf.doc[0].get_text()
w.zoom(1.2);app.processEvents();assert w.inline_value()=='Edited text' and field.font().pixelSize()>=31
w.cancel_inline();assert w.inline is None and 'Original text' in w.pdf.doc[0].get_text()
w.set_mode('direct');c.selection=list(c.items);w.edit_selection();w.inline['field'].setText('Edited text');w.font_size_spin.setValue(18);w.color=(.2,.4,.6);w.commit_inline();assert 'Edited text' in w.pdf.doc[0].get_text();rr=runs(w.pdf.doc[0]);assert abs(rr[0]['size']-18)<.1 and rr[0]['color']==0x336699
w.set_mode('text');pos=c.screen_point(f.Point(70,180)).toPoint();QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=pos);app.processEvents();assert w.inline and w.inline['kind']=='add';w.inline['field'].setPlainText('First line\nSecond line');w.font_size_spin.setValue(15);w.commit_inline();assert 'Second line' in w.pdf.doc[0].get_text()
w.set_mode('view');assert not w.ribbon_groups['text'].isVisible();c.selection=list(c.items);w.copy_mode.setCurrentIndex(w.copy_mode.findData('space'));c.setFocus();w.copy_text();assert '\n' not in app.clipboard().text() and 'First line Second line' in app.clipboard().text()
# IME preedit and commit in both native inline widget types.
from PySide6.QtGui import QInputMethodEvent
w.pdf.dirty=False;w.replace_document(PDF());w.pdf.doc[0].insert_text((60,80),'Original',fontsize=12);w.fit=False;w.scale=1;w.refresh();w.set_mode('direct');c=w.canvas
c.selection=list(c.items);w.edit_selection();field=w.inline['field'];field.selectAll()
app.sendEvent(field,QInputMethodEvent('にほんご',[]));assert field.composing() and w.inline is not None
sig=w.inline.get('style_signature');w.update_inline_style();assert w.inline.get('style_signature')==sig
commit=QInputMethodEvent();commit.setCommitString('日本語');app.sendEvent(field,commit);app.processEvents();assert not field.composing() and w.inline_value()=='日本語'
w.commit_inline();assert '日本語' in w.pdf.doc[0].get_text()
w.set_mode('text');w.start_add(f.Point(70,180));field=w.inline['field'];app.sendEvent(field,QInputMethodEvent('へんしゅう',[]));assert field.composing();commit=QInputMethodEvent();commit.setCommitString('編集');app.sendEvent(field,commit);app.processEvents();assert w.inline_value()=='編集';w.commit_inline();assert '編集' in w.pdf.doc[0].get_text()
# New drag-to-move and alignment controls, tested on target OS before build.
w.pdf.dirty=False;w.replace_document(PDF());w.pdf.doc[0].insert_text((60,100),'Move me',fontsize=12);w.fit=False;w.scale=1;w.refresh();w.set_mode('move_text');app.processEvents()
c=w.canvas;pos=c.screen_rect(c.runs[0]['box']).center().toPoint();g=c.mapToGlobal(pos)
c.mousePressEvent(mouse(QEvent.Type.MouseButtonPress,pos,g,Qt.MouseButton.LeftButton,Qt.MouseButton.LeftButton));c.mouseMoveEvent(mouse(QEvent.Type.MouseMove,pos+QPoint(40,50),g+QPoint(40,50),Qt.MouseButton.NoButton,Qt.MouseButton.LeftButton));c.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease,pos+QPoint(40,50),g+QPoint(40,50),Qt.MouseButton.LeftButton,Qt.MouseButton.NoButton));app.processEvents()
r=runs(w.pdf.doc[0])[0];assert abs(r['origin'].x-100)<2 and abs(r['origin'].y-150)<2,r
assert c.selection;w.align_selected('center');r=runs(w.pdf.doc[0])[0];assert abs((r['box'].x0+r['box'].x1)/2-w.pdf.doc[0].rect.width/2)<.05
w.align_selected('right');r=runs(w.pdf.doc[0])[0];assert abs(r['box'].x1-(w.pdf.doc[0].rect.width-w.align_margin.value()*72/25.4))<.05
# Verify the searchable installed-font dialog opens and lists the automatic choice.
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QDialog,QListWidget
checked=[]
def inspect_picker():
    dialogs=[d for d in app.topLevelWidgets() if isinstance(d,QDialog) and d.windowTitle()=='Choose PDF font' and d.isVisible()]
    if dialogs:
        d=dialogs[0];items=d.findChild(QListWidget);checked.append(items.count()>0 and items.item(0).text().startswith('Automatic'));d.reject()
QTimer.singleShot(50,inspect_picker);assert w.choose_font_face('Helvetica')==(False,None);assert checked==[True]
# Smart select: ordinary drag selects; modifiers move full or partial runs or edit; no multi-click shortcuts.
w.pdf.dirty=False;w.replace_document(PDF());w.pdf.doc[0].insert_text((60,80),'Smart select',fontsize=12);w.refresh();w.fit=False;w.scale=1;w.render_page();app.processEvents()
assert w.mode=='smart_select' and w.action_map['smart_select'].isChecked()
c=w.canvas;first=c.screen_rect(c.items[0][2]['box']).center().toPoint();last=c.screen_rect(c.items[-1][2]['box']).center().toPoint()
c.mousePressEvent(mouse(QEvent.Type.MouseButtonPress,first,c.mapToGlobal(first),Qt.MouseButton.LeftButton,Qt.MouseButton.LeftButton));c.mouseMoveEvent(mouse(QEvent.Type.MouseMove,last,c.mapToGlobal(last),Qt.MouseButton.NoButton,Qt.MouseButton.LeftButton));c.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease,last,c.mapToGlobal(last),Qt.MouseButton.LeftButton,Qt.MouseButton.NoButton));assert len(c.selection)==len(c.items) and w.inline is None
# A plain double-click no longer starts a move or an edit.
QTest.mouseDClick(c,Qt.MouseButton.LeftButton,pos=first);app.processEvents();assert not c.smart_move and w.inline is None
# Shift selects the full clicked run without using a previous selection.
shift=Qt.KeyboardModifier.ShiftModifier;ctrl=Qt.KeyboardModifier.ControlModifier
QTest.mousePress(c,Qt.MouseButton.LeftButton,shift,pos=first);assert c.smart_move and c.text_drag and len(c.selection)==len(c.items);QTest.mouseRelease(c,Qt.MouseButton.LeftButton,shift,pos=first)
# Ctrl+Shift moves the already selected contiguous fragment, not the whole run.
c.selection=list(c.items[:5]);QTest.mousePress(c,Qt.MouseButton.LeftButton,ctrl|shift,pos=first);assert c.text_drag and len(c.text_drag['run']['chars'])==5;QTest.mouseRelease(c,Qt.MouseButton.LeftButton,ctrl|shift,pos=first)
QTest.mouseClick(c,Qt.MouseButton.LeftButton,ctrl,pos=first);app.processEvents();assert w.inline and w.inline['kind']=='direct' and w.inline_value()=='Smart select';w.cancel_inline()
QTest.mouseClick(c,Qt.MouseButton.LeftButton,ctrl,pos=c.screen_point(f.Point(100,200)).toPoint());app.processEvents();assert w.inline and w.inline['kind']=='add';w.cancel_inline()
# Shift-click latches the movement frame after modifier release; move and delete without modifiers.
QTest.mouseClick(c,Qt.MouseButton.LeftButton,shift,pos=first);assert c.smart_move and c.selection and c.text_drag is None
start=c.screen_rect(c.selection[0][2]['box']).center().toPoint();g=c.mapToGlobal(start);end=start+QPoint(25,30);gg=g+QPoint(25,30)
c.mousePressEvent(mouse(QEvent.Type.MouseButtonPress,start,g,Qt.MouseButton.LeftButton,Qt.MouseButton.LeftButton));assert c.smart_move and c.text_drag
c.mouseMoveEvent(mouse(QEvent.Type.MouseMove,end,gg,Qt.MouseButton.NoButton,Qt.MouseButton.LeftButton));c.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease,end,gg,Qt.MouseButton.LeftButton,Qt.MouseButton.NoButton));app.processEvents()
assert c.smart_move and c.selection and abs(runs(w.pdf.doc[0])[0]['origin'].x-85)<2
QTest.keyClick(c,Qt.Key.Key_Delete);assert 'Smart select' not in w.pdf.doc[0].get_text();w.history(False);assert 'Smart select' in w.pdf.doc[0].get_text()
w.set_mode('move_text');c=w.canvas;QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.screen_rect(c.items[0][2]['box']).center().toPoint());QTest.keyClick(c,Qt.Key.Key_Delete);assert 'Smart select' not in w.pdf.doc[0].get_text();w.history(False);assert 'Smart select' in w.pdf.doc[0].get_text();w.set_mode('smart_select')
# Independent document state and undo, duplicate paths, close cancellation.
from unittest.mock import patch
from PySide6.QtWidgets import QMessageBox,QPushButton,QBoxLayout
with tempfile.TemporaryDirectory() as td:
    a=w.pdf;ap=Path(td)/'A.pdf';bp=Path(td)/'B.pdf';a.save(ap);a.blank(1);w.refresh();w.select_page(1);w.fit=False;w.scale=1.8;w.render_page();a_index=w.active_tab
    b=PDF();b.doc[0].insert_text((60,80),'Other document');b.save(bp);b.doc.close();w.open(str(bp));b=w.pdf;b_index=w.active_tab
    assert w.tabs.count()==2 and a is not b and w.index==0 and not b.dirty and '*' in w.tabs.tabText(a_index)
    w.open(str(bp));assert w.tabs.count()==2 and w.pdf is b
    w.tabs.expand_tab(a_index);assert w.tabs.tabText(a_index)==w.tabs.tabData(a_index);w.tabs.expand_tab(-1)
    w.switch_tab(a_index);assert w.pdf is a and w.index==1 and abs(w.scale-1.8)<.01 and not w.fit
    w.history(False);assert len(a.doc)==1 and len(b.doc)==1 and 'Other document' in b.doc[0].get_text()
    w.switch_tab(b_index);assert w.pdf is b and w.index==0
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Cancel):w.close_tab(a_index)
    assert w.tabs.count()==2 and w.pdf is b
    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Discard):w.close_tab(a_index)
    assert w.tabs.count()==1 and w.pdf is b
    w.close_pdf();assert w.tabs.count()==0 and w.pdf is None
# Context ribbon replaces the side panel; all controls remain reachable.
w.set_mode('smart_select');w.resize(900,600);w.splitter.setSizes([190,710]);app.processEvents();assert w.splitter.count()==2
assert w.ribbon_groups['copy'].isVisible() and not w.ribbon_groups['mark'].isVisible()
# The original full-height logo is restored; sponsor attribution is About-only.
assert (w.header.height(), w.brand_logo.height(), w.main_toolbar.height()) == (64, 64, 32), ('Header heights', w.header.height(), w.brand_logo.height(), w.main_toolbar.height())
assert not any(label.text() == 'Founding Sponsor' for label in w.header.findChildren(QLabel))
assert w.header_divider.height()==1 and w.ribbon_scroll.viewport().objectName()=="RibbonViewport"
assert all(g.objectName()=="RibbonGroup" for g in w.ribbon_groups.values())
# Compact menu and tabs occupy an independent strip, with stable card width.
assert w.tabs.parentWidget() is w.tab_strip
assert w.tab_strip.height()==28
assert len(w.compact_menu.actions())==len(w.menuBar().actions())
from app import DetachableTabs
stack=DetachableTabs();stack.resize(500,28)
for i in range(8):stack.addTab(f'Document {i}.pdf')
stack.setCurrentIndex(3);assert stack.tabRect(3).width()==220
assert stack.paint_order()[-1]==3
assert stack.tabAt(stack.tabRect(3).center())==3
from PySide6.QtTest import QTest
closed=[];stack.tabCloseRequested.connect(closed.append)
QTest.mouseClick(stack,Qt.MouseButton.MiddleButton,pos=stack.tabRect(3).center())
assert closed==[3] and stack.currentIndex()==3

w.set_mode('objects');app.processEvents()
if not w.copy_canvas().object_key:
    assert w.ribbon_groups['object_hint'].isVisible() and not w.ribbon_groups['object'].isVisible()
assert not w.ribbon_groups['templates'].isVisible() and not w.ribbon_groups['signatures'].isVisible()

w.sidebar_toggle.setChecked(False);app.processEvents();assert not w.left_panel.isVisible();w.sidebar_toggle.setChecked(True);app.processEvents();assert w.left_panel.isVisible()
w.set_mode('checkmark');app.processEvents();assert w.ribbon_groups['mark'].isVisible() and w.ribbon_groups['check'].isVisible() and not w.ribbon_groups['copy'].isVisible()
w.set_mode('black_mask');app.processEvents();assert w.ribbon_groups['mask'].isVisible();assert not w.ribbon_groups['mark'].isVisible()
# Click-away commits exactly once; Escape/no-op do not modify the PDF.
w.replace_document(PDF());w.pdf.doc[0].insert_text((60,80),'Before',fontsize=12);w.fit=False;w.scale=1;w.refresh();w.set_mode('smart_select');app.processEvents()
c=w.canvas;c.selection=list(c.items);w.edit_selection();w.inline['field'].setText('After')
QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.screen_point(f.Point(200,200)).toPoint());app.processEvents();assert w.inline is None and 'After' in w.pdf.doc[0].get_text() and len(w.pdf.undo_stack)==1
w.history(False);assert 'Before' in w.pdf.doc[0].get_text()
count=len(w.pdf.undo_stack);c.selection=list(c.items);w.edit_selection();w.commit_inline();assert len(w.pdf.undo_stack)==count
# Real read button, read-mode double-click does not enter edit; Smart Select restores panel.
w.action_map['view'].trigger();assert w.mode=='view' and not w.ribbon_groups['text'].isVisible() and w.action_map['view'].isChecked()
c.selection=[];c.press_selection=None;c.double_kind=None;QTest.mouseDClick(c,Qt.MouseButton.LeftButton,pos=c.screen_rect(c.items[0][2]['box']).center().toPoint());assert w.inline is None and not c.smart_move
w.action_map['smart_select'].trigger();assert w.ribbon_groups['copy'].isVisible()
# Detach a dirty document without cloning or closing it; its undo stack is preserved.
old=w.pdf;old.blank(1);w.refresh();w.select_page(1);w.fit=False;w.scale=1.3;w.render_page();w.add_document(PDF());other=w.pdf
from PySide6.QtCore import QPoint
bar=w.tabs;pos=bar.tabRect(0).center();glob=bar.mapToGlobal(pos);out=bar.mapToGlobal(QPoint(pos.x(),bar.height()+80))
bar.mousePressEvent(mouse(QEvent.Type.MouseButtonPress,pos,glob,Qt.MouseButton.LeftButton,Qt.MouseButton.LeftButton));bar.mouseReleaseEvent(mouse(QEvent.Type.MouseButtonRelease,bar.mapFromGlobal(out),out,Qt.MouseButton.LeftButton,Qt.MouseButton.NoButton));app.processEvents()
new=next(x for x in Window.instances if x is not w)
assert new.pdf is old, 'Detached document identity was not preserved'
assert new.index==1, ('Detached page',new.index)
assert abs(new.scale-1.3)<1e-8 and not new.fit, ('Detached zoom',new.scale,new.fit)
assert old.dirty, 'Detached document lost its dirty state'
assert w.pdf is other and w.tabs.count()==1, 'Source window tab state changed incorrectly'
new.history(False);assert len(old.doc)==1 and len(other.doc)==1
# Candidate highlight and Unicode cursor indices.
from app import ReviewText
from smart_copy import review_copy
preview=ReviewText();text,candidates=review_copy('🧬 pro-\ntein and cell-\ntype','english');preview.show_review(text,candidates)
# Keep the owning ExtraSelection wrappers alive while reading their borrowed cursors.
# PySide6 can destroy the C++ cursor if the temporary list is discarded first.
from PySide6.QtGui import QColor
selections=preview.extraSelections()
assert len(selections)==2
for item,expected in zip(selections,('protein','cell-type')):
    cursor=item.cursor
    assert cursor.selectedText()==expected, (cursor.selectedText(),expected)
    fmt=item.format
    brush=fmt.background()
    assert brush.color()==QColor('#ffe58a')
assert preview.toPlainText()==text
# Rebuilding and clearing the preview must also work with new selection objects.
preview.show_review(text,[])
assert not preview.extraSelections()
preview.show_review(text,candidates)
selections=preview.extraSelections()
assert len(selections)==2
for item,expected in zip(selections,('protein','cell-type')):
    cursor=item.cursor
    assert cursor.selectedText()==expected
# Smart Copy geometry review: use a synthetic PDF, no changes to the live document.
from types import SimpleNamespace
from PySide6.QtWidgets import QDialog, QPushButton, QTableWidget
from text_layer import runs as text_runs, flatten as text_items
with f.open() as copy_doc:
    page=copy_doc.new_page()
    for y,txt in [(100,'Position:'),(112,'Company'),(124,'A much longer line establishes the column width')]:
        page.insert_text((50,y),txt,fontsize=10)
    layer=text_runs(page);selected=text_items(layer);errors=[];checked=[]
    old_mode=w.copy_mode.currentIndex();w.copy_mode.setCurrentIndex(w.copy_mode.findData('english'))
    def inspect_break_review():
        box=app.activeModalWidget()
        try:
            assert isinstance(box,QDialog) and box.windowTitle()=='Review line breaks'
            table=box.findChild(QTableWidget);assert table.rowCount()==2
            combo=table.cellWidget(0,2);assert combo.currentData()=='\u2028'
            combo.setCurrentIndex(combo.findData('\n'));box.accept()
        except Exception as e:
            errors.append(e)
            if isinstance(box,QDialog):box.reject()
    def inspect_smart_copy():
        box=app.activeModalWidget()
        try:
            assert isinstance(box,QDialog) and box.windowTitle()=='Smart copy'
            original=box.findChild(ReviewText,'SmartCopyOriginal');result=box.findChild(ReviewText,'SmartCopyResult')
            assert result.toPlainText()=='Position:\nCompany\nA much longer line establishes the column width'
            assert len(original.extraSelections())==2
            QTimer.singleShot(0,inspect_break_review);box.findChild(QPushButton,'SmartCopyBreakReview').click()
            assert result.toPlainText()=='Position: Company\nA much longer line establishes the column width'
            checked.append(True)
        except Exception as e:errors.append(e)
        finally:
            if isinstance(box,QDialog):box.reject()
    with patch.object(w,'copy_canvas',return_value=SimpleNamespace(runs=layer,selection=selected)):
        QTimer.singleShot(0,inspect_smart_copy);w.smart_copy_preview()
    w.copy_mode.setCurrentIndex(old_mode)
    if errors:raise errors[0]
    assert checked==[True]
old.dirty=False;new.close();other.dirty=False
# Reading layouts, markup and eraser, native font-preserving move.
w.replace_document(PDF());w.pdf.doc[0].insert_text((60,100),'Circle this text',fontname='tiro',fontsize=16);w.pdf.blank(1);w.pdf.blank(2);w.refresh();w.layout_buttons['continuous'].click();app.processEvents();assert w.layout_buttons['continuous'].isChecked() and w.multi_read() and len(w.read_canvases)==3
w.layout_buttons['spread'].click();app.processEvents();assert w.layout_buttons['spread'].isChecked() and w.multi_read() and len(w.read_canvases)==3
w.select_page(0);w.activate_read(0);c=w.copy_canvas();c.selection=list(c.items);w.mark_action('circle');assert next(w.pdf.doc[0].annots()).type[1]=='Circle'
# Keep continuous layout and both scrollbar coordinates when choosing/applying markup.
w.choose_read_layout('continuous');w.fit=False;w.scale=1.7;w.render_page();app.processEvents()
w.select_page(1);app.processEvents();v=w.read_scroll.verticalScrollBar();h=w.read_scroll.horizontalScrollBar()
v.setValue(min(v.maximum(),v.value()+250));h.setValue(h.maximum()//2);app.processEvents()
w.load_read_visible();w.activate_read(1);c=w.copy_canvas();before=(h.value(),v.value());widget=w.read_scroll.widget()
w.action_map['strikeout'].trigger();app.processEvents()
assert w.multi_read() and w.mode=='strikeout' and w.read_scroll.widget() is widget and (h.value(),v.value())==before
# Exercise the actual text selection signal on the lower page, not just toolbar dispatch.
w.pdf.doc[1].insert_text((60,350),'Lower page strikeout',fontsize=16);w.refresh_read_annotation(1)
c.selection=list(c.items);c.text_selected.emit();app.processEvents()
assert any(a.type[1]=='StrikeOut' for a in w.pdf.doc[1].annots())
assert w.read_scroll.widget() is widget and (h.value(),v.value())==before
w.action_map['erase'].trigger();app.processEvents();assert (h.value(),v.value())==before and w.multi_read()
w.erase_at(1,xref=next(w.pdf.doc[1].annots()).xref);app.processEvents();assert (h.value(),v.value())==before and not list(w.pdf.doc[1].annots() or ())
w.select_page(0);w.set_mode('view')
w.set_mode('checkmark');c=w.copy_canvas();QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.screen_point(f.Point(180,180)).toPoint());assert len(list(w.pdf.doc[0].annots()))==2
# Hover state is derived from the same hit test as mousePressEvent, including the tolerance.
from app import Canvas
from PySide6.QtGui import QPixmap
cursor_canvas=Canvas();cursor_canvas.resize(600,800)
cursor_canvas.setPixmap(QPixmap(600,800));cursor_page=w.pdf.doc[0];cursor_canvas.set_layer(cursor_page,[])
mark=next(a for a in cursor_page.annots() if a.info.get('subject')=='Check mark');mark_point=cursor_canvas.screen_point((mark.rect.tl+mark.rect.br)/2);blank_point=cursor_canvas.screen_point(f.Point(350,350))
def hover(point):
    cursor_canvas.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove,point,point,Qt.MouseButton.NoButton,Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier))
for mode in ('checkmark','xmark'):
    cursor_canvas.mode=mode;hover(blank_point);assert cursor_canvas.cursor().shape()==Qt.CursorShape.BitmapCursor
    hover(mark_point);assert cursor_canvas.cursor().shape()==Qt.CursorShape.OpenHandCursor
    hover(blank_point);assert cursor_canvas.cursor().shape()==Qt.CursorShape.BitmapCursor
cursor_canvas.mode='erase';hover(mark_point);assert not cursor_canvas.cursor().pixmap().isNull() and cursor_canvas.cursor().hotSpot()==QPoint(5,28)
hover(blank_point);assert not cursor_canvas.cursor().pixmap().isNull()
cursor_canvas.mode='view';cursor_canvas.update_tool_cursor();assert cursor_canvas.cursor().shape()==Qt.CursorShape.IBeamCursor
cursor_canvas.page=None;cursor_canvas.deleteLater();del mark,cursor_page
w.set_mode('xmark');c=w.copy_canvas();QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.screen_point(f.Point(240,180)).toPoint());assert len(list(w.pdf.doc[0].annots()))==3
assert tuple(next(a for a in w.pdf.doc[0].annots() if a.info.get('subject')=='X mark').colors['stroke'])==(0,0,0)
QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.screen_point(f.Point(240,180)).toPoint());assert c.mark_xref is not None and len(list(w.pdf.doc[0].annots()))==3
QTest.keyClick(c,Qt.Key.Key_Right);assert len(list(w.pdf.doc[0].annots()))==3 and c.mark_xref is not None
QTest.keyClick(c,Qt.Key.Key_Delete);assert len(list(w.pdf.doc[0].annots()))==2
w.set_mode('erase');w.select_page(0);c=w.copy_canvas();QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=c.screen_point(f.Point(180,180)).toPoint());assert len(list(w.pdf.doc[0].annots()))==1;w.history(False);assert len(list(w.pdf.doc[0].annots()))==2
w.set_mode('move_text');r=runs(w.pdf.doc[0])[0];w.move_text_run(r,f.Point(30,15));assert runs(w.pdf.doc[0])[0]['font']==r['font'];w.pdf.dirty=False
w.set_mode('black_mask');c=w.copy_canvas();c.selected.emit(c.screen_rect(f.Rect(40,40,100,60)).toRect());from secure_export import mask_count;assert mask_count(w.pdf.doc)==1;w.pdf.dirty=False
# OCR toolbar and language manager are discoverable even without downloaded models.
assert 'ocr' in w.action_map and 'ocr_packs' in w.action_map
assert w.main_toolbar.widgetForAction(w.action_map['ocr']) is not None
assert w.ocr_folder().name=='tessdata'
from ocr_tools import find_data,batch_searchable
if find_data('eng',w.ocr_folder()):
    w.replace_document(PDF());q=w.pdf.doc[0]
    with f.open() as src:
        pg=src.new_page(width=300,height=150);pg.insert_text((20,65),'OCR TEST 123',fontsize=24);q.set_mediabox(pg.rect);q.insert_image(q.rect,pixmap=pg.get_pixmap(dpi=250))
    assert batch_searchable(w.pdf,[0],'eng',find_data('eng',w.ocr_folder()))[0]==[0]
    w.refresh();w.set_mode('select');assert w.copy_canvas().ocr and 'OCR TEST 123' in w.pdf.doc[0].get_text();w.pdf.dirty=False
# Invisible PDF text must never open an inline draft or prompt.
w.replace_document(PDF());w.choose_read_layout('single');w.pdf.doc[0].insert_text((50,100),'Hidden text',render_mode=3);w.refresh();w.set_mode('direct');w.canvas.selection=list(w.canvas.items);w.edit_selection();assert w.inline is None
w.set_mode('text');w.text_background=(1,1,1);w.text_background_opacity=1.;w.start_add(f.Point(80,140));assert w.inline is not None and not w.text_bg_button.isHidden();w.inline['field'].setPlainText('Box text');assert w.commit_inline();assert 'Box text' in w.pdf.doc[0].get_text()
w.set_mode('shape_rect');w.canvas.selected.emit(w.canvas.screen_rect(f.Rect(120,220,240,280)).toRect());assert w.mode=='objects' and w.canvas.object_key is not None
key=w.canvas.object_key;assert len(list_objects(w.pdf.doc[0]))==1;QTest.keyClick(w.canvas,Qt.Key.Key_Right);assert w.canvas.object_key==key;QTest.keyClick(w.canvas,Qt.Key.Key_Delete);assert not list_objects(w.pdf.doc[0]);w.pdf.dirty=False
# The new workspace starts every new document in View + Continuous even after Edit.
w.settings.setValue('preferences/workspace','view');w.settings.setValue('preferences/layout','continuous')
w.replace_document(PDF());assert w.workspace=='view' and w.multi_read() and w.mode=='view'
w.pdf.doc[0].insert_text((40,60),'Existing text');w.refresh();w.set_mode('text');w.start_add(f.Point(70,120));w.inline['field'].setPlainText('Movable text');assert w.commit_inline() and w.multi_read()
from added_text import groups
key,rect=groups(w.pdf.doc[0])[0];c=w.copy_canvas();point=c.screen_rect(rect).center().toPoint()
QTest.mouseClick(c,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=point);assert c.added_key==key and w.inline is None
QTest.keyClick(c,Qt.Key.Key_Right);assert abs(groups(w.pdf.doc[0])[0][1].x0-rect.x0-1)<.01
w.set_mode('view');assert w.multi_read();w.select_page(0);c=w.copy_canvas();key,rect=groups(w.pdf.doc[0])[0]
QTest.mouseClick(c,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=c.screen_rect(rect).center().toPoint());assert c.added_key==key
QTest.keyClick(c,Qt.Key.Key_Delete);assert not groups(w.pdf.doc[0]) and 'Existing text' in w.pdf.doc[0].get_text()
from PySide6.QtWidgets import QInputDialog
w.set_mode('note');w.select_page(0);c=w.copy_canvas();point=c.screen_point(f.Point(150,160)).toPoint()
with patch.object(QInputDialog,'getMultiLineText',return_value=('Review comment',True)):
    QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=point)
page=w.pdf.doc[0];a=next(page.annots());assert a.info['content']=='Review comment' and w.multi_read()
with patch.object(QInputDialog,'getMultiLineText',return_value=('Updated',True)):
    w.edit_comment(0,a.xref)
page=w.pdf.doc[0];assert next(page.annots()).info['content']=='Updated'
# Inline edit from Smart Select and explicit Direct mode must preserve the actual
# canvas, zoom and scroll position, including on the second page of a spread.
w.pdf.dirty=False;w.replace_document(PDF());w.pdf.blank(1);w.pdf.doc[1].insert_text((80,300),'Inline regression',fontsize=16);w.refresh();w.choose_workspace('edit')
for layout in ('continuous','spread'):
    w.choose_read_layout(layout);w.fit=False;w.scale=1.7;w.render_page();app.processEvents();w.select_page(1);w.activate_read(1)
    c=w.copy_canvas();h=w.read_scroll.horizontalScrollBar();v=w.read_scroll.verticalScrollBar()
    # Bring the target into the visible viewport without changing the fit state.
    target=c.screen_rect(c.items[0][2]['box']).center().toPoint();w.read_scroll.ensureVisible(*[c.mapTo(w.read_scroll.widget(),target).x(),c.mapTo(w.read_scroll.widget(),target).y()],40,40);app.processEvents();w.load_read_visible();w.activate_read(1)
    def reading_state():return (w.read_scroll.widget(),w.copy_canvas(),w.read_layout,w.scale,w.fit,h.value(),v.value(),w.index)
    w.set_mode('smart_select');app.processEvents();before=reading_state();original=w.pdf.doc[1].get_text();undo=len(w.pdf.undo_stack)
    QTest.mouseClick(c,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=target);app.processEvents()
    assert w.inline and w.inline['field'].parentWidget() is c and w.inline['index']==1 and w.mode=='smart_select' and w.action_map['smart_select'].isChecked()
    assert reading_state()==before
    w.inline['field'].setText('Cancelled');QTest.keyClick(w.inline['field'],Qt.Key.Key_Escape);app.processEvents()
    assert w.inline is None,(layout,'Escape did not close inline editor')
    assert w.mode=='smart_select',(layout,'tool changed after cancel',w.mode)
    assert reading_state()==before,(layout,'viewport changed after cancel',reading_state(),before)
    assert w.pdf.doc[1].get_text()==original and len(w.pdf.undo_stack)==undo,(layout,'cancel modified PDF or undo stack')
    QTest.mouseClick(c,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=target);assert w.inline
    w.inline['field'].setText('Revised '+layout)
    assert reading_state()==before,(layout,'typing changed viewport',reading_state(),before)
    QTest.keyClick(w.inline['field'],Qt.Key.Key_Return);app.processEvents()
    assert w.inline is None,(layout,'Return did not close inline editor',w.statusBar().currentMessage())
    assert w.mode=='smart_select' and w.action_map['smart_select'].isChecked(),(layout,'tool changed',w.mode)
    assert 'Revised '+layout in w.pdf.doc[1].get_text(),(layout,'PDF text was not replaced',repr(w.pdf.doc[1].get_text()))
    assert reading_state()==before,(layout,'viewport changed after commit',reading_state(),before)
    QTest.qWait(80);app.processEvents()
    assert reading_state()==before,(layout,'deferred viewport change after commit',reading_state(),before)
    w.set_mode('direct');app.processEvents();assert w.multi_read() and reading_state()==before
    target=c.screen_rect(c.items[0][2]['box']).center().toPoint();QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=target);assert w.inline and w.mode=='direct' and reading_state()==before
    w.cancel_inline();assert reading_state()==before and w.mode=='direct'
    w.set_mode('smart_select');blank=c.screen_point(f.Point(90,350 if layout=='continuous' else 385)).toPoint();QTest.mouseClick(c,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.ControlModifier,pos=blank);assert w.inline and w.inline['kind']=='add' and w.mode=='smart_select' and reading_state()==before
    w.inline['field'].setPlainText('New note '+layout);assert w.commit_inline() and reading_state()==before and w.mode=='smart_select' and 'New note '+layout in w.pdf.doc[1].get_text()
    # Explicit zoom while typing keeps the draft and the actual page widget alive.
    w.set_mode('text');w.start_add(f.Point(90,400));field=w.inline['field'];field.setPlainText('Zoomed draft');w.zoom(1.1);app.processEvents();assert w.inline and w.inline['field'] is field and w.inline_value()=='Zoomed draft' and w.multi_read() and w.copy_canvas() is c
    w.cancel_inline();assert w.mode=='text' and w.multi_read()
    w.pdf.dirty=False
# Shape, image and stamp tools keep the active reading canvas and viewport.
from PySide6.QtWidgets import QFileDialog
for layout in ('continuous','spread'):
    w.pdf.dirty=False;w.replace_document(PDF());w.pdf.blank(1);w.refresh();w.choose_read_layout(layout);w.fit=False;w.scale=1.3;w.render_page();w.select_page(1);app.processEvents();w.load_read_page(1);w.activate_read(1);c=w.copy_canvas();h=w.read_scroll.horizontalScrollBar();v=w.read_scroll.verticalScrollBar();h.setValue(h.maximum()//2);v.setValue(min(v.maximum(),v.value()+80));app.processEvents();w.load_read_visible(update_index=False);w.activate_read(1)
    before=(w.read_scroll.widget(),h.value(),v.value(),w.scale,w.fit,w.read_layout)
    def state():return (w.read_scroll.widget(),h.value(),v.value(),w.scale,w.fit,w.read_layout)
    for mode in ('shape_rect','shape_ellipse','image','stamp','signature','objects','black_mask','checkmark','xmark','rect_select','figure_copy'):
        w.set_mode(mode);app.processEvents();assert state()==before,(mode,state(),before)
    w.set_mode('shape_rect');c.selected.emit(c.screen_rect(f.Rect(70,150,150,190)).toRect());app.processEvents();assert state()==before and not list_objects(w.pdf.doc[0]) and len(list_objects(w.pdf.doc[1]))==1
    k,r,_=list_objects(w.pdf.doc[1])[0];assert c.object_key==k and w.mode=='objects'
    QTest.keyClick(c,Qt.Key.Key_Right);assert state()==before and list_objects(w.pdf.doc[1])[0][1].x0>r.x0
    QTest.keyClick(c,Qt.Key.Key_Delete);assert state()==before and not list_objects(w.pdf.doc[1])
    w.set_mode('shape_ellipse');c.selected.emit(c.screen_rect(f.Rect(70,150,150,190)).toRect());assert state()==before and len(list_objects(w.pdf.doc[1]))==1
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'figure_stamp.svg';path.write_text(SVG)
        w.set_mode('image')
        with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')):
            c.selected.emit(c.screen_rect(f.Rect(200,150,300,210)).toRect())
        assert state()==before and len(list_objects(w.pdf.doc[1]))==2
        assert w.save_signature_button.isEnabled() and w.copy_canvas() is c
        # The image resource insertion must not orphan other loaded pages.
        for j,other in w.read_canvases.items():
            if other.page is not None:assert other.page.parent is w.pdf.doc and other.page.number==j
        # Reuse the selected stamp without accessing the original file again.
        library=Path(tmp)/'stamps';library.mkdir()
        with patch.object(w,'signature_dir',return_value=library),patch.object(QInputDialog,'getText',return_value=('Saved signature',True)):
            w.save_signature_button.click();app.processEvents()
        saved=library/'Saved signature.svg'
        assert saved.is_file(), ('SVG template not saved', list(library.iterdir()))
        assert saved.read_bytes()==path.read_bytes(), 'SVG source changed during registration'
        assert state()==before, ('viewport changed during registration', state(), before)
        path.unlink()
        from signature_dialog import SignatureDialog
        def choose_registered(dialog):
            dialog.registered_path=str(saved);return 1
        with patch.object(SignatureDialog,'exec',choose_registered):
            w.action_map['signature'].trigger()
        app.processEvents();assert state()==before
        c.selected.emit(c.screen_rect(f.Rect(200,250,300,310)).toRect())
        app.processEvents();assert state()==before and len(list_objects(w.pdf.doc[1]))==3
        # Cancellation must preserve the layout and scroll as well.
        w.action_map['image'].trigger()
        with patch.object(QFileDialog,'getOpenFileName',return_value=('','')):
            c.selected.emit(c.screen_rect(f.Rect(200,340,300,390)).toRect())
        app.processEvents();assert state()==before and len(list_objects(w.pdf.doc[1]))==3
    from figure_dialog import FigureDialog
    with patch.object(FigureDialog,'exec',return_value=0):
        w.set_mode('figure_copy');c.selected.emit(c.screen_rect(f.Rect(50,100,320,340)).toRect());assert state()==before
    w.pdf.dirty=False
# A click follows a web link; a drag still selects text, and does not launch it.
w.pdf.dirty=False;w.replace_document(PDF());w.pdf.doc[0].insert_text((50,80),'https://example.org/plain');w.refresh();w.choose_workspace('view');w.set_mode('view')
for layout in ('single','continuous','spread'):
    w.choose_read_layout(layout);app.processEvents()
    if w.multi_read():w.load_read_page(0);w.activate_read(0)
    c=w.copy_canvas();r=w.pdf.doc[0].search_for('https://example.org/plain')[0];pt=c.screen_rect(r).center().toPoint()
    with patch.object(QDesktopServices,'openUrl',return_value=True) as opened:
        QTest.mouseClick(c,Qt.MouseButton.LeftButton,pos=pt);assert opened.call_count==1 and opened.call_args.args[0].toString()=='https://example.org/plain',layout
        opened.reset_mock();start=c.screen_rect(r).topLeft().toPoint()+QPoint(1,3);end=c.screen_rect(r).center().toPoint();QTest.mousePress(c,Qt.MouseButton.LeftButton,pos=start);QTest.mouseMove(c,end);QTest.mouseRelease(c,Qt.MouseButton.LeftButton,pos=end);assert not opened.called,layout
w.pdf.dirty=False
# Hover-delete works without a click, including on a different read page.
from text_layer import add_form_mark
from PySide6.QtGui import QKeyEvent
for layout in ('single','continuous','spread'):
    w.pdf.dirty=False;w.replace_document(PDF());w.pdf.blank(1)
    target_index=0 if layout=='single' else 1
    add_form_mark(w.pdf,target_index,(100,120),'Check mark');add_form_mark(w.pdf,target_index,(220,120),'X mark')
    w.choose_read_layout(layout);w.refresh();w.set_mode('checkmark');w.select_page(target_index)
    if w.multi_read():w.load_read_page(target_index);w.activate_read(target_index)
    c=w.copy_canvas();ann=list(w.pdf.doc[target_index].annots());assert len(ann)==2
    assert all(tuple(a.colors['stroke'])==(0,0,0) for a in ann)
    xref=ann[0].xref;c.select_markup(xref);pos=c.screen_point(f.Point(220,120));c.update_tool_cursor(pos)
    assert c.cursor().shape()==Qt.CursorShape.OpenHandCursor and c.hovered_form_mark()==ann[1].xref
    # Route a key to the actual Canvas without depending on a physical offscreen cursor.
    c.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress,Qt.Key.Key_Delete,Qt.KeyboardModifier.NoModifier))
    assert [a.info['subject'] for a in w.pdf.doc[target_index].annots()]==['Check mark'],layout
    w.history(False);assert len(list(w.pdf.doc[target_index].annots()))==2
    w.pdf.dirty=False
# Figure review: selection overlay and non-destructive export preparation.
from figure_dialog import FigureDialog
fd_doc=f.open();fd_page=fd_doc.new_page(width=300,height=200);fd_page.draw_rect(f.Rect(50,50,150,100),fill=(.2,.4,.8));fd_page.insert_text((60,75),'Panel A');fd_page.insert_text((10,15),'Outside')
fd=FigureDialog(w,fd_doc,0,f.Rect(40,40,170,120));fd.show();app.processEvents()
assert fd.tool_buttons['Select'].isChecked() and not fd.tool_buttons['Rectangle'].isChecked()
assert all(not b.icon().isNull() for b in fd.tool_buttons.values())
QTest.mouseClick(fd.tool_buttons['Rectangle'],Qt.MouseButton.LeftButton);assert fd.tool_mode=='Rectangle'
fd.gesture(.02,.02,.1,.1,True,False);assert fd.tool_mode=='Select' and fd.tool_buttons['Select'].isChecked();fd.undo()
fd.doi.setEditText('10.1234/example')
with patch.object(QDesktopServices,'openUrl',return_value=True) as opened:
    fd.open_source();assert opened.call_args.args[0].toString()=='https://doi.org/10.1234/example'
fd_key=next(k for k,l in fd.fig.objects() if l=='Text: Panel A');fd_bounds=fd.fig.bounds(fd_key)
fd.gesture((fd_bounds[0]+fd_bounds[2])/2/fd.fig.width,(fd_bounds[1]+fd_bounds[3])/2/fd.fig.height,0.,0.,False,False)
assert fd_key in fd.selected(),('figure selection',fd.selected());assert not any('Outside' in l for k,l in fd.fig.objects())
fd.set_tool('Move');cx=(fd_bounds[0]+fd_bounds[2])/2;cy=(fd_bounds[1]+fd_bounds[3])/2;fd.gesture((cx-fd.fig.x)/fd.fig.width,(cy-fd.fig.y)/fd.fig.height,(cx-fd.fig.x+3)/fd.fig.width,(cy-fd.fig.y+2)/fd.fig.height,True,False);assert abs(fd.fig.bounds(fd_key)[0]-fd_bounds[0]-3)<.01;fd.undo();fd.set_tool('Select');fd.set_selection([fd_key])
fd.remove();assert not any(k==fd_key for k,l in fd.fig.objects());fd.undo();assert any(k==fd_key for k,l in fd.fig.objects())
fd.citation.setText('Example et al. (2025)');fd_height=fd.fig.height;fd.footer();assert fd.fig.height>fd_height;fd.undo();assert fd.fig.height==fd_height
fd.close();fd_doc.close()
# Signature dialog uses the real Qt SVG renderer; no files or preferences are saved.
from signature_dialog import SignatureDialog
from PIL import Image,ImageDraw
sign=SignatureDialog(w);sign.show();app.processEvents()
for label in ('Open photo','Take photo','Paste photo','Reset crop','Ink color','Register signature'):
    b=next(b for b in sign.findChildren(QPushButton) if b.text()==label)
    assert not b.icon().pixmap(16,16).isNull() and b.font().bold(),label
source=Image.new('RGB',(200,100),'white');ImageDraw.Draw(source).line((20,20,170,70),fill='black',width=8);sign.set_photo(source);sign.timer.stop();sign.refresh();assert sign.result and sign.save.isEnabled() and sign.export.isEnabled() and bool(sign.preview.items_by_id);sign.crop_photo((0.,0.,.5,1.));sign.timer.stop();sign.refresh();assert sign.photo.size==(100,100) and sign.result;sign.reset_crop();sign.timer.stop();sign.close();assert 'photo_signature' in w.action_map
# Camera interaction is exercised with a synthetic frame: do not open a physical camera in a build test.
from signature_camera import CameraDialog
from PySide6.QtGui import QImage,QColor
with patch.object(CameraDialog,'permission',return_value=None):
    camera=CameraDialog(w);app.processEvents()
    frame=QImage(4,2,QImage.Format.Format_RGB32);frame.fill(QColor('white'));frame.setPixelColor(0,0,QColor('black'))
    camera.frame=frame;camera.flip.setChecked(True);camera.capture()
    assert camera.result()==QDialog.DialogCode.Accepted and camera.image.pixelColor(3,0)==QColor('black') and camera.closing
# Flip correction also works after a file or clipboard image is imported.
photo=SignatureDialog(w);photo.import_qimage(frame);assert photo.full_photo.getpixel((0,0))==(0,0,0)
photo.flip.setChecked(True);assert photo.full_photo.getpixel((3,0))==(0,0,0);photo.reject()
assert 'signature' in TOOLBAR_ITEMS and 'stamp' in TOOLBAR_ITEMS
# New Help dialog, offline: test real widgets against a catalog fixture without network.
from license_dialog import overview,show_dialog
from license_catalog import catalog
from release_info import VERSION
from PySide6.QtWidgets import QTabWidget
fixture=catalog({'version':VERSION,'platforms':['macos-arm64'],'dependencies_complete':False,'dependencies':[{'name':'Example','version':'1.0','license':'MIT','source_url':'https://example.org/source.zip'}],'unverified_dependencies':[],'source_url':None,'build_scripts_url':None,'build_instructions_url':None})
assert 'Example' in overview(fixture) and 'Dependency review incomplete' in overview(fixture)
assert 'license' in w.action_map and 'Open Source & Licenses' in w.action_map['license'].text()
with patch('license_dialog.load_catalog',return_value=fixture),patch.object(QDialog,'exec',lambda self: (assert_license_dialog(self))):
    def assert_license_dialog(dialog):
        assert dialog.findChild(QTabWidget).count()==4
        return 0
    show_dialog(w)
w.close();app.processEvents();print('Qt image / zoom / pan / inline / smart copy / tabs / reading / annotation / OCR / figure / vector signature / camera smoke test passed.')
