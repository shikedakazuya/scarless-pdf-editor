# SPDX-License-Identifier: AGPL-3.0-only
"""Development channel identity; never enabled by the production builder."""
import os, sys
DEV_ENV='SCARLESS_DEVELOPMENT'
DEV_NAME='Scarless PDF Editor Dev'
DEV_BUNDLE_ID='com.bayspair.pdfeditor.dev'
DEV_SETTINGS='PDFEditorDev'

def is_dev():
    return bool(getattr(sys,'_scarless_dev',False)) if getattr(sys,'frozen',False) else os.environ.get(DEV_ENV)=='1'
