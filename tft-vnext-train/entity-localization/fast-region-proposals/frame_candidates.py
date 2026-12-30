"""Read a local still into source-bound, non-authoritative mapping hints."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from native_marker import load_backend
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'v2'));from weights import load
sys.path.insert(0,str(E/'optimization/code'));import optimized_proposals_v2 as prior
def mapping_hints(boxes,frame_size,source_sha256):
    if len(source_sha256)!=64 or any(c not in '0123456789abcdef' for c in source_sha256):raise ValueError('source SHA-256 required')
    w,h=frame_size
    if w<1 or h<1:raise ValueError('valid raster required')
    rows=[]
    for i,bb in enumerate(boxes):
        x,y,u,v=[float(z) for z in bb]
        if not(np.isfinite([x,y,u,v]).all() and 0<=x<u<=w and 0<=y<v<=h):raise ValueError('invalid half-open bbox')
        # This radius is a conservative scale hint, not a calibrated bound.
        radius=max(4,.25*(v-y),.17*(u-x))
        rows.append({'candidate_id':f'body-{i:03d}','bbox_xyxy_px':[x,y,u,v],
            'point_xy_px':[(x+u)/2,max(y,v-1)],'anchor_kind':'bbox_bottom_center','uncertainty_px':radius,
            'uncertainty_basis':'uncalibrated_size_heuristic','foot_contact_observed':False,
            'edge_clipped':x==0 or y==0 or u==w or v==h,'unit_id':None,'cell':None,'occupancy':'unknown','status':'unreviewed_candidate'})
    return {'source_sha256':source_sha256,'frame_size':[w,h],'coordinates':'source_pixel_xyxy_half_open',
            'scope':'Geometry hints only. Bbox-derived footpoints are not observed contacts, assignments to hexes or known entities.',
            'candidates':rows}
def run(path,so=None):
    mod=prior if so is None else load_backend(so)
    model,cut=load(E/'v2/weights.npz')
    with Image.open(path) as image:
        rgb=image.convert('RGB');markers=mod.detect_hybrid(np.asarray(rgb),model,cut)
        return mapping_hints([m['estimated_body_xyxy'] for m in markers],rgb.size,hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('image',type=Path);a.add_argument('--trusted-native-library',type=Path);v=a.parse_args();print(json.dumps(run(v.image,v.trusted_native_library),allow_nan=False))
