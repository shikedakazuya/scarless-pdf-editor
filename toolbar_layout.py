# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
from pathlib import Path
TOOLBAR_ASSETS=Path(__file__).resolve().parent/'toolbar_assets'
TOOLBAR_ITEMS=('open','save','saveas','|','undo','redo','|','smart_select','view','rect_select','smart_copy','direct','text','move_text','|','highlight','underline','strikeout','double_strikeout','squiggly','circle','checkmark','xmark','note','erase','shape_rect','shape_ellipse','|','image','stamp','signature','objects','black_mask','redact','secure_export','|','left','right','|','find','ocr')

PAGE_TOOLBAR_ITEMS=('insert','blank','up','down','extract','delete')

READING_LAYOUT_ITEMS=(('single','Single page'),('continuous','Continuous'),('spread','Two pages'))
