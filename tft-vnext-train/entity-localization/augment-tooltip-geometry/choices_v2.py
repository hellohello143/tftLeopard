"""Alternative bounded search for three recurring tall dark cards with colored metallic borders."""
import numpy as np
from scipy import ndimage as nd
from PIL import Image
def locate(im):
    w,h=im.size
    if abs(w/h-16/9)>.08 or min(w,h)<270:return []
    a=np.asarray(im.convert('RGB').resize((640,360))).astype(np.float32)
    r,g,b=a.transpose(2,0,1)
    metal=(b>100)&(b-g>21)&(r>38)&(b>r*.9);dark=(a.mean(2)<55)
    def integ(x):return np.pad(x.cumsum(0).cumsum(1),((1,0),(1,0)))
    md,dd=integ(metal),integ(dark)
    def mean(s,l,t,r,b):return (s[b,r]-s[t,r]-s[b,l]+s[t,l])/max(1,(r-l)*(b-t))
    ranked=[]
    # Fit shared UI scale/translation; requires each card independently. No forced layout on miss.
    for mid in range(286,355,8):
      for gap in range(112,205,8):
        bw=int(gap*.83);bh=int(bw*1.52)
        for cy in range(147,205,6):
          if cy-bh//2<13 or cy+bh//2>316:continue
          scores=[];boxes=[]
          for cx in [mid-gap,mid,mid+gap]:
            l,r=cx-bw//2,cx+bw//2;t,b=cy-bh//2,cy+bh//2
            if l<8 or r>632:break
            inner=mean(dd,l+round(.18*bw),t+round(.35*bh),r-round(.18*bw),b-round(.07*bh))
            left=mean(md,l,t+round(.06*bh),l+round(.25*bw),b-round(.06*bh));right=mean(md,r-round(.25*bw),t+round(.06*bh),r,b-round(.06*bh))
            top=mean(md,l+round(.15*bw),t,r-round(.15*bw),t+round(.18*bh));bot=mean(md,l+round(.15*bw),b-round(.18*bh),r-round(.15*bw),b)
            if inner<.66 or min(left,right)<.14 or max(top,bot)<.12:break
            scores.append(inner+.9*(left+right)/2+.4*(top+bot)/2);boxes.append([l,t,r,b])
          if len(scores)==3:ranked.append((min(scores)+sum(scores)/3,boxes))
    if not ranked:return []
    boxes=max(ranked,key=lambda q:q[0])[1];q=lambda b:[round(z*(w/640 if i%2==0 else h/360)) for i,z in enumerate(b)]
    out=[]
    for i,(l,t,r,b) in enumerate(boxes):
        bw=r-l;bh=b-t
        out.append(dict(slot_index=i,card_bbox_xyxy=q([l,t,r,b]),icon_bbox_candidate=q([l+.23*bw,t+.15*bh,l+.77*bw,t+.46*bh]),name_strip_candidate=q([l+.09*bw,t+.46*bh,r-.09*bw,t+.57*bh]),description_strip_candidate=q([l+.08*bw,t+.58*bh,r-.08*bw,t+.93*bh]),canonical_augment_id=None,selection_state='unknown',observed_availability='unverified_candidate'))
    return out
