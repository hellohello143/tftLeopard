"""Full-resolution ×2 scaled ridge operator; exact same normalized geometry, no learned fitting."""
from __future__ import annotations
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def locate(im,cap=16):
    if not 0<cap<=40:return []
    w,h=im.size
    if (w,h)!=(1280,720):return []
    # Halo covers horizontal rolls, mean-filter radius, and local maxima; the selection
    # area still covers exactly the original 94:523 and 26:259 coordinates.
    ox,oy,ex,ey=94,36,1142,536
    norm=im.convert("RGB")
    
    pix=np.asarray(norm.crop((ox,oy,ex,ey))).astype(np.float32)
    r,g,b=pix.transpose(2,0,1); lum=.3*r+.6*g+.1*b
    scores=np.full((ey-oy,ex-ox),-999.,np.float32)
    for chrom in [g-(.55*r+.45*b),r-(.6*g+.4*b)]:
        above=np.roll(chrom,4,axis=0);below=np.roll(chrom,-4,axis=0)
        # Thin horizontal colored bar on a darker backing; the green arena itself is rejected.
        ridge=np.clip(np.minimum(chrom-above,chrom-below),-25,100)
        flanks=np.maximum.reduce([np.roll(lum,4,axis=0),np.roll(lum,-4,axis=0)])
        intensity=np.clip(lum-flanks,-20,90)
        strength=np.maximum(ridge,0)+.29*np.maximum(intensity,0)
        for length in (26,42):
            coherent=nd.uniform_filter1d((ridge>6).astype(np.float32),length,axis=1)
            ave=nd.uniform_filter1d(strength,length,axis=1)
            color=nd.uniform_filter1d(chrom,length,axis=1)
            s=ave*(.4+.6*coherent)+np.minimum(np.maximum(color,0),100)*.15
            # Give a bonus if this looks narrow, not a long interface or railing line.
            wings=(np.roll(ave,length,axis=1)+np.roll(ave,-length,axis=1))/2
            s-=.36*wings
            scores=np.maximum(scores,s)
    roi=np.zeros_like(scores,bool);roi[52-oy:518-oy,188-ox:1046-ox]=1
    peaks=roi&(scores>12)&(scores==nd.maximum_filter(scores,size=(9,29)))
    ys,xs=np.nonzero(peaks);order=np.argsort(-scores[ys,xs],kind="stable");out=[]
    for i in order:
        x,y=int(xs[i]),int(ys[i])
        if any(abs(x-a)<28 and abs(y-b)<14 for a,b,s in out):continue
        out.append((x,y,float(scores[y,x])))
        if len(out)>=cap:break
    # Projection widths are based on generic unit scale, not remaining health, exact actor or cell.
    rows=[]
    for x,y,q in out:
        x+=ox;y+=oy
        bw=44+10*y/720;bh=50+18*y/720;box=[round(x-bw/2),round(y+6),round(x+bw/2),round(y+6+bh)]
        rows.append(dict(body_xyxy=box,source_ridge_point=[int(x),int(y)],score=round(q,3),identity=None,holder=None,cell=None))
    return rows
