"""Source-independent foreground estimate around a thin colored marker; no fit on source pixels."""
import numpy as np
from scipy.ndimage import gaussian_filter
def _q(values,weights,fraction):
    cs=np.cumsum(weights);return float(np.interp(float(cs[-1])*fraction,cs,values)) if cs[-1]>0 else float(np.median(values))
def propose(rgb,x,y,base):
    h,w=rgb.shape[:2]
    if x<30 or x+31>w or y+51>h or y<0:return list(base)
    # Local background per horizontal band sampled outside the probable sprite width.
    z=rgb[y+2:y+51,x-30:x+31].astype(np.float32)
    l=np.median(z[:,:8,:],axis=1);r=np.median(z[:,-8:,:],axis=1);u=np.linspace(0,1,61,dtype=np.float32)[None,:,None]
    bg=l[:,None,:]*(1-u)+r[:,None,:]*u
    diff=np.sqrt(np.mean((z-bg)**2,axis=2))
    gy,gx=np.gradient(z,axis=(0,1));edge=np.mean(np.abs(gy)+np.abs(gx),axis=2)
    noise=np.concatenate((diff[:,:8],diff[:,-8:]),1);floor=np.median(noise,axis=1)[:,None]
    sig=np.clip((diff-1.25*floor-8)/52,0,2)+.45*np.clip((edge-12)/38,0,1.5)
    yy,xx=np.mgrid[:49,-30:31];prior=np.exp(-.5*(xx/11.)**2-.5*((yy-18)/13.)**2)
    wt=gaussian_filter(sig,.75)*prior;wx=wt.sum(0);wy=wt.sum(1);mass=float(wt.sum())
    if mass<22:return list(base)
    # Robust foreground support rather than extrema, which include neighboring actors.
    x0=_q(np.arange(-30,31),wx,.07);x1=_q(np.arange(-30,31),wx,.93)
    y0=_q(np.arange(49),wy,.05)+2;y1=_q(np.arange(49),wy,.95)+2
    x0,x1=x+x0-1,x+x1+1;y0,y1=y+y0-1,y+y1+1
    # Shrink toward the unchanged estimate to contain overexpansion around spells.
    refined=np.array([x0,y0,x1,y1]);new=np.rint(.3*np.asarray(base)+.7*refined).astype(int)
    return [max(0,new[0].item()),max(0,new[1].item()),min(w,new[2].item()),min(h,new[3].item())]
