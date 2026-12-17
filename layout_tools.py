# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Layout geometry for page-relative positioning, in unrotated PDF points."""
import pymupdf as f

def aligned_rect(rect,bounds,mode,top=None,margin=0):
    rect,bounds=f.Rect(rect),f.Rect(bounds)
    if rect.width>bounds.width-2*margin+.01:raise ValueError('Object does not fit within page margins.')
    if mode=='left': x=bounds.x0+margin
    elif mode=='center': x=(bounds.x0+bounds.x1-rect.width)/2
    elif mode=='right': x=bounds.x1-margin-rect.width
    else:raise ValueError('Unknown alignment.')
    y=rect.y0 if top is None else top
    return f.Rect(x,y,x+rect.width,y+rect.height)

def move_text(pdf,index,run,dx=0,dy=0,align=None,font_dirs=(),margin=0):
    from native_move import move_native
    page=pdf.doc[index]
    if page.rotation:raise ValueError('Rotate page upright before moving text.')
    if run['alpha']!=255:raise ValueError('Only visible, opaque native text can be moved safely.')
    if align is not None:
        target=aligned_rect(run['box'],page.rect*page.derotation_matrix,align,run['box'].y0+dy,margin)
        dx=target.x0-run['box'].x0
    return move_native(pdf,index,run,dx,dy)
