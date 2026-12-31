"""Fixed proposal-budget complement; no duplicate suppression or identity claims."""
import hashlib,io,sys
from pathlib import Path
from PIL import Image
from silhouette import locate as silhouette
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'thumbnail-ridges-fast'))
from fast_ridges import locate as ridge
def candidates(im,arm,scene='unknown'):
 if scene!='board_verified':return []
 methods={'ridge8':(8,0),'ridge16':(16,0),'ridge24':(24,0),'silhouette8':(0,8),'silhouette16':(0,16),'silhouette24':(0,24),'mixed16':(8,8),'mixed24':(16,8)}
 if arm not in methods:raise ValueError('unknown arm')
 r,s=methods[arm];out=[]
 if r:
    out.extend(dict(bbox_xyxy_px=v['body_xyxy'],proposal_origin='marker_ridge',rank_score=v['score'],status='unreviewed_region',identity=None,owner=None,cell=None,occupancy='unknown',foot_contact_observed=False) for v in ridge(im,r))
 if s:
    out.extend(dict(v,proposal_origin='compact_silhouette') for v in silhouette(im,s))
 return out
def run(data,arm='mixed24',scene='unknown'):
 with Image.open(io.BytesIO(data)) as im:
    rr=candidates(im,arm,scene);size=list(im.size)
 return dict(source_sha256=hashlib.sha256(data).hexdigest(),frame_size=size,coordinates='source_pixel_xyxy_half_open',scene_argument=scene,arm=arm,candidates=rr,canonical_state=None,state_write=False)
