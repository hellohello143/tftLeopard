"""Experimental visual evidence for routing a frame to private carousel review, never a state writer."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"carousel-offers"))
from offer_badges import locate

def evidence(img):
    hints=locate(img,scene="carousel_observed",top_k=16); pts=[c['point_xy_px'] for c in hints]
    w,h=img.size
    if pts:
        span_x=(max(x for x,y in pts)-min(x for x,y in pts))/w
        span_y=(max(y for x,y in pts)-min(y for x,y in pts))/h
    else: span_x=span_y=0
    # Requires multiple independent markers with real 2-D spread, not a horizontal HUD row.
    passes=len(pts)>=4 and span_x>=.12 and span_y>=.07
    return {"candidate_phase":"carousel_visual_evidence" if passes else "unknown","verified_phase":None,"marker_count":len(pts),"spread_xy_norm":[round(span_x,3),round(span_y,3)],"state_write":False}
