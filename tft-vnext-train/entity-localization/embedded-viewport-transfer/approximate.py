"""Approximate displayed rectangle geometry diagnostic, never validated viewport."""
import hashlib,io,sys
from pathlib import Path
from PIL import Image
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'thumbnail-ridges-fast'));from fast_ridges import locate
def run(data,display_rect,cap=8):
 d=hashlib.sha256(data).hexdigest()
 with Image.open(io.BytesIO(data)) as im:
    l,t,r,b=display_rect;w,h=im.size
    if not 0<=l<r<=w or not 0<=t<b<=h:raise ValueError('display rectangle outside frame')
    vw,vh=r-l,b-t
    if abs(vw/vh-16/9)>.10:return dict(source_sha256=d,source_frame_size=[w,h],display_rect=display_rect,viewport_verified=False,candidates=[],state_write=False,reason='unsupported_display_aspect')
    rgb=im.crop(display_rect).convert('RGB').resize((640,360),Image.Resampling.BILINEAR);rr=locate(rgb,cap);out=[]
    for i,q in enumerate(rr):
        bb=q['body_xyxy'];box=[round(l+bb[0]*vw/640),round(t+bb[1]*vh/360),round(l+bb[2]*vw/640),round(t+bb[3]*vh/360)]
        if not 0<=box[0]<box[2]<=w or not 0<=box[1]<box[3]<=h:continue
        out.append(dict(bbox_xyxy_px=box,status='uncalibrated_display_geometry_candidate',unit_id=None,cell=None,occupancy='unknown',foot_contact_observed=False))
    return dict(source_sha256=d,source_frame_size=[w,h],display_rect=display_rect,viewport_verified=False,candidates=out,state_write=False,canonical_state=None,reason='approximate_preview_only')
