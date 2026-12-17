# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Conservative serialization and round-trip validation before replacing a PDF."""
from hashlib import sha256
import pymupdf as f

class UnsafeSave(ValueError):
    pass

def page_signature(page):
    # Bounded per-page memory; keep only a hash, not full page images in RAM.
    scale=min(2,2400/max(page.rect.width,page.rect.height,1))
    pix=page.get_pixmap(matrix=f.Matrix(scale,scale),alpha=False)
    return (tuple(page.rect),tuple(page.cropbox),page.rotation,pix.width,pix.height,pix.n,
            sha256(pix.samples_mv).digest(),sha256(page.get_text().encode('utf-8')).digest())

def save_signature(doc, *, fresh=False):
    # MuPDF may reuse an image/stamp rendering cache after its rectangle changes.
    # Clear MuPDF's resource store without invalidating live page references.
    # Both documents must be rendered from a cold store, not from cached zooms.
    if fresh:f.TOOLS.store_shrink(100)
    return tuple(page_signature(p) for p in doc)

def verify_roundtrip(expected,candidate):
    f.TOOLS.store_shrink(100)
    if len(expected)!=len(candidate):raise UnsafeSave('Save verification failed: page count changed. Original file was not replaced.')
    for i,(before,page) in enumerate(zip(expected,candidate)):
        after=page_signature(page)
        if before!=after:
            differences=[]
            if before[:6]!=after[:6]:differences.append('page geometry')
            if before[6]!=after[6]:differences.append('appearance')
            if before[7]!=after[7]:differences.append('text')
            raise UnsafeSave(f'Save verification failed: page {i+1} '+', '.join(differences)+' changed. Original file was not replaced. Your edits are still open; do not close the document if you need to recover them.')


def signed_pdf_policy(doc):
    """Detect signed PDF dictionaries; this is not cryptographic verification.

    Conservatively protect approval signatures and certification signatures.
    An empty signature widget is not itself a completed signature.
    """
    catalog=doc.pdf_catalog()
    if doc.xref_get_key(catalog,'Perms/DocMDP')[0] != 'null':
        return 'Certified PDF: existing digital signature protected. Editing is disabled; save an unchanged copy or obtain an unsigned original.'
    for x in range(1,doc.xref_length()):
        if doc.xref_get_key(x,'ByteRange')[0]!='null' and doc.xref_get_key(x,'Contents')[0]!='null':
            return 'Digitally signed PDF: editing is disabled to preserve existing signatures. Save an unchanged copy or obtain an unsigned original.'
    # A repaired signed file cannot safely be rewritten either.
    if doc.is_repaired and doc.get_sigflags()>0:
        return 'Possibly digitally signed PDF: editing is disabled to protect existing signatures.'
    return ''
