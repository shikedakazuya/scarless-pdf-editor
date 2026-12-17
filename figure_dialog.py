# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Independent, experimental Figure Copy review dialog."""
from pathlib import Path
from urllib.parse import quote, urlencode
import json
from dev_mode import is_dev, DEV_SETTINGS
from PySide6.QtCore import Qt, QByteArray, QMimeData, QUrl, Signal, QRectF, QPointF, QSettings, QSize
from PySide6.QtGui import QImage, QPixmap, QPainter, QPen, QColor, QKeySequence, QShortcut, QIcon, QDesktopServices
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QListWidget,QListWidgetItem,QAbstractItemView,QCheckBox,QLineEdit,QComboBox,QSpinBox,QInputDialog,QFileDialog,QMessageBox,QApplication,QSplitter,QWidget,QSizePolicy,QColorDialog,QFormLayout,QDialogButtonBox,QToolButton,QButtonGroup,QPlainTextEdit,QScrollArea)
from PySide6.QtNetwork import QNetworkAccessManager,QNetworkRequest,QNetworkReply
from document_tabs import web_url
from toolbar_layout import TOOLBAR_ASSETS
from figure_copy import Figure,extract_svg,figure_engine,doi_candidates,compact_citation,DOI_RE,CITATION_PRESETS,CITATION_FIELDS,citation_fields,format_citation

class Preview(QLabel):
    gesture=Signal(float,float,float,float,bool,bool)
    def __init__(self):
        super().__init__();self.setAlignment(Qt.AlignmentFlag.AlignCenter);self.setMinimumSize(300,240);self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Ignored);self.setStyleSheet('background:#ffffff;border:1px solid #cdd4dd;');self.setFocusPolicy(Qt.FocusPolicy.StrongFocus);self.raw=None;self.start=None;self.end=None;self.boxes=[];self.setCursor(Qt.CursorShape.CrossCursor)
    def update_image(self,pix):self.raw=pix;self.fit_image()
    def fit_image(self):
        if self.raw is not None:
            dpr=self.devicePixelRatioF();size=QSize(round(self.contentsRect().width()*dpr),round(self.contentsRect().height()*dpr))
            pm=self.raw.scaled(size,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation);pm.setDevicePixelRatio(dpr);self.setPixmap(pm)
        self.update()
    def image_rect(self):
        p=self.pixmap();c=self.contentsRect()
        if p is None or p.isNull():return QRectF()
        size=p.deviceIndependentSize();return QRectF(c.center().x()-size.width()/2,c.center().y()-size.height()/2,size.width(),size.height())
    def normalized(self,p):
        r=self.image_rect();return (max(0,min(1,(p.x()-r.x())/r.width())),max(0,min(1,(p.y()-r.y())/r.height())))
    def resizeEvent(self,e):super().resizeEvent(e);self.fit_image()
    def mousePressEvent(self,e):
        if e.button()==Qt.MouseButton.LeftButton and self.image_rect().contains(e.position()):self.setFocus();self.start=e.position();self.end=self.start;self.update();e.accept();return
        super().mousePressEvent(e)
    def mouseMoveEvent(self,e):
        if self.start is not None:self.end=e.position();self.update();e.accept();return
        super().mouseMoveEvent(e)
    def mouseReleaseEvent(self,e):
        if self.start is not None and e.button()==Qt.MouseButton.LeftButton:
            a=self.start;b=e.position();self.start=self.end=None;self.update();x,y=self.normalized(a);xx,yy=self.normalized(b);drag=(b-a).manhattanLength()>4;multi=bool(e.modifiers()&(Qt.KeyboardModifier.ShiftModifier|Qt.KeyboardModifier.ControlModifier));self.gesture.emit(x,y,xx,yy,drag,multi);e.accept();return
        super().mouseReleaseEvent(e)
    def paintEvent(self,e):
        super().paintEvent(e);r=self.image_rect()
        if r.isEmpty():return
        p=QPainter(self);p.setClipRect(r);p.setPen(QPen(QColor('#387cbd'),1,Qt.PenStyle.DashLine));p.setBrush(QColor(67,140,210,28))
        for x,y,x1,y1 in self.boxes:p.drawRect(QRectF(r.x()+x*r.width(),r.y()+y*r.height(),(x1-x)*r.width(),(y1-y)*r.height()))
        if self.start is not None and self.end is not None:p.drawRect(QRectF(self.start,self.end).normalized())
        p.end()

