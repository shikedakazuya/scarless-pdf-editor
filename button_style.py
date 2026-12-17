# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Consistent, compact icon + label buttons for the editor."""
from PySide6.QtCore import Qt, QSize, QRectF, QEvent, QObject
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor
from PySide6.QtWidgets import QPushButton
from toolbar_layout import TOOLBAR_ASSETS

# Action semantics, not decorative glyphs. Existing toolbar artwork stays intact.
ICONS = {
    'smart copy':'smart_copy', 'smart figure copy':'figure', 'open photo':'open',
    'take photo / camera':'camera', 'take photo':'camera', 'paste photo':'clipboard',
    'reset crop':'reset', 'reset choices':'reset', 'reset all':'reset', 'refresh':'reset',
    '手書き・サイン':'signature', 'サインの管理':'objects', 'handwriting / sign':'signature', 'registered':'signature', 'manage signatures':'objects', 'insert only':'signature', 'insert & register':'plus', 'sign once':'signature', 'insert signature':'signature', 'delete selected':'delete', 'restore all':'reset', 'undo':'undo', 'register':'plus', 'register signature':'signature', 'photo to vector signature':'signature',
    'register as is':'image', 'stamps':'stamp', 'signatures':'signature',
    'move / resize':'objects', 'size / position':'objects', 'save as signature':'signature',
    'font:':'text', 'text color':'palette', 'markup color':'palette', 'ink color':'palette',
    'background:':'shape_rect', 'fill / outline':'shape_rect', 'color':'palette',
    'delete':'delete', 'delete text':'delete', 'erase':'erase', 'erase mask':'erase',
    'apply':'checkmark', 'ok':'checkmark', 'cancel':'xmark', 'close':'xmark',
    'copy result':'clipboard', 'copy':'clipboard', 'export svg':'saveas', 'export secure copy':'secure_export',
    'review line breaks':'smart_copy', 'review citation candidates':'note', 'browse font file':'open',
    'insert field':'plus', 'manage':'objects', 'customize':'objects', 'fit':'rect_select',
    'left':'left', 'right':'right', 'center':'align_center', 'view':'view', 'edit':'direct',
    'open':'open', 'save':'save', 'save as':'saveas', 'add':'plus', 'remove':'delete',
    'rename':'direct', 'insert':'insert', 'export':'saveas', 'download':'down',
    'open settings':'objects', 'set as default':'checkmark', 'not now':'xmark',
    'コピー':'clipboard', 'キャンセル':'xmark', '閉じる':'xmark', '登録':'plus',
}

def icon_key(text):
    label=text.replace('&','').strip().lower().rstrip('.…')
    if label in ICONS:return ICONS[label]
    for prefix in ('font:', 'background:', 'review line breaks', 'review citation candidates'):
        if label.startswith(prefix):return ICONS[prefix]
    return None

def action_icon(key,primary=False):
    icon=QIcon()
    # Draw special symbols as crisp vector strokes at both DPRs. Other actions
    # reuse the existing PNG assets, recolored with the same neutral ink.
    for dpr in (1,2):
        pm=QPixmap(20*dpr,20*dpr);pm.setDevicePixelRatio(dpr);pm.fill(Qt.GlobalColor.transparent)
        p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink=QColor('#ffffff' if primary else '#52627a')
        pen=QPen(ink,1.65);pen.setCapStyle(Qt.PenCapStyle.RoundCap);pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin);p.setPen(pen)
        def line(a,b,c,d):p.drawLine(a,b,c,d)
        if key=='camera':
            p.drawRoundedRect(QRectF(2,6,16,11),2,2);p.drawEllipse(QRectF(7,8,6,6))
            line(6,6,8,3);line(8,3,12,3);line(12,3,14,6)
        elif key=='clipboard':
            p.drawRoundedRect(QRectF(4,4,12,14),2,2);p.fillRect(QRectF(7,2,6,4),QColor('#416fc1' if primary else '#ffffff'));p.drawRoundedRect(QRectF(7,2,6,4),1,1);line(7,10,13,10);line(7,13,13,13)
        elif key=='plus':line(10,4,10,16);line(4,10,16,10)
        elif key=='reset':
            p.drawArc(QRectF(4,4,12,12),30*16,290*16);line(3,3,3,8);line(3,8,8,8)
        elif key=='figure':
            p.drawRoundedRect(QRectF(2,3,16,14),2,2);p.drawEllipse(QRectF(12,6,2.5,2.5));line(4,14,8,9);line(8,9,12,14);line(12,14,15,11);line(15,11,17,14)
        elif key=='palette':
            p.drawEllipse(QRectF(3,3,14,14));p.setBrush(ink)
            for x,y in ((7,7),(12,7),(7,12),(12,12)):p.drawEllipse(QRectF(x-1,y-1,2,2))
        elif key=='align_center':
            for y,x in ((5,3),(10,6),(15,3)):line(x,y,20-x,y)
        else:
            asset=TOOLBAR_ASSETS/(key+('@2x' if dpr==2 else '')+'.png')
            base=QPixmap(str(asset))
            if base.isNull():p.end();continue
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform);p.drawPixmap(QRectF(1,1,18,18),base,QRectF(base.rect()));p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn);p.fillRect(QRectF(0,0,20,20),ink)
        p.end();icon.addPixmap(pm)
    return icon

def decorate_button(button,key=None,primary=False):
    key=key or icon_key(button.text())
    if key:
        button.setIcon(action_icon(key,primary));button.setIconSize(QSize(16,16))
    if primary:
        button.setProperty('buttonRole','primary')
    return button

def action_button(text,key=None,primary=False):
    return decorate_button(QPushButton(text),key,primary)

class ButtonPolish(QObject):
    """Apply known action icons to ordinary and standard dialog buttons too."""
    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.Show and isinstance(obj,QPushButton) and obj.text():
            if obj.icon().isNull():decorate_button(obj,primary=obj.property('buttonRole')=='primary')
        return False
