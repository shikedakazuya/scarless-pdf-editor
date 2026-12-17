# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 Kazuya Ikeda
"""Display-only raster sizing; PDF coordinates and exported files are unchanged."""
import math
QUALITY_FACTORS={'standard':1.0,'high':2.0,'ultra':3.0}
MAX_PIXELS=24_000_000

def raster_plan(width,height,zoom,dpr=1.0,quality='high'):
    logical=(max(1,round(width*zoom)),max(1,round(height*zoom)))
    area=logical[0]*logical[1]
    # Do not oversample large pages indefinitely. At extreme zoom retain at
    # least the logical display resolution, as previous versions did.
    limit=max(1.0,math.sqrt(MAX_PIXELS/max(1,area)))
    effective_dpr=max(1.0,min(float(dpr),limit))
    target=tuple(max(1,round(n*effective_dpr)) for n in logical)
    factor=min(limit,effective_dpr*QUALITY_FACTORS.get(quality,2.0))
    return logical,target,effective_dpr,zoom*factor
