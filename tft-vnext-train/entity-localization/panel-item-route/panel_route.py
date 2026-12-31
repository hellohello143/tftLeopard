"""Opt-in broad region panel square discovery. Existing world proposals are untouched."""
from pathlib import Path
import sys,math
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent.parent/'item-localization'))
from slot_discovery import discover

def search_geometry(size,panel):
    """Only an explicitly reviewed complete selected-detail-panel rectangle."""
    if panel is None:return None
    if type(panel) is not dict or panel.get('panel_state')!='reviewed_visible_outer_panel':return None
    box=panel.get('panel_outer_xyxy')
    if type(box) is not list or len(box)!=4 or any(type(n) is not int for n in box):return None
    W,H=size;l,t,r,b=box;w=r-l;h=b-t
    if not(0<=l<r<=W and 0<=t<b<=H and 80<=w<=384 and 200<=h<=960 and w<=.25*W and h<=.9*H):
        return None
    return [l,t+math.floor(.45*h),r,t+math.ceil(.75*h)],round(.30*w)

def panel_proposals(im,panel=None):
    if type(panel) is not dict or panel.get('panel_state')!='reviewed_visible_outer_panel':return []
    geom=search_geometry(im.size,panel)
    if geom is None:return []
    (l,t,r,b),hint=geom
    local=np.asarray(im.crop((l,t,r,b)).convert('RGB'))
    items=discover(local,(0,0,r-l,b-t),size_hint=hint,max_candidates=8)
    return [dict(source_item_like_xyxy=[int(q[0]+l),int(q[1]+t),int(q[2]+l),int(q[3]+t)],
                 ranking_score=z['geometric_edge_score'],route='verified_panel_roi_candidate',
                 identity=None,holder_id=None,equipped=None,status='unreviewed_candidate',
                 geometry_verified=False)
            for z in items for q in (z['hint_xyxy'],)]
