"""Source-bound 1280×720 review candidate CLI; default halfscale ridge is diagnostic, not a state writer."""
import argparse,hashlib,io,json,sys
from pathlib import Path
from PIL import Image
from native_ridge import locate as native
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P/'thumbnail-ridges-fast'));from fast_ridges import locate as half
def run(data,scene='unknown',method='halfscale',cap=8):
    if not 1<=cap<=40:raise ValueError('cap out of range')
    if method not in ('halfscale','native_scale'):raise ValueError('unsupported method')
    d=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        size=list(im.size);r=[]
        if size==[1280,720] and scene=='board_verified':
            rgb=im.convert('RGB')
            if method=='halfscale':
                r=half(rgb.resize((640,360),Image.Resampling.BILINEAR),cap)
                r=[dict(body_xyxy=[2*x for x in v['body_xyxy']],source_ridge_point=[2*x for x in v['source_ridge_point']],score=v['score']) for v in r]
            else:r=native(rgb,cap)
        out=[]
        for i,v in enumerate(r):
            l,t,u,b=v['body_xyxy']
            if not (0<=l<u<=size[0] and 0<=t<b<=size[1]):continue
            out.append(dict(candidate_id=f'ridge1280-{i:03d}',frame_candidate_key=d+':ridge1280:'+str(i),bbox_xyxy_px=[l,t,u,b],point_xy_px=[(l+u)/2,b-1],anchor_kind='bbox_bottom_center',uncertainty_px=max(8,.38*(b-t)),uncertainty_basis='uncalibrated_size_heuristic',foot_contact_observed=False,source_ridge_point_xy_px=v['source_ridge_point'],rank_score=v['score'],unit_id=None,holder=None,cell=None,occupancy='unknown',status='unreviewed_candidate'))
    return dict(version='body-ridge1280-review/0.1',source_sha256=d,frame_size=size,coordinates='source_pixel_xyxy_half_open',caller_scene=scene,scene_verified_by_detector=False,method=method,candidates=out,canonical_state=None,state_write=False,scope='Geometry review candidates only. Active drag/combat and uncertain anchors do not establish occupancy or deployment.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--scene',choices=['unknown','board_verified','carousel'],default='unknown');p.add_argument('--method',choices=['halfscale','native_scale'],default='halfscale');p.add_argument('--cap',type=int,default=8);a=p.parse_args();print(json.dumps(run(a.frame.read_bytes(),a.scene,a.method,a.cap),allow_nan=False))
