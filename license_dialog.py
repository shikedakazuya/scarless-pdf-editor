# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Offline license view. URLs open only when the user clicks them."""
from pathlib import Path
import html,json,sys,urllib.parse
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog,QVBoxLayout,QTabWidget,QTextBrowser,QPlainTextEdit,QComboBox,QDialogButtonBox,QLabel
from release_info import LICENSE_CATALOG_NAME as CATALOG_NAME, LICENSES_PAGE as PAGE, SOURCE_URL
from release_info import VERSION,DISPLAY_NAME

def resource_roots():
    roots=[Path(__file__).resolve().parent]
    if getattr(sys,'frozen',False):
        exe=Path(sys.executable).resolve()
        roots+=[exe.parent,exe.parent.parent/'Resources',Path(getattr(sys,'_MEIPASS',exe.parent))]
    return roots

def find_resource(name):
    return next((r/name for r in resource_roots() if (r/name).exists()),None)

def load_catalog():
    p=find_resource(CATALOG_NAME)
    if p:
        try:return json.loads(p.read_text(encoding='utf-8'))
        except (ValueError,OSError):pass
    return None

def esc(v):return html.escape(str(v if v is not None else 'Unverified'))

def link(url,label=None):
    if isinstance(url,str) and urllib.parse.urlsplit(url).scheme=='https':return f'<a href="{esc(url)}">{esc(label or url)}</a>'
    return 'Not yet confirmed'

def overview(j):
    if not j:return f'<h2>{esc(DISPLAY_NAME)} {esc(VERSION)}</h2><p>License catalog not available in this development build.</p><p>{link(SOURCE_URL,"Official Source Code & Licenses")}</p>'
    r=next((x for x in j.get('releases',[]) if x.get('version')==VERSION),None)
    s=f'<h2>{esc(j.get("product"))} {esc(VERSION)}</h2><p>{esc(j.get("copyright"))}<br>Founding Sponsor: {esc(j.get("founding_sponsor"))}<br>{esc(j.get("license",{}).get("name"))}</p>'
    s+=f'<p>{link(j.get("licenses_page",PAGE)+"?version="+VERSION,"Official Source Code & Licenses")}</p>'
    if not r:return s+'<p>No matching build entry.</p>'
    s+='<p>Platform: '+esc(', '.join(r['platforms']))+'<br>Build date: '+esc(r.get('build_datetime'))+'</p>'
    s+='<p>Application source: '+link(r.get('source_url'))+'<br>Build scripts: '+link(r.get('build_scripts_url'))+'<br>Build instructions: '+link(r.get('build_instructions_url'))+'</p>'
    if not r.get('source_url') and r.get('planned_source_url'):
        s+='<p>Planned source archive (publication not verified): '+link(r['planned_source_url'],r.get('source_archive'))+'</p>'
    s+='<p>Source requests: '+esc(j.get('source_request',{}).get('email'))+'</p>'
    if not r.get('dependencies_complete'):s+='<p><b>Dependency review incomplete.</b> Unverified entries are marked below. See the public page for publication updates.</p>'
    s+='<h3>Bundled dependencies</h3><table cellspacing="5" cellpadding="3"><tr><th>Component</th><th>Version</th><th>License</th><th>Source</th></tr>'
    for d in r.get('dependencies',[])+r.get('unverified_dependencies',[]):
        status=d.get('unverified_reason');license=esc(d.get('license'))
        if d.get('license_url'):license+=' ('+link(d['license_url'],'terms')+')'
        s+=f'<tr><td>{esc(d.get("name"))}</td><td>{esc(d.get("version"))}</td><td>{license}</td><td>{link(d.get("source_url"),"Source")}</td></tr>'
        if status:s+=f'<tr><td colspan="4"><i>Review: {esc(status)}</i></td></tr>'
        if d.get('fallback_source_url'):s+='<tr><td colspan="4">'+link(d['fallback_source_url'],'Alternative source')+'</td></tr>'
    return s+'</table>'

def show_dialog(parent):
    dlg=QDialog(parent);dlg.setWindowTitle('Open Source & Licenses');dlg.resize(860,650);layout=QVBoxLayout(dlg)
    tabs=QTabWidget();layout.addWidget(tabs)
    j=load_catalog();browser=QTextBrowser();browser.setOpenExternalLinks(True);browser.setHtml(overview(j));tabs.addTab(browser,'Overview')
    agpl=QPlainTextEdit();agpl.setReadOnly(True);p=find_resource('LICENSE');agpl.setPlainText(p.read_text(encoding='utf-8',errors='replace') if p else 'License text unavailable.');tabs.addTab(agpl,'GNU AGPL v3')
    from PySide6.QtWidgets import QWidget
    w=QWidget();v=QVBoxLayout(w);combo=QComboBox();v.addWidget(combo);notice=QPlainTextEdit();notice.setReadOnly(True);v.addWidget(notice)
    paths=[]
    for name in ('THIRD_PARTY_NOTICES.md','OCR_APACHE_LICENSE.txt'):
        p=find_resource(name)
        if p:paths.append((name,p))
    root=find_resource('ThirdPartyNotices')
    if root:
        paths.extend((p.relative_to(root).as_posix(),p) for p in sorted(root.rglob('*')) if p.is_file() and p.stat().st_size<=20_000_000)
    for label,p in paths:combo.addItem(label,str(p))
    def change(index):
        try:notice.setPlainText(Path(combo.itemData(index)).read_text(encoding='utf-8',errors='replace'))
        except (OSError,TypeError):notice.setPlainText('Notice not available.')
    combo.currentIndexChanged.connect(change);change(combo.currentIndex());tabs.addTab(w,'Third-party notices')
    raw=QPlainTextEdit();raw.setReadOnly(True);raw.setPlainText(json.dumps(j,ensure_ascii=False,indent=2) if j else 'No bundled JSON.');tabs.addTab(raw,'Build details')
    buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);buttons.rejected.connect(dlg.reject);layout.addWidget(buttons);dlg.exec()
