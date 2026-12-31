"""Marker-independent compact silhouette texture regions. Unobserved shapes, not entities."""
import argparse,hashlib,io,json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

def iou(a,b):
 q=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
 return q/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-q)
def locate(im,cap=16):
    if type(cap) is not int or not 1<=cap<=40:raise ValueError('cap in [1,40]')
    w,h=im.size
    if not (480<=w<=800 and 270<=h<=450 and abs(w/h-16/9)<.04):return []
    norm=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR) if im.size!=(640,360) else im.convert('RGB')
    # Board region only; assume independently confirmed scene. No bar search, no text or class.
    ox,oy=64,14
    a=np.asarray(norm.crop((ox,oy,568,288))).astype(np.float32)
    g=nd.gaussian_filter(a,(.8,.8,0));bg=nd.gaussian_filter(a,(4,4,0))
    high=np.minimum(np.mean(np.abs(g-bg),2),36)
    gx=np.mean(np.abs(g[:,1:]-g[:,:-1]),2);gx=np.pad(gx,((0,0),(0,1)),mode='edge')
    gy=np.mean(np.abs(g[1:]-g[:-1]),2);gy=np.pad(gy,((0,1),(0,0)),mode='edge')
    # Vertical silhouette boundaries and interior color texture dominate; downweight horizontal strokes.
    detail=np.minimum(gx,32)*.85+np.minimum(gy,32)*.15+1.0*high
    H,W=detail.shape;hits=[]
    for bw,bh in ((18,24),(24,30),(30,36)):
        core=nd.uniform_filter(detail,(bh-5,bw-4))
        ow,oh=bw+14,bh+12;outer=nd.uniform_filter(detail,(oh,ow))
        n=(bh-5)*(bw-4);M=ow*oh
        ring=(outer*M-core*n)/(M-n)
        vert=nd.uniform_filter(gx,(bh-5,bw-4));hor=nd.uniform_filter(gy,(bh-5,bw-4))
        # Head/torso/leg regions each need some independently visible detail; a lone thin line is insufficient.
        q=nd.uniform_filter(detail,(max(5,bh//3),max(9,bw//2)))
        dy=max(4,bh//4)
        top=np.roll(q,dy,axis=0);mid=q;bottom=np.roll(q,-dy,axis=0)
        coherence=np.minimum(np.minimum(top,mid),bottom)
        score=.75*(core-ring)+.27*coherence+.14*vert-.10*np.maximum(hor-vert,0)
        # Penalize a single horizontal edge band; require center/background separation and vertical support.
        eligible=(core-ring>1.4)&(coherence>1.8)&(vert>1.1)&(score>2.0)
        region=np.zeros_like(eligible);region[max(0,32-oy):271-oy,96-ox:526-ox]=True
        good=eligible&region&(score==nd.maximum_filter(score,size=(9,9)))
        yy,xx=np.nonzero(good)
        for y,x in zip(yy,xx):
            l=x+ox-bw//2;t=y+oy-bh//2;r=l+bw;b=t+bh
            if l<0 or t<0 or r>640 or b>360:continue
            hits.append((float(score[y,x]),[l,t,r,b]))
    out=[]
    for s,bb in sorted(hits,key=lambda q:-q[0]):
        if any(iou(bb,p[1])>.27 for p in out):continue
        out.append((s,bb))
        if len(out)>=cap:break
    def q(bb):return [round(v*(w/640 if j%2==0 else h/360)) for j,v in enumerate(bb)]
    return [dict(bbox_xyxy_px=q(b),rank_score=round(s,4),status='unreviewed_silhouette_region',identity=None,owner=None,cell=None,occupancy='unknown',foot_contact_observed=False) for s,b in out]
def run(data,scene='unknown',cap=8):
    digest=hashlib.sha256(data).hexdigest()
    with Image.open(io.BytesIO(data)) as im:
        size=list(im.size);rr=locate(im,cap) if scene=='board_verified' else []
    return dict(source_sha256=digest,frame_size=size,coordinates='source_pixel_xyxy_half_open',scene_argument=scene,geometry_scope='compact_source_appearance_region',candidates=rr,canonical_state=None,state_write=False)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('frame',type=Path);p.add_argument('--scene',choices=['unknown','board_verified'],default='unknown');p.add_argument('--cap',type=int,default=8);a=p.parse_args();print(json.dumps(run(a.frame.read_bytes(),a.scene,a.cap),allow_nan=False))