class CitationPreferences(QDialog):
    def __init__(self,parent,values,fields):
        super().__init__(parent);self.setWindowTitle('Citation preferences');self.resize(650,370);self.fields=fields;self.color=values['color'];l=QVBoxLayout(self);form=QFormLayout();l.addLayout(form)
        self.preset=QComboBox();self.preset.addItems(['Custom']+list(CITATION_PRESETS));form.addRow('Preset',self.preset)
        self.template=QLineEdit(values['template']);form.addRow('Template',self.template)
        row=QHBoxLayout();self.token=QComboBox();self.token.addItems(list(CITATION_FIELDS));row.addWidget(self.token,1);b=QPushButton('Insert field');b.clicked.connect(lambda:self.template.insert('{'+self.token.currentText()+'}'));row.addWidget(b);form.addRow('Fields',row)
        self.font=QComboBox();self.font.addItems(['sans-serif','serif','monospace']);self.font.setCurrentText(values['family']);form.addRow('Font',self.font)
        self.size=QSpinBox();self.size.setRange(4,72);self.size.setValue(values['size']);self.size.setSuffix(' pt');form.addRow('Size',self.size)
        self.align=QComboBox();self.align.addItems(['left','center','right']);self.align.setCurrentText(values['align']);form.addRow('Footer alignment',self.align)
        row=QHBoxLayout();self.italic=QCheckBox('Italic');self.italic.setChecked(values['italic']);row.addWidget(self.italic);self.bold=QCheckBox('Bold');self.bold.setChecked(values['bold']);row.addWidget(self.bold);self.color_btn=QPushButton('Color');self.color_btn.clicked.connect(self.pick_color);row.addWidget(self.color_btn);form.addRow('Style',row)
        self.sample=QLabel();self.sample.setWordWrap(True);self.sample.setStyleSheet('background:white;padding:8px;color:#20252b');l.addWidget(self.sample);self.template.textChanged.connect(self.refresh);self.preset.currentTextChanged.connect(self.use_preset);self.refresh();self.update_color()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);l.addWidget(buttons)
    def use_preset(self,name):
        if name in CITATION_PRESETS:self.template.setText(CITATION_PRESETS[name])
    def refresh(self,*_):self.sample.setText(format_citation(self.template.text(),self.fields))
    def pick_color(self):
        c=QColorDialog.getColor(QColor(self.color),self)
        if c.isValid():self.color=c.name();self.update_color()
    def update_color(self):self.color_btn.setText(self.color)
    def values(self):return dict(template=self.template.text(),family=self.font.currentText(),size=self.size.value(),color=self.color,align=self.align.currentText(),italic=self.italic.isChecked(),bold=self.bold.isChecked())

