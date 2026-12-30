"""Partial icon-and-title anchors in visible top strip, independent of rectangle completeness."""
import numpy as np
from PIL import Image
from scipy import ndimage as nd
def locate(im,cap=8):
    w,h=im.size
    if w<480 or abs(w/h-16/9)>.08:return []
    a=np.asarray(im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)).astype(np.float32)
    lum=a.mean(2);sat=a.max(2)-a.min(2);hi=(lum>100)&(sat<100);dark=lum<56;color=(sat>44)&(lum>50)
    layers=[]
    for size in (15,20,27,34):
        cs=nd.uniform_filter(color.astype(np.float32),size=size);ds=nd.uniform_filter(dark.astype(np.float32),size=(max(10,size*.7).__int__(),size*3))
        wb=nd.uniform_filter(hi.astype(np.float32),size=(max(5,size//3),size*3))
        # Look to right of icon for one compact bright line on a predominantly dark strip.
        off=round(size*1.85);rs=np.roll(ds,-off,axis=1);ws=np.roll(wb,-off,axis=1)
        score=cs*.9+rs*.5+np.minimum(ws,.3)
        peaks=(cs>.23)&(rs>.62)&(ws>.028)&(ws<.4)&(score==nd.maximum_filter(score,size=(9,11)))
        peaks[:20]=False;peaks[330:]=False;peaks[:,:8]=False;peaks[:,520:]=False
        y,x=np.nonzero(peaks);order=np.argsort(-score[y,x],kind='stable')[:70]
        for i in order:layers.append((float(score[y[i],x[i]]),int(x[i]),int(y[i]),size))
    out=[];seen=[]
    for score,x,y,s in sorted(layers,reverse=True):
        if any(abs(x-u)<16 and abs(y-v)<16 for u,v in seen):continue
        radius=s//2+3;l=max(0,x-radius);t=max(0,y-radius);r=min(640,x+radius);b=min(360,y+radius)
        # Search bright run only right of original icon, but never assume text extent.
        tx=r+1;tr=min(640,x+int(5*s));ty=max(0,y-s//2);tb=min(360,y+s//2+1)
        patch=hi[ty:tb,tx:tr]
        if not patch.size:continue
        support=patch.mean(1);on=support>.025;delta=np.diff(np.r_[False,on,False].astype(np.int8));runs=[(i,j) for i,j in zip(np.flatnonzero(delta==1),np.flatnonzero(delta==-1)) if 2<=j-i<=max(5,s//2)]
        if not runs:continue
        i,j=max(runs,key=lambda q:float(support[q[0]:q[1]].sum()))
        xx=np.nonzero(patch[i:j].any(0))[0]
        if len(xx)<6:continue
        # Trim at longest horizontal empty gap to avoid incorporating neighboring UI.
        dif=np.diff(xx);split=np.flatnonzero(dif>max(7,s//2))
        if len(split):xx=xx[:split[0]+1]
        if len(xx)<6:continue
        text=[tx+max(0,int(xx.min())-2),max(0,ty+int(i)-2),min(tr,tx+int(xx.max())+3),min(tb,ty+int(j)+3)]
        ib=[l,t,r,b];q=lambda v:[round(z*(w/640 if i%2==0 else h/360)) for i,z in enumerate(v)]
        out.append(dict(icon_bbox_candidate=q(ib),single_line_bbox_candidate=q(text),visible_upper_bbox_candidate=q([min(l,text[0]),min(t,text[1]),max(r,text[2]),max(b,text[3])]),canonical_item_id=None,full_panel_known=False,owner=None,semantic_status='unreviewed_candidate'))
        seen.append([x,y])
        if len(out)>=cap:break
    return out
