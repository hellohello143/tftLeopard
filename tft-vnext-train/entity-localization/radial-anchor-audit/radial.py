"""Marker-independent directional edge vote candidate centers; not verified entities."""
from PIL import Image
import numpy as np
from scipy import ndimage as nd

def score_map(rgb):
    # Fixed halo around search region. Channel selection preserves chromatic edges.
    a=np.asarray(rgb.crop((65,10,552,307)),dtype=np.float32)
    a=nd.gaussian_filter(a,(.7,.7,0))
    gx=np.zeros_like(a);gy=np.zeros_like(a)
    gx[:,1:-1]=(a[:,2:]-a[:,:-2])*.5
    gy[1:-1]=(a[2:]-a[:-2])*.5
    mag2=gx*gx+gy*gy;ch=mag2.argmax(axis=2)[...,None]
    dx=np.take_along_axis(gx,ch,axis=2)[...,0];dy=np.take_along_axis(gy,ch,axis=2)[...,0]
    mag=np.sqrt(np.take_along_axis(mag2,ch,axis=2)[...,0]);y,x=np.nonzero(mag>=8.)
    H,W=mag.shape;out=np.zeros((H,W),np.float32)
    if not len(y):return out,(65,10)
    m=mag[y,x];ux=dx[y,x]/m;uy=dy[y,x]/m;w=np.minimum(m,48.)/48.
    sector=np.where(np.abs(ux)>=np.abs(uy),np.where(ux>=0,0,2),np.where(uy>=0,1,3))
    for r in (8,12,16):
        accum=np.zeros((4,H,W),np.float32)
        for s in (-1,1):
            xx=np.rint(x+s*r*ux).astype(int);yy=np.rint(y+s*r*uy).astype(int)
            ok=(xx>=0)&(xx<W)&(yy>=0)&(yy<H)
            b=(sector+(2 if s<0 else 0))%4
            bins=(b[ok]*H+yy[ok])*W+xx[ok]
            accum+=np.bincount(bins,weights=w[ok],minlength=4*H*W).reshape((4,H,W)).astype(np.float32)
        supports=nd.gaussian_filter(accum,(0,2.,2.))*r**-.5
        v=np.sort(supports,axis=0)
        # Evidence in 3 sectors required; score diffuse background less.
        local=v[1]+np.where(v[0]>0,.1*np.mean(v,axis=0),0.)
        out=np.maximum(out,local)
    return out,(65,10)

def locate(im,cap=16,scene='unknown'):
    if type(cap) is not int or not 1<=cap<=40:raise ValueError('cap must be 1..40')
    w,h=im.size
    if scene!='board_verified' or not(480<=w<=800 and 270<=h<=450 and abs(w/h-16/9)<.04):return []
    rgb=im.convert('RGB')
    if rgb.size!=(640,360):rgb=rgb.resize((640,360),Image.Resampling.BILINEAR)
    scores,(ox,oy)=score_map(rgb)
    roi=np.zeros(scores.shape,bool);roi[37-oy:278-oy,94-ox:523-ox]=1
    peaks=roi&(scores>0)&(scores==nd.maximum_filter(scores,size=(7,7)))
    ys,xs=np.nonzero(peaks);order=np.argsort(-scores[ys,xs],kind='stable');out=[]
    for i in order:
        x,y=int(xs[i])+ox,int(ys[i])+oy
        if any((x-a[0])**2+(y-a[1])**2<144 for a in out):continue
        out.append((x,y,float(scores[ys[i],xs[i]])))
        if len(out)>=cap:break
    rows=[]
    for x,y,s in out:
        # Same generic size law, evaluate at nominal ridge height.
        ridge_y=y-17;bw=22+5*ridge_y/360;bh=25+9*ridge_y/360
        bb=[round((x-bw/2)*w/640),round((y-bh/2)*h/360),round((x+bw/2)*w/640),round((y+bh/2)*h/360)]
        rows.append(dict(body_xyxy=bb,anchor_xy=[round(x*w/640),round(y*h/360)],rank_score=round(s,6),identity=None,holder=None,cell=None,occupancy='unknown',foot_contact_observed=False,status='unreviewed_candidate'))
    return rows

def iou(a,b):
    z=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return z/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-z)
def mix(ridge,radial,cap):
    out=list(ridge[:cap//2])
    for q in radial:
        if len(out)>=cap:break
        if all(iou(q['body_xyxy'],v['body_xyxy'])<=.5 for v in out):out.append(q)
    if len(out)<cap:out+=ridge[cap//2:cap//2+cap-len(out)]
    return out
