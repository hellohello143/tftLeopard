"""A real source-frame CLI. Emissions are private review candidates, never confirmed entities."""
import argparse,hashlib,io,json
from pathlib import Path
from PIL import Image
from fast_ridges import locate
def run(path,scene='unknown',cap=8):
    if not 0<cap<=40:raise ValueError('cap must be in [1,40]')
    data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        size=list(im.size);rr=locate(im,cap) if scene=='board_verified' else []
    out=[]
    for i,q in enumerate(rr):
        l,t,r,b=q['body_xyxy'];out.append(dict(candidate_id=f'ridge-{i:03d}',frame_candidate_key=digest+':ridge:'+str(i),bbox_xyxy_px=[l,t,r,b],point_xy_px=[(l+r)/2,b-1],source_ridge_point_xy_px=q['source_ridge_point'],rank_score=q['score'],anchor_kind='bbox_bottom_center',uncertainty_px=max(4,(b-t)*.38),uncertainty_basis='uncalibrated_size_heuristic',edge_clipped=l==0 or t==0 or r==size[0] or b==size[1],foot_contact_observed=False,unit_id=None,holder=None,cell=None,occupancy='unknown',status='unreviewed_candidate'))
    return dict(version='thumbnail-ridge-localization/0.2',source_sha256=digest,frame_size=size,source_scene_argument=scene,coordinates='source_pixel_xyxy_half_open',candidates=out,scope='Geometry review only. Neither counts nor candidate cells are confirmed.')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('frame',type=Path);a.add_argument('--scene',choices=['board_verified','carousel','unknown'],default='unknown');a.add_argument('--cap',type=int,default=8);q=a.parse_args();print(json.dumps(run(q.frame,q.scene,q.cap),allow_nan=False))
