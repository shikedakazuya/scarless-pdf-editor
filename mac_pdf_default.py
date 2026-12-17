# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""User-initiated PDF association through NSWorkspace (macOS 12+)."""
from pathlib import Path
from datetime import datetime, timezone
import sys
BUNDLE_ID='com.bayspair.pdfeditor'
PDF_UTI='com.adobe.pdf'
SETTER='setDefaultApplicationAtURL_toOpenContentType_completionHandler_'
GETTER='URLForApplicationToOpenContentType_'


def log_path():
    return Path.home()/'Library'/'Logs'/'Scarless PDF Editor'/'association.log'


def log(message):
    # Diagnostics must never prevent the editor from opening.
    if sys.platform!='darwin':return
    try:
        path=log_path();path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('a',encoding='utf-8') as f:
            f.write(f'{datetime.now(timezone.utc).isoformat()} {message}\n')
    except OSError:pass


def installed_bundle():
    if sys.platform!='darwin' or not getattr(sys,'frozen',False):return None
    # Resolve symlinks, but also accept a logical /Applications path.
    exe=Path(sys.executable).absolute()
    for candidate in (exe,exe.resolve()):
        for p in candidate.parents:
            if p.suffix.lower()=='.app':
                if any(p.is_relative_to(root) for root in (Path('/Applications'),Path.home()/'Applications')):return p
                break
    return None


def _workspace():
    from AppKit import NSWorkspace
    from UniformTypeIdentifiers import UTType
    ws=NSWorkspace.sharedWorkspace();typ=UTType.typeWithIdentifier_(PDF_UTI)
    if typ is None:raise RuntimeError('macOS did not resolve the PDF content type.')
    return ws,typ


def check_api():
    """Read-only check; use in a frozen build probe without changing preferences."""
    ws,typ=_workspace()
    for method in (GETTER,SETTER):
        if not callable(getattr(ws,method,None)):
            raise RuntimeError('NSWorkspace API unavailable: '+method)
    return ws,typ


def current_default():
    from Foundation import NSBundle
    ws,typ=_workspace();url=getattr(ws,GETTER)(typ)
    if url is None:return None,None
    path=Path(str(url.path()))
    bundle=NSBundle.bundleWithURL_(url)
    identifier=bundle.bundleIdentifier() if bundle else None
    return path,str(identifier) if identifier else None


def is_default():
    path,identifier=current_default();installed=installed_bundle()
    result=bool(identifier==BUNDLE_ID and path is not None and
                (installed is None or path.resolve()==installed.resolve()))
    log(f'Default PDF app: {path} ({identifier}); installed: {installed}; matches: {result}')
    return result


def request_default(callback):
    from Foundation import NSURL,NSBundle
    bundle=installed_bundle()
    if bundle is None:raise ValueError('Move Scarless PDF Editor to Applications first.')
    url=NSURL.fileURLWithPath_(str(bundle))
    candidate=NSBundle.bundleWithURL_(url)
    if not candidate or candidate.bundleIdentifier()!=BUNDLE_ID:
        raise RuntimeError('The installed app bundle has an unexpected bundle identifier.')
    ws,typ=check_api()
    log(f'Requesting PDF association for {bundle}')
    def completed(error):
        try:
            message=f'{error.localizedDescription()} ({error.domain()} {error.code()})' if error is not None else ''
        except Exception as exc:message=str(exc)
        log('NSWorkspace completion: '+(message or 'no error; verification pending'))
        callback(message)
    getattr(ws,SETTER)(url,typ,completed)
