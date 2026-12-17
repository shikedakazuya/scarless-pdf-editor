# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Reversible masking and a fresh, image-only disclosure copy.

Only pixels are transferred to the exported PDF, never original PDF objects.
The opaque mask is also applied directly to final rendered pixels, after all
page content and annotations have been composited. No OCR layer is generated.
"""
import math
import os
import tempfile
from pathlib import Path
import pymupdf as fitz

MASK_SUBJECT = 'Bayspair pending redaction (NOT secure)'


def pending_masks(page):
    return [fitz.Rect(a.rect) for a in page.annots() or ()
            if a.type[0] == fitz.PDF_ANNOT_SQUARE and a.info.get('subject') == MASK_SUBJECT]


def mask_count(doc):
    return sum(len(pending_masks(page)) for page in doc)


def add_mask(pdf, index, rect):
    r = fitz.Rect(rect).normalize()
    if not r.is_valid or r.is_empty or r.is_infinite:
        raise ValueError('Select a non-empty area.')
    def op(doc):
        page = doc[index]
        clipped = r & (page.rect * page.derotation_matrix)
        if clipped.is_empty:
            raise ValueError('Mask must be inside the page.')
        a = page.add_rect_annot(clipped)
        a.set_info(title='Bayspair PDF Editor', subject=MASK_SUBJECT, content='')
        a.set_colors(stroke=(0, 0, 0), fill=(0, 0, 0))
        a.set_border(width=0)
        a.set_flags(fitz.PDF_ANNOT_IS_PRINT)
        a.set_opacity(1)
        a.update()
    pdf.change(op)


def export_secure(pdf, path, dpi=300, progress=None):
    """Export only visible, finally masked RGB pixels into a newly created PDF.

    This intentionally sacrifices text/search, forms, links, layers and vectors
    on ALL pages. Hidden source objects and previous revisions are never copied.
    The source PDF and its undo stack remain untouched. The destination is
    replaced atomically after successful generation.
    """
    pdf.ensure_editable()
    path = Path(path)
    if pdf.path and path.resolve() == pdf.path.resolve():
        raise ValueError('Choose a different filename for the disclosure copy.')
    if pdf.path and path.exists() and os.path.samefile(path, pdf.path):
        raise ValueError('Choose a different filename for the disclosure copy.')
    if dpi not in (150, 200, 300, 400, 600):
        raise ValueError('Unsupported export resolution.')
    if not mask_count(pdf.doc):
        raise ValueError('No pending masks. Use the Black mask tool first.')
    if not path.parent.is_dir():
        raise ValueError('Output folder does not exist.')
    factor = dpi / 72
    matrix = fitz.Matrix(factor, factor)
    fd, tmp = tempfile.mkstemp(suffix='.pdf', dir=path.parent)
    os.close(fd)
    try:
        with fitz.open() as out:
            for i, page in enumerate(pdf.doc):
                if progress is not None:
                    progress(i, len(pdf.doc))
                if page.rect.width * page.rect.height * factor**2 > 80_000_000:
                    raise ValueError(f'Page {i+1} is too large at this resolution. Choose a lower DPI.')
                masks = pending_masks(page)
                pm = page.get_pixmap(matrix=matrix, colorspace=fitz.csRGB, alpha=False, annots=True)
                for rect in masks:
                    r = rect * page.rotation_matrix * matrix
                    # Round outward and include one extra pixel for antialiasing.
                    box = fitz.IRect(math.floor(r.x0)-1, math.floor(r.y0)-1,
                                     math.ceil(r.x1)+1, math.ceil(r.y1)+1) & pm.irect
                    if not box.is_empty and not pm.set_rect(box, (0, 0, 0)):
                        raise RuntimeError('Could not apply the pixel mask.')
                target = out.new_page(width=page.rect.width, height=page.rect.height)
                target.insert_image(target.rect, pixmap=pm, keep_proportion=False)
                del pm
            out.set_metadata({})
            out.save(tmp, garbage=4, deflate=True)
        # Independently reopen: only page images, no extractable text/annots/forms.
        with fitz.open(tmp) as check:
            if len(check) != len(pdf.doc) or check.embfile_count():
                raise RuntimeError('Export structure verification failed.')
            for page in check:
                if page.get_text().strip() or list(page.annots() or ()) or list(page.widgets() or ()) or page.get_links():
                    raise RuntimeError('Unexpected interactive content in disclosure copy.')
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
