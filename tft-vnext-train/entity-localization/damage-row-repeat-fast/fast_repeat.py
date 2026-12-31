"""Equivalent repeat-row search with cached 7-row extrema.
No colored-bar marker or portrait identity inference. Caller confirms scene independently."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def locate(im,*,scene='unknown',viewport=None,cap=12):
    if scene!='damage_panel_visible' or viewport is None or not 1<=cap<=16:return []
    w,h=im.size
    if len(viewport)!=4 or any(not isinstance(v,int) for v in viewport):return []
    x0,y0,x1,y1=viewport
    if not (0<=x0<x1<=w and 0<=y0<y1<=h and (x1-x0)%640==0 and (y1-y0)%360==0 and (x1-x0)//640==(y1-y0)//360 and 1<=(x1-x0)//640<=4):return []
    view=im if viewport==[0,0,w,h] or tuple(viewport)==(0,0,w,h) else im.crop(viewport)
    a=np.asarray(view.convert('RGB').resize((1280,720),Image.Resampling.BILINEAR)).astype(np.float32)
    ox,oy=1110,110;z=a[oy:615,ox:1280];lum=z.mean(2);sat=z.max(2)-z.min(2);gx=np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]));gy=np.abs(np.diff(lum,axis=0,prepend=lum[:1]));edge=np.clip(gx+gy,0,80)
    # Relative local contrast remains available even on a dimmed scene.
    bg=nd.minimum_filter(lum,size=(11,9));strokes=(lum-bg>13)&(edge>9)
    portrait_feat=np.clip(edge/45,0,1)+.35*np.clip(sat/90,0,1)
    def integ(v):return np.pad(v.cumsum(0,dtype=np.float64).cumsum(1),((1,0),(1,0)))
    pi=integ(portrait_feat);wi=integ(strokes);li=integ(lum)
    def avg(s,l,t,r,b):return (s[b,r]-s[t,r]-s[b,l]+s[t,l])/np.maximum(1,(r-l)*(b-t))
    # Candidate square x-position (left rather than right-hand leaderboard portraits),
    # portrait+number rows cohere at a near-constant vertical pitch.
    candidates=[]
    ys=np.arange(20,460)
    for x in range(35,81,2):
      for side in (20,24,28):
        X=x;Y=ys;R=X+side;B=Y+side;n0=R+2;n1=min(z.shape[1]-1,R+55)
        if n1-n0<15:continue
        pf=avg(pi,X,Y,R,B);left=avg(pi,max(0,X-10),Y,X,Y+side)
        # Text strokes should be concentrated around upper 60% of row, on dark backing.
        text=avg(wi,n0,Y,n1,Y+max(7,side//2));back=avg(li,n0,Y,n1,Y+side)
        below=avg(wi,n0,Y+side//2,n1,Y+side)
        val=pf+.9*text+.5*np.maximum(pf-left,0)-.12*np.clip(back/180,0,1)+.28*np.maximum(text-below,0)
        valid=(pf>.105)&(text>.035)&(text<.64)&(back<133)
        val=np.where(valid,val,-1.)
        # Identical leftmost tie-breaking over clipped 7-row window for every queried center.
        padded=np.pad(val,(3,3),constant_values=-np.inf)
        win=np.lib.stride_tricks.sliding_window_view(padded,7)
        arg=np.arange(len(val))+np.argmax(win,axis=1)-3
        for step in range(27,40):
            # Reward >=3 independent row opportunities; permit tail truncation or missing rows.
            n=len(ys)-2*step;v=val[:n]+val[step:step+n]+val[2*step:2*step+n]
            k=int(np.argmax(v));best=float(v[k])
            if min(val[k],val[k+step],val[k+2*step])<0:continue
            pp=[]
            # Stable start phase; extend through a repeated sequence without hallucinating blanks.
            for j in range(k%step,n+2*step,step):
                if j<0 or j>=len(val):continue
                jj2=int(arg[j])
                if val[jj2]>=.16:pp.append((float(val[jj2]),int(ys[jj2])))
            if len(pp)<3:continue
            # split on missing rows rather than traversing distant sidebar structures
            groups=[[pp[0]]]
            for vv in pp[1:]:
                if vv[1]-groups[-1][-1][1]>step+7:groups.append([])
                groups[-1].append(vv)
            for group in groups:
                if len(group)<3:continue
                sc=float(np.mean([v[0] for v in group]))+.045*min(len(group),9)
                candidates.append((sc,x,side,step,group))
    if not candidates:return []
    _,x,side,step,rows=max(candidates,key=lambda d:d[0]);s=(x1-x0)/1280.0;d=(y1-y0)/720.0
    def q(bb):return [round(x0+bb[0]*s),round(y0+bb[1]*d),round(x0+bb[2]*s),round(y0+bb[3]*d)]
    out=[]
    for i,(sc,y) in enumerate(rows[:cap]):
        l=ox+x;t=oy+y;r=l+side;b=t+side
        out.append(dict(row_index=i,row_bbox_xyxy=q([l-4,t-3,min(1279,l+112),min(720,t+step-2)]),portrait_bbox_candidate=q([l,t,r,b]),number_bbox_candidate=q([r+2,t-9,min(1279,r+58),t+max(9,round(.62*side))]),rank_score=round(sc,4),canonical_unit_id=None,numeric_damage=None,owner=None,status='unreviewed_candidate'))
    return out