class FigureDialog(QDialog):
    def __init__(self,parent,doc,index,rect):
        super().__init__(parent);self.source_doc=doc;self.source_index=index;self.source_rect=rect;self.fig,self.active_engine,self.engine_note=figure_engine(doc,index,rect);self.engine_mode="auto";self.pending_text=None;self.pending_style=None;self.setWindowTitle('Smart Figure Copy — Preview');self.resize(1180,780)
        self.network=QNetworkAccessManager(self);self.reply=None;self.fields=None;self.pmid='';self.settings=getattr(parent,'settings',None) or QSettings('Bayspair',DEV_SETTINGS if is_dev() else 'PDFEditor');self.citation_options=self.load_citation_options();self.shape_color='#d34435';self.last_box=None
        layout=QVBoxLayout(self);layout.addWidget(QLabel('Click or drag to select figure elements. Shift/Ctrl adds to selection. The source PDF is unchanged.'))
        engines=QHBoxLayout();layout.addLayout(engines);engines.addWidget(QLabel('Engine'));self.engine_buttons={};self.engine_group=QButtonGroup(self)
        for mode,label in [('auto','Smart Auto'),('native','Native PDF'),('svg','Editable SVG'),('raster','Raster')]:
            b=QToolButton();b.setText(label);b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon);b.setCheckable(True);b.setIcon(self.engine_icon(mode));b.setIconSize(QSize(24,24));self.engine_group.addButton(b);self.engine_buttons[mode]=b;engines.addWidget(b);b.clicked.connect(lambda checked=False,m=mode:self.switch_engine(m))
        self.engine_buttons['auto'].setChecked(True);engines.addStretch()
        row=QHBoxLayout();layout.addLayout(row);self.tool_mode='Select';self.tool_group=QButtonGroup(self);self.tool_group.setExclusive(True);self.tool_buttons={};row.addWidget(QLabel('Select / crop'));self.add_tool(row,'Select','rect_select','Select elements (click or drag a box)');self.add_tool(row,'Move','objects','Move selected figure elements by dragging');self.add_tool(row,'Crop to box','crop','Crop figure to dragged box');row.addSpacing(8);row.addWidget(QLabel('Draw'));self.add_tool(row,'Rectangle','shape_rect','Draw rectangle annotation');self.add_tool(row,'Ellipse','shape_ellipse','Draw ellipse annotation');self.add_tool(row,'Arrow','arrow','Draw arrow annotation');self.tool_buttons['Select'].setChecked(True);row.addSpacing(8);row.addWidget(QLabel('Selection'));self.selection_rule=QComboBox();self.selection_rule.addItems(['Overlap included','Contained only']);row.addWidget(self.selection_rule);self.button(row,'Select all',lambda:self.set_selection([k for k,_ in self.fig.objects()]));self.button(row,'Invert',self.invert);row.addStretch();row.addWidget(QLabel('Padding'));self.padding=QSpinBox();self.padding.setRange(0,40);self.padding.setValue(2);self.padding.setSuffix(' pt');row.addWidget(self.padding);self.button(row,'Trim whitespace',self.trim)
        split=QSplitter();layout.addWidget(split,1);self.preview=Preview();split.addWidget(self.preview);self.preview.gesture.connect(self.gesture)
        side=QWidget();sl=QVBoxLayout(side);self.count=QLabel('Drawing elements');sl.addWidget(self.count);self.items=QListWidget();self.items.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection);sl.addWidget(self.items,1)
        row=QHBoxLayout();sl.addLayout(row);self.kind=QComboBox();self.kind.addItems(['All','Text','Image','Line / shape','Likely panel labels']);row.addWidget(self.kind,1);self.button(row,'Select type',self.select_type)
        self.isolate=QCheckBox('Preview selected elements only');sl.addWidget(self.isolate);self.isolate.toggled.connect(self.redraw);self.items.itemSelectionChanged.connect(self.redraw)
        row=QHBoxLayout();sl.addLayout(row);self.button(row,'Remove',self.remove);self.button(row,'Keep only',self.keep);self.button(row,'Undo',self.undo);split.addWidget(side);split.setSizes([820,350])
        row=QHBoxLayout();layout.addLayout(row);self.button(row,'Add label…',self.add_label);row.addWidget(QLabel('Size'));self.size_spin=QSpinBox();self.size_spin.setRange(4,72);self.size_spin.setValue(10);self.size_spin.setSuffix(' pt');row.addWidget(self.size_spin);self.button(row,'Annotation color',self.pick_shape_color);row.addStretch();self.button(row,'Cancel placement',self.cancel_placement)
        layout.addWidget(QLabel('Citation source (only the entered DOI, PMID or title is sent for lookup)'))
        row=QHBoxLayout();layout.addLayout(row);self.doi=QComboBox();self.doi.setEditable(True);self.doi.addItems(doi_candidates(doc));self.doi.lineEdit().setPlaceholderText('DOI, PMID or article title');row.addWidget(self.doi,1);self.button(row,'Pick title from PDF',self.pick_title);self.fetch_button=self.button(row,'Fetch citation',self.fetch);self.button(row,'Open source',self.open_source);self.button(row,'Citation preferences…',self.customize)
        row=QHBoxLayout();layout.addLayout(row);self.citation=QLineEdit();self.citation.setPlaceholderText('Author et al., Journal (Year)');row.addWidget(self.citation,1);row.addWidget(QLabel('Figure'));self.figure_number=QLineEdit();self.figure_number.setPlaceholderText('2a');self.figure_number.setMaximumWidth(110);row.addWidget(self.figure_number);self.figure_number.textChanged.connect(self.refresh_citation)
        row=QHBoxLayout();layout.addLayout(row);self.button(row,'Copy citation',lambda:QApplication.clipboard().setText(self.citation.text()));self.button(row,'Place citation…',lambda:self.start_placement(self.citation.text(),self.citation_options));self.button(row,'Add citation below figure',self.footer);row.addStretch()
        self.status=QLabel('SVG preserves vectors; raster panels remain raster. Bounding-box selection is approximate; crop is not secure redaction.');self.status.setWordWrap(True);layout.addWidget(self.status)
        row=QHBoxLayout();layout.addLayout(row);self.button(row,'Copy figure',self.copy_figure);self.button(row,'Copy with citation',self.copy_with_citation);self.button(row,'Save SVG',lambda:self.save('svg'));self.button(row,'Save PNG',lambda:self.save('png'));self.button(row,'Save PDF',lambda:self.save('pdf'));self.save_citation=QCheckBox('Include citation in saves');row.addWidget(self.save_citation);row.addStretch();self.button(row,'Close',self.accept)
        self.shortcuts=[]
        for target in (self.preview,self.items):
            for seq,fn in [('Delete',self.remove),(QKeySequence.StandardKey.Undo,self.undo),('Escape',self.escape)]:
                sc=QShortcut(QKeySequence(seq),target);sc.setContext(Qt.ShortcutContext.WidgetShortcut);sc.activated.connect(lambda fn=fn:self.safe(fn));self.shortcuts.append(sc)
        self.isolate.setEnabled(self.active_engine!='native');self.reload();self.status.setText(self.engine_note)
    def engine_icon(self,mode):
        pm=QPixmap(32,32);pm.fill(Qt.GlobalColor.transparent);p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(QPen(QColor('#426c96'),2))
        if mode=='auto':
            p.drawLine(16,3,16,29);p.drawLine(3,16,29,16);p.drawLine(7,7,25,25);p.drawLine(7,25,25,7)
        elif mode=='native':
            p.drawRect(7,3,18,26);p.drawLine(10,11,22,11);p.drawLine(10,16,22,16);p.drawLine(10,21,19,21)
        elif mode=='svg':
            p.drawLine(5,25,16,6);p.drawLine(16,6,27,25);p.drawRect(3,23,4,4);p.drawRect(14,4,4,4);p.drawRect(25,23,4,4)
        else:
            p.drawRect(4,4,24,24)
            for i in (12,20):p.drawLine(i,4,i,28);p.drawLine(4,i,28,i)
        p.end();return QIcon(pm)
    def switch_engine(self,mode):
        if mode==self.engine_mode:return
        if self.fig.undo and QMessageBox.question(self,'Switch engine','Switching engines resets figure edits. Continue?')!=QMessageBox.StandardButton.Yes:
            self.engine_buttons[self.engine_mode].setChecked(True);return
        try:
            fig,active,note=figure_engine(self.source_doc,self.source_index,self.source_rect,mode)
            self.fig=fig;self.active_engine=active;self.isolate.setChecked(False);self.isolate.setEnabled(active!='native');self.engine_mode=mode;self.cancel_placement();self.render_key=None;self.reload();self.status.setText(note)
        except Exception as e:
            self.engine_buttons[self.engine_mode].setChecked(True);self.status.setText(str(e))
    def add_tool(self,row,mode,asset,tip):
        icon=QIcon()
        for suffix,dpr in (('',1.0),('@2x',2.0)):
            path=TOOLBAR_ASSETS/(asset+suffix+'.png');pm=QPixmap()
            if path.is_file() and pm.loadFromData(path.read_bytes(),'PNG'):
                pm.setDevicePixelRatio(dpr);icon.addPixmap(pm)
        if icon.isNull():
            pm=QPixmap(40,40);pm.fill(Qt.GlobalColor.transparent);p=QPainter(pm);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(QPen(QColor('#426c96'),2.5))
            if asset=='crop':
                p.drawLine(11,5,11,29);p.drawLine(11,29,35,29);p.drawLine(5,11,29,11);p.drawLine(29,11,29,35)
            else:
                p.drawLine(7,32,32,7);p.drawLine(32,7,19,7);p.drawLine(32,7,32,20)
            p.end();icon=QIcon(pm)
        b=QToolButton();b.setIcon(icon);b.setIconSize(QSize(22,22));b.setToolTip(tip);b.setAccessibleName(tip);b.setCheckable(True);self.tool_group.addButton(b);self.tool_buttons[mode]=b;row.addWidget(b);b.clicked.connect(lambda checked=False,m=mode:self.set_tool(m))
    def set_tool(self,mode):
        self.cancel_placement();self.tool_mode=mode;self.tool_buttons[mode].setChecked(True)
        self.preview.setCursor(Qt.CursorShape.OpenHandCursor if mode=='Move' else Qt.CursorShape.CrossCursor if mode!='Select' else Qt.CursorShape.ArrowCursor)
        self.status.setText(self.tool_buttons[mode].toolTip())
    def open_source(self):
        fields=self.fields or {};query=self.doi.currentText().strip();doi=fields.get('doi') or query.removeprefix('https://doi.org/').removeprefix('doi:').strip();pmid=fields.get('pmid') or query.lower().removeprefix('pmid:').strip()
        url='https://doi.org/'+quote(doi,safe='/') if DOI_RE.fullmatch(doi) else ('https://pubmed.ncbi.nlm.nih.gov/'+pmid+'/' if pmid.isdigit() else web_url(query))
        if url:QDesktopServices.openUrl(QUrl(url))
        else:self.status.setText('Enter a DOI or PMID, or fetch a citation first.')
    def button(self,row,text,fn):
        b=QPushButton(text);b.clicked.connect(lambda:self.safe(fn));row.addWidget(b);return b
    def safe(self,fn):
        try:fn()
        except Exception as e:QMessageBox.warning(self,'Smart Figure Copy',str(e))
    def selected(self):return [x.data(Qt.ItemDataRole.UserRole) for x in self.items.selectedItems()]
    def set_selection(self,keys,multi=False,toggle=False):
        keys=set(keys);current=set(self.selected()) if multi else set();keys=current.symmetric_difference(keys) if multi and toggle else current|keys
        self.items.blockSignals(True)
        first=None
        for i in range(self.items.count()):
            it=self.items.item(i);yes=it.data(Qt.ItemDataRole.UserRole) in keys;it.setSelected(yes)
            if yes and first is None:first=it
        if first is not None:self.items.scrollToItem(first)
        self.items.blockSignals(False);self.redraw()
    def reload(self):
        self.items.blockSignals(True);self.items.clear()
        for k,label in self.fig.objects():
            item=QListWidgetItem(f'{k} · {label}');item.setData(Qt.ItemDataRole.UserRole,k);self.items.addItem(item)
        self.items.blockSignals(False);self.redraw()
    def preview_scale(self):return min(5.,3000/max(self.fig.width,self.fig.height))
    def redraw(self,*_):
        try:
            keys=self.selected();self.count.setText(f'Drawing elements · {len(keys)} / {self.items.count()} selected');self.preview.boxes=[]
            for k in keys:
                b=self.fig.bounds(k)
                if b:self.preview.boxes.append(((b[0]-self.fig.x)/self.fig.width,(b[1]-self.fig.y)/self.fig.height,(b[2]-self.fig.x)/self.fig.width,(b[3]-self.fig.y)/self.fig.height))
            only=keys if self.isolate.isChecked() and keys else None
            # A normal selection only changes the overlay; avoid repeated SVG renders.
            cache=(id(self.fig.root),self.fig.serial,len(self.fig.undo),self.fig.width,self.fig.height,tuple(only or ()),self.items.count())
            if getattr(self,'render_key',None)!=cache:
                pix=self.fig.render(self.preview_scale(),only);self.preview.update_image(QPixmap.fromImage(self.image(pix)));self.render_key=cache
            self.preview.update()
        except Exception as e:self.status.setText('Preview failed: '+str(e))
    @staticmethod
    def image(pix):return QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format.Format_RGBA8888_Premultiplied).copy()
    def invert(self):self.set_selection(set(k for k,_ in self.fig.objects())-set(self.selected()))
    def select_type(self):
        k=self.kind.currentText()
        if k=='Likely panel labels':self.set_selection(self.fig.likely_panel_labels());return
        self.set_selection([i for i,l in self.fig.objects() if k=='All' or (k=='Text' and l.startswith('Text:')) or (k=='Image' and l=='Image') or (k=='Line / shape' and not l.startswith('Text:') and l!='Image')])
    def remove(self):self.fig.remove(self.selected());self.render_key=None;self.reload()
    def keep(self):
        if self.selected():
            try:self.fig.keep(self.selected());self.render_key=None;self.reload()
            except ValueError as e:self.status.setText(str(e))
    def undo(self):self.fig.restore();self.render_key=None;self.reload()
    def trim(self):
        if self.fig.trim(self.padding.value()):self.render_key=None;self.reload()
    def escape(self):self.set_tool('Select');self.set_selection([])
    def add_label(self):
        t,ok=QInputDialog.getText(self,'Add label','Text')
        if ok:self.start_placement(t)
    def pick_shape_color(self):
        c=QColorDialog.getColor(QColor(self.shape_color),self)
        if c.isValid():self.shape_color=c.name()
    def start_placement(self,text,style=None):
        if not text.strip():return
        self.set_tool('Select');self.pending_text=text;self.pending_style=style;self.isolate.setChecked(False);self.status.setText('Click the figure to place text (baseline position).')
    def cancel_placement(self):self.pending_text=None;self.pending_style=None
    def gesture(self,x,y,xx,yy,drag,multi):
        try:
            a=(self.fig.x+x*self.fig.width,self.fig.y+y*self.fig.height);b=(self.fig.x+xx*self.fig.width,self.fig.y+yy*self.fig.height);r=(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]));tool=self.tool_mode
            if self.pending_text is not None:
                opts=self.pending_style or dict(size=self.size_spin.value(),color=self.shape_color,family='sans-serif',italic=False,bold=False);self.fig.add_text(*a,self.pending_text,opts['size'],opts['color'],opts['family'],opts['italic'],opts['bold']);self.cancel_placement();self.render_key=None;self.reload();return
            if tool=='Move':
                keys=self.selected();hits=self.fig.select_point(*a,max(.5,2*self.fig.width/max(1,self.preview.image_rect().width())))
                if not keys or not any(self.fig.bounds(k) and self.fig.bounds(k)[0]<=a[0]<=self.fig.bounds(k)[2] and self.fig.bounds(k)[1]<=a[1]<=self.fig.bounds(k)[3] for k in keys):keys=hits
                if drag and self.fig.move(keys,b[0]-a[0],b[1]-a[1]):self.render_key=None;self.reload()
                self.set_selection(keys);return
            if tool=='Crop to box' and drag:
                self.fig.crop(r,self.padding.value());self.set_tool('Select');self.render_key=None;self.reload();return
            if tool in ('Rectangle','Ellipse','Arrow') and drag:
                self.fig.add_shape(tool.lower(),(*a,*b),self.shape_color);self.set_tool('Select');self.render_key=None;self.reload();return
            if tool=='Select':
                tolerance=2*self.fig.width/max(1,self.preview.image_rect().width());keys=self.fig.select_box(r,self.selection_rule.currentIndex()==1,tolerance=tolerance) if drag else self.fig.select_point(*a,max(0.5,tolerance*1.5));self.set_selection(keys,multi,not drag)
        except Exception as e:self.status.setText('Selection failed: '+str(e))
    def pick_title(self):
        # Independent document view: never change the parent editor or send text until Fetch.
        from text_layer import runs,flatten,selection_text
        from smart_copy import clean_copy
        import pymupdf as fitz
        doc=self.source_doc;dlg=QDialog(self);dlg.setWindowTitle('Select article title');dlg.resize(850,740);v=QVBoxLayout(dlg)
        v.addWidget(QLabel('Select title on the page or in the text below. Wrapped lines are joined automatically.'))
        nav=QHBoxLayout();v.addLayout(nav);nav.addWidget(QLabel('Page'));number=QSpinBox();number.setRange(1,len(doc));nav.addWidget(number);self.button(nav,'Previous',lambda:number.setValue(number.value()-1));self.button(nav,'Next',lambda:number.setValue(number.value()+1));nav.addStretch()
        preview=Preview();scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setWidget(preview);preview.setMinimumHeight(480);v.addWidget(scroll,3)
        text=QPlainTextEdit();text.setReadOnly(True);v.addWidget(text,1);title=QLineEdit();title.setPlaceholderText('Selected title');v.addWidget(title)
        current={}
        def show_page():
            page=doc[number.value()-1];layer=runs(page);items=flatten(layer);current.update(page=page,layer=layer,items=items)
            pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);preview.update_image(QPixmap.fromImage(QImage(pix.samples,pix.width,pix.height,pix.stride,QImage.Format.Format_RGB888).copy()));preview.boxes=[];preview.update();text.setPlainText(selection_text(layer,items));title.clear()
        def pick(x,y,xx,yy,drag,multi):
            if not drag:return
            page=current['page'];r=fitz.Rect(min(x,xx)*page.rect.width,min(y,yy)*page.rect.height,max(x,xx)*page.rect.width,max(y,yy)*page.rect.height)*page.derotation_matrix
            selected=[item for item in current['items'] if r.contains((item[2]['box'].tl+item[2]['box'].br)/2)]
            title.setText(clean_copy(selection_text(current['layer'],selected),'english'));preview.boxes=[(min(x,xx),min(y,yy),max(x,xx),max(y,yy))];preview.update()
        def from_text():
            selected=text.textCursor().selectedText().replace('\u2029','\n')
            if selected:title.setText(clean_copy(selected,'english'))
        text.selectionChanged.connect(from_text);preview.gesture.connect(pick);number.valueChanged.connect(lambda *_:show_page());show_page()
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel);use=buttons.addButton('Use title',QDialogButtonBox.ButtonRole.AcceptRole);buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);v.addWidget(buttons)
        if dlg.exec() and title.text().strip():self.doi.setEditText(title.text().strip())
    def load_citation_options(self):
        defaults=dict(template=CITATION_PRESETS['Presentation'],family='sans-serif',size=10,color='#555555',align='right',italic=False,bold=False)
        try:
            saved=json.loads(self.settings.value('figure/citation_options','{}'));defaults.update({k:v for k,v in saved.items() if k in defaults});defaults['size']=max(4,min(72,int(defaults['size'])))
            if defaults['align'] not in ('left','center','right'):defaults['align']='right'
        except (ValueError,TypeError,AttributeError):pass
        return defaults
    def customize(self):
        sample=self.fields or citation_fields({'author':[{'family':'Ikeda','given':'Kazuya'},{'family':'Example'}],'short-container-title':['Nat Methods'],'container-title':['Nature Methods'],'published':{'date-parts':[[2018]]},'volume':'15','page':'1045–1047','title':['Example article']},'10.1038/s41592-018-0212-y',self.figure_number.text())
        dlg=CitationPreferences(self,self.citation_options,sample)
        if dlg.exec():self.citation_options=dlg.values();self.settings.setValue('figure/citation_options',json.dumps(self.citation_options));self.settings.sync();self.refresh_citation()
    def refresh_citation(self,*_):
        if self.fields is not None:self.fields['figure']=self.figure_number.text().strip();self.fields['figure_suffix']=(', Fig. '+self.fields['figure']) if self.fields['figure'] else '';self.citation.setText(format_citation(self.citation_options['template'],self.fields))
    def footer(self):
        self.fig.add_footer(self.citation.text(),**{k:v for k,v in self.citation_options.items() if k!='template'});self.render_key=None;self.reload()
    def copy_with_citation(self):
        # Produce a temporary copy, not a persistent duplicate footer.
        if not self.citation.text().strip():return self.copy_figure()
        original=self.fig;self.fig=original.clone();
        try:self.fig.add_footer(self.citation.text(),**{k:v for k,v in self.citation_options.items() if k!='template'});self.copy_figure()
        finally:self.fig=original
    def request(self,url,callback):
        req=QNetworkRequest(QUrl(url));req.setTransferTimeout(12000);req.setRawHeader(b'Accept',b'application/json');self.fetch_button.setEnabled(False);self.reply=self.network.get(req);self.reply.finished.connect(lambda:self.finish_request(callback))
    def finish_request(self,callback):
        reply=self.reply;self.reply=None;self.fetch_button.setEnabled(True)
        try:
            if reply.error()!=QNetworkReply.NetworkError.NoError:raise ValueError(reply.errorString())
            callback(json.loads(bytes(reply.readAll())))
        except Exception as e:self.status.setText('Citation lookup failed: '+str(e))
        finally:reply.deleteLater()
    def fetch(self):
        if self.reply is not None:return
        query=self.doi.currentText().strip();doi=query.removeprefix('https://doi.org/').removeprefix('doi:').strip();self.pmid='';self.status.setText('Looking up citation…')
        if DOI_RE.fullmatch(doi):self.fetch_doi(doi);return
        pmid=query.lower().removeprefix('pmid:').strip()
        if pmid.isdigit():
            self.request('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?'+urlencode(dict(db='pubmed',id=pmid,retmode='json')),lambda data:self.finish_pmid(data,pmid));return
        if len(query)<5:raise ValueError('Enter a DOI, PMID or article title.')
        self.request('https://api.crossref.org/works?'+urlencode({'query.title':query,'rows':5}),self.finish_title)
    def fetch_doi(self,doi):self.request('https://api.crossref.org/works/'+quote(doi,safe='/'),lambda data:self.finish_doi(data,doi))
    def finish_doi(self,data,doi):
        m=data['message'];actual=m.get('DOI','')
        if actual.lower()!=doi.lower():raise ValueError('Returned DOI does not match.')
        self.set_citation(m,actual)
    def finish_pmid(self,data,pmid):
        m=data['result'][pmid];doi=next((a['value'] for a in m.get('articleids',[]) if a.get('idtype')=='doi'),'');self.pmid=pmid
        if doi:self.fetch_doi(doi);return
        authors=[{'name':a['name']} for a in m.get('authors',[]) if a.get('name')];year=m.get('pubdate','')[:4];msg={'author':authors,'title':[m.get('title','')],'short-container-title':[m.get('source','')],'container-title':[m.get('fulljournalname','')],'volume':m.get('volume',''),'issue':m.get('issue',''),'page':m.get('pages','')}
        if year.isdigit():msg['published']={'date-parts':[[int(year)]]}
        self.set_citation(msg,'')
    def finish_title(self,data):
        results=[m for m in data['message']['items'] if m.get('DOI')]
        if not results:raise ValueError('No matching articles.')
        labels=[f"{i+1}. {(m.get('title') or ['Untitled'])[0]} — {(m.get('container-title') or [''])[0]}" for i,m in enumerate(results)];label,ok=QInputDialog.getItem(self,'Choose citation','Confirm the matching article:',labels,0,False)
        if ok:
            m=results[labels.index(label)];self.set_citation(m,m['DOI'])
        else:self.status.setText('Citation selection cancelled.')
    def set_citation(self,data,doi):self.fields=citation_fields(data,doi,self.figure_number.text(),self.pmid);self.refresh_citation();self.status.setText('Check source: '+self.fields['title'])
    def copy_figure(self):
        # Preserve the previously verified vector clipboard formats and ordering.
        m=QMimeData();
        if self.active_engine=='svg':m.setData('image/svg+xml',QByteArray(self.fig.svg()))
        m.setData('application/pdf',QByteArray(self.fig.pdf_bytes()));m.setImageData(self.image(self.fig.render(min(4,2400/max(self.fig.width,self.fig.height)))));QApplication.clipboard().setMimeData(m)
        self.status.setText('Copied PDF and bitmap'+(' and editable SVG.' if self.active_engine=='svg' else '. Save PDF to preserve native vectors.'))
    def save(self,kind):
        path,_=QFileDialog.getSaveFileName(self,'Save figure','Figure.'+kind,kind.upper()+' (*.'+kind+')')
        if not path:return
        p=Path(path);p=p if p.suffix.lower()=='.'+kind else p.with_suffix('.'+kind)
        fig=self.fig
        if self.save_citation.isChecked() and self.citation.text().strip():
            fig=fig.clone();fig.add_footer(self.citation.text(),**{k:v for k,v in self.citation_options.items() if k!='template'})
        if kind=='svg':
            if self.active_engine!='svg' and QMessageBox.question(self,'Raster SVG','This engine exports SVG with embedded bitmap artwork. Save PDF for native vectors. Continue?')!=QMessageBox.StandardButton.Yes:return
            p.write_bytes(fig.svg())
        elif kind=='pdf':p.write_bytes(fig.pdf_bytes())
        else:p.write_bytes(fig.render(min(4,4000/max(fig.width,fig.height))).tobytes('png'))
        self.status.setText('Saved '+p.name)
