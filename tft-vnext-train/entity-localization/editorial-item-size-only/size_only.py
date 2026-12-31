"""Fixed-center square scale ablation. Geometry only; never predicts actual items."""
import numpy as np
def box_for_side(b,side,width,height):
    X=b[0]+b[2];Y=b[1]+b[3]
    side=max(2,int(side));w=side-((side-X)&1);h=side-((side-Y)&1)
    if min(w,h)<2:return None
    l=(X-w)//2;t=(Y-h)//2;r=l+w;bt=t+h
    if not(0<l<r<width and 0<t<bt<height):return None
    return [l,t,r,bt]

def score_edges(rgb,q):
    l,t,r,b=q
    def contrast(a,z):return float(np.abs(a.astype(np.int16)-z.astype(np.int16)).mean())
    left=contrast(rgb[t:b,l],rgb[t:b,l-1]);right=contrast(rgb[t:b,r],rgb[t:b,r-1])
    top=contrast(rgb[t,l:r],rgb[t-1,l:r]);bottom=contrast(rgb[b,l:r],rgb[b-1,l:r])
    return (left+right+top+bottom)/4+.35*min(left,right)+.35*min(top,bottom)

def adjust(rgb,boxes,sides,median,panel_box=None,method='median'):
    if method not in ('median','directional'):raise ValueError('unknown method')
    H,W=rgb.shape[:2]
    out=[]
    for b in boxes:
      cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2
      if panel_box is not None and panel_box[0]<=cx<panel_box[2] and panel_box[1]<=cy<panel_box[3]:
        out.append(b.copy());continue
      if method=='median':
        q=box_for_side(b,median,W,H);out.append(q if q is not None else b.copy());continue
      c=[]
      for s in sorted(set(sides)):
        q=box_for_side(b,s,W,H)
        if q is not None:c.append((score_edges(rgb,q),-s,q))
      out.append(max(c,key=lambda z:(z[0],z[1]))[2] if c else b.copy())
    assert all(a[0]+a[2]==b[0]+b[2] and a[1]+a[3]==b[1]+b[3] for a,b in zip(out,boxes))
    return out
