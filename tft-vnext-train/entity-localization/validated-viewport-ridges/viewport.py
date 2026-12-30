"""Geometry only: validated caller viewport -> 640 ridge -> exact original frame half-open coords."""
from __future__ import annotations
import argparse,hashlib,io,json,sys
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'thumbnail-ridges-fast'))
from fast_ridges import locate
def _rect(box,w,h):
    if len(box)!=4 or any(isinstance(x,bool) or not isinstance(x,int) for x in box):raise ValueError('integer half-open source rectangle required')
    l,t,r,b=box
    if not (0<=l<r<=w and 0<=t<b<=h):raise ValueError('rectangle outside frame')
    return list(box)
def _overlap(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def run(data,scene='unknown',viewport=None,occluded_regions=(),cap=8):
    if not isinstance(cap,int) or isinstance(cap,bool) or not 1<=cap<=40:raise ValueError('cap must be in [1,40]')
    digest=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        w,h=im.size;oc=[_rect(b,w,h) for b in occluded_regions];out=[];unknown=[]
        result=dict(version='verified-viewport-ridge/0.1',source_sha256=digest,frame_size=[w,h],coordinates='source_pixel_xyxy_half_open',caller_scene_hint=scene,caller_viewport=viewport,verified_viewport_by_detector=False,source_occlusion_regions=oc,source_occlusion_provenance='caller_supplied_unverified',candidates=out,withheld_candidate_regions=unknown,canonical_state=None,state_write=False,occupancy_scope='unknown_even_if_no_proposals',scope='Geometry only. Verified viewport and scene required from independent caller evidence, never inferred. Caller occlusions preserve unknown, not absence. No frame capture patch, unit ID, owner or deployed cell.')
        if scene!='board_verified' or viewport is None:
            result['reason']='board_or_viewport_unverified';return result
        l,t,r,b=_rect(viewport,w,h);vw,vh=r-l,b-t
        if vw%640 or vh%360 or vw//640!=vh//360 or not 1<=vw//640<=4:
            result['reason']='unsupported_exact_viewport_scale';return result
        s=vw//640;result['viewport_scale']=s;result['reason']='candidate_geometry_only'
        # Full-resolution source viewport is cropped first, then exact integer-ratio bilinear resize.
        crop=im.crop((l,t,r,b)).convert('RGB');norm=crop.resize((640,360),Image.Resampling.BILINEAR) if s!=1 else crop
        rr=locate(norm,cap)
        for i,row in enumerate(rr):
            a0,b0,c0,d0=row['body_xyxy'];bb=[l+a0*s,t+b0*s,l+c0*s,t+d0*s]
            x,y=row['source_ridge_point'];pt=[l+x*s,t+y*s]
            evidence=dict(frame_candidate_key=digest+':viewport-ridge:'+str(i),candidate_id=f'vpr-{i:03d}',bbox_xyxy_px=bb,source_ridge_point_xy_px=pt,anchor_kind='bbox_bottom_center',point_xy_px=[(bb[0]+bb[2])/2,bb[3]-1],uncertainty_px=max(4*s,.38*(bb[3]-bb[1])),uncertainty_basis='uncalibrated_size_heuristic',foot_contact_observed=False,unit_id=None,holder=None,cell=None,occupancy='unknown',rank_score=row['score'],status='unreviewed_candidate')
            if any(_overlap(bb,z)>0 for z in oc):
                evidence['status']='withheld_known_occlusion';unknown.append(evidence)
            else:out.append(evidence)
        return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--scene',choices=['unknown','board_verified','carousel'],default='unknown');p.add_argument('--viewport',type=int,nargs=4);p.add_argument('--occlusion',type=int,nargs=4,action='append',default=[]);p.add_argument('--cap',type=int,default=8);a=p.parse_args();print(json.dumps(run(a.frame.read_bytes(),a.scene,a.viewport,a.occlusion,a.cap),allow_nan=False))
