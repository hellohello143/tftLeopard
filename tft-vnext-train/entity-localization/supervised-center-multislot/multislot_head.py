"""Generated-only four slot/cell alternative; no physical entity assignment."""
import math,sys
from pathlib import Path
import torch
from torch import nn
from torch.nn import functional as F
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'supervised-center-head'))
from center_head import CenterHead,pad_input
K=4
ARCH='tft-center-fusion-stride8-4slot/1.0'
class MultiSlotHead(CenterHead):
    def __init__(self):
        super().__init__()
        self.center=nn.Conv2d(48,K,1);self.offset=nn.Conv2d(48,2*K,1);self.size=nn.Conv2d(48,2*K,1)
        nn.init.constant_(self.center.bias,-2.19)
    def forward(self,x):
        q=super().forward(x);B,_,H,W=q['center_logits'].shape
        return dict(center_logits=q['center_logits'],offset_logits=q['offset_logits'].reshape(B,K,2,H,W),log_size=q['log_size'].reshape(B,K,2,H,W))
def targets(boxes,h,w,fh,fw,device='cpu'):
    if type(h) is not int or type(w) is not int or h<1 or w<1 or fh!=(h+15)//16*2 or fw!=(w+15)//16*2:raise ValueError('invalid native target raster')
    valid=torch.zeros((K,fh,fw),dtype=torch.bool,device=device);valid[:,:((h+7)//8),:((w+7)//8)]=True
    heat=torch.zeros((K,fh,fw),device=device);off=torch.zeros((K,2,fh,fw),device=device);size=torch.zeros_like(off)
    cells={};seen=set()
    for b in boxes:
        if len(b)!=4 or not all(math.isfinite(float(v)) for v in b):raise ValueError('invalid body geometry')
        l,t,r,bot=map(float,b);q=(l,t,r,bot)
        if not(0<=l<r<=w and 0<=t<bot<=h):raise ValueError('body outside source raster')
        if q in seen:raise ValueError('duplicate target rectangle')
        seen.add(q);x=(l+r)/16.;y=(t+bot)/16.;ix,iy=int(x),int(y)
        cells.setdefault((iy,ix),[]).append((y,x,q))
    if any(len(v)>K for v in cells.values()):raise ValueError('more than four bodies in stride8 cell; no selective dropping')
    for (iy,ix),v in cells.items():
        for k,(y,x,(l,t,r,b)) in enumerate(sorted(v)):
            heat[k,iy,ix]=1;off[k,:,iy,ix]=torch.tensor([x-ix,y-iy],device=device);size[k,:,iy,ix]=torch.log(torch.tensor([(r-l)/8.,(b-t)/8.],device=device))
    return dict(heatmap=heat,offset=off,log_size=size,valid=valid)
def loss_for(outputs,tar):
    logits=outputs['center_logits'][0];truth=tar['heatmap'];pos=truth.bool();valid=tar['valid']
    bce=F.binary_cross_entropy_with_logits(logits,truth,reduction='none');p=logits.sigmoid();weight=torch.where(pos,(1-p)**2,p**2)
    center=(bce*weight)[valid].sum()/max(1,int(pos.sum()))
    # Move vector channel last so per-slot/cell positive indexing retains both components.
    o=outputs['offset_logits'][0].permute(0,2,3,1);s=outputs['log_size'][0].permute(0,2,3,1)
    if pos.any():
        offset=F.smooth_l1_loss(o[pos].sigmoid(),tar['offset'].permute(0,2,3,1)[pos]);size=F.smooth_l1_loss(s[pos],tar['log_size'].permute(0,2,3,1)[pos])
    else:offset=o.sum()*0;size=s.sum()*0
    return dict(center=center,offset=offset,size=size)
def decode(outputs,h,w,cap=100,min_score=.001):
    if not 1<=cap<=300 or not 0<=min_score<=1:raise ValueError('invalid candidate cap/score')
    score=outputs['center_logits'][0].sigmoid().detach().cpu();k,fh,fw=score.shape
    if k!=K or (fh,fw)!=((h+15)//16*2,(w+15)//16*2):raise ValueError('invalid slot output geometry')
    valid=torch.zeros_like(score,dtype=torch.bool);valid[:,:((h+7)//8),:((w+7)//8)]=True
    usable=valid&(score>=min_score)
    # Global stable descending rank over slot/cell hypotheses; no cross-slot NMS or inferred physical uniqueness.
    flat=torch.nonzero(usable.reshape(-1),as_tuple=False).flatten();order=torch.argsort(score.reshape(-1)[flat],descending=True,stable=True);flat=flat[order].tolist()
    off=outputs['offset_logits'][0].sigmoid().detach().cpu();sizes=outputs['log_size'][0].detach().cpu().clamp(-6,8).exp()*8;out=[]
    for i in flat:
        k,yx=divmod(i,fh*fw);y,x=divmod(yx,fw)
        cx=(x+float(off[k,0,y,x]))*8;cy=(y+float(off[k,1,y,x]))*8;bw,bh=map(float,sizes[k,:,y,x])
        if not all(math.isfinite(v) for v in (cx,cy,bw,bh)) or not(0<=cx<w and 0<=cy<h):continue
        box=[max(0,math.floor(cx-bw/2)),max(0,math.floor(cy-bh/2)),min(w,math.ceil(cx+bw/2)),min(h,math.ceil(cy+bh/2))]
        if box[0]<box[2] and box[1]<box[3]:out.append(dict(bbox=box,score=round(float(score[k,y,x]),8)))
        if len(out)>=cap:break
    return out
