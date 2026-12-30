"""Opt-in, untrained full-frame marker-to-body box projection.

A character does not shrink as a colored health segment depletes. Estimate a
nominal full-width marker from raster scale, only trusting an unusually wide
visible core as evidence for a larger scale. This remains a display prior,
not verification of body pixels or even a real unit. Crops may invalidate it.
"""
import math

def stable_box(marker,frame_size):
    w,h=frame_size;x,y,u,v=map(float,marker)
    if not all(math.isfinite(t) for t in (x,y,u,v,w,h)) or not (w>=1 and h>=1 and 0<=x<u<=w and 0<=y<v<=h):raise ValueError('valid source raster and marker required')
    # Based on a nominal raster-relative UI bar, not the remaining HP value.
    # The prior defines what gets tested; no game pixels/labels used for fitting.
    nominal=.040*w;sw=u-x
    full=max(nominal,min(sw,1.4*nominal))
    cx=x+.5*full;perspective=min(1.,max(0.,v/h))
    bw=full*(.80+.32*perspective);bh=full*(.98+.50*perspective)
    top=v+.075*full
    left=max(0,min(w-1,round(cx-bw*.5)));top=max(0,min(h-1,round(top)))
    right=max(left+1,min(w,round(cx+bw*.5)));bottom=max(top+1,min(h,round(top+bh)))
    return [left,top,right,bottom]

def project(markers,frame_size):
    return [dict(m,estimated_body_xyxy=stable_box(m['marker_xyxy'],frame_size),
        geometry_method='raster_nominal_bar_v1',foot_observed=False,entity_kind='unknown',
        occupancy='unknown',evidence_status='unreviewed_candidate') for m in markers]
