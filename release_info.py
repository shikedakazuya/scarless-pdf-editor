# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Shared release metadata and portable storage resolution."""
from pathlib import Path
import sys
APP = 'Bayspair PDF Editor'
VERSION = '1.0.7'
DISPLAY_NAME = 'Scarless PDF Editor'
COPYRIGHT = 'Copyright (c) 2026 Kazuya Ikeda'
SPONSOR = 'Bayspair'
PROJECT_SITE = 'https://scarlessediting.com/'
WEBSITE = 'https://bayspair.com/'
DOWNLOAD_PAGE = PROJECT_SITE + '#download'
LICENSES_PAGE = PROJECT_SITE + 'licenses/'
LICENSE_CATALOG_NAME = 'Scarless_Licenses_Catalog.json'
SOURCE_URL = LICENSES_PAGE + '?version=' + VERSION
ROOT = Path(__file__).resolve().parent

def portable_dir(base=None):
    if base is None:
        from dev_mode import is_dev
        if is_dev():return None
        base = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else ROOT
    base = Path(base)
    return base / 'UserData' if (base / 'portable.flag').is_file() else None
