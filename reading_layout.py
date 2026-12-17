# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Geometry and grouping shared by the read-only multipage view."""

def page_rows(count,mode):
    if mode not in ('continuous','spread'):raise ValueError('Invalid multipage layout')
    step=2 if mode=='spread' else 1
    return [tuple(range(i,min(i+step,count))) for i in range(0,count,step)]

def fit_scale(sizes,mode,width,gap=12):
    rows=page_rows(len(sizes),mode)
    if not rows:return 1.0
    return max(.15,min(3,min((width-2*gap-(len(row)-1)*gap)/sum(sizes[i][0] for i in row) for row in rows)))
