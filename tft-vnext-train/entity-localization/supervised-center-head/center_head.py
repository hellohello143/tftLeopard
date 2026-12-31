"""Class-agnostic stride-8 center + offset + log-size FPN-like prototype."""
import math
import torch
from torch import nn
from torch.nn import functional as F
STRIDE=8
VERSION='tft-center-fusion-stride8/1.0'
def conv(a,b,stride=1):
    return nn.Sequential(nn.Conv2d(a,b,3,stride,padding=1,bias=False),nn.GroupNorm(4,b),nn.SiLU())
class CenterHead(nn.Module):
    def __init__(self):
        super().__init__();self.s2=conv(3,16,2);self.s4=conv(16,24,2);self.s8=conv(24,48,2);self.s16=conv(48,64,2)
        self.s4_to8=conv(24,32,2);self.s8_proj=nn.Conv2d(48,32,1);self.s16_proj=nn.Conv2d(64,32,1)
        self.fusion=conv(96,48);self.center=nn.Conv2d(48,1,1);self.offset=nn.Conv2d(48,2,1);self.size=nn.Conv2d(48,2,1)
        nn.init.constant_(self.center.bias,-2.19)
    def forward(self,x):
        if x.ndim!=4 or x.shape[1]!=3 or x.shape[2]%16 or x.shape[3]%16:raise ValueError('expected Bx3xHxW padded multiples of16')
        a=self.s4(self.s2(x));b=self.s8(a);c=self.s16_proj(self.s16(b));c=F.interpolate(c,size=b.shape[-2:],mode='bilinear',align_corners=False)
        z=self.fusion(torch.cat([self.s4_to8(a),self.s8_proj(b),c],1))
        return dict(center_logits=self.center(z),offset_logits=self.offset(z),log_size=self.size(z))
def pad_input(x):
    if x.ndim!=3 or x.shape[0]!=3 or not x.shape[1] or not x.shape[2]:raise ValueError('expected nonempty native RGB CxHxW')
    h,w=x.shape[1:];return F.pad(x,(0,(-w)%16,0,(-h)%16))[None]
def targets(boxes,h,w,fh,fw,device='cpu'):
    """One body per center cell. Collisions are explicit errors, never overwrite."""
    if type(h) is not int or type(w) is not int or h<1 or w<1 or fh!=(h+15)//16*2 or fw!=(w+15)//16*2:raise ValueError('invalid target raster or stride')
    grid=(fh,fw);valid=torch.zeros(grid,dtype=torch.bool,device=device);valid[:(h+7)//8,:(w+7)//8]=True
    heat=torch.zeros(grid,dtype=torch.float32,device=device);off=torch.zeros((2,*grid),device=device);size=torch.zeros_like(off);occupied=set()
    for b in boxes:
        if len(b)!=4 or not all(math.isfinite(float(v)) for v in b):raise ValueError('invalid body coordinates')
        l,t,r,bot=map(float,b)
        if not (0<=l<r<=w and 0<=t<bot<=h):raise ValueError('body outside native image')
        x=(l+r)/16.;y=(t+bot)/16.;ix=int(x);iy=int(y)
        if (iy,ix) in occupied:raise ValueError('multiple reviewed bodies in one stride8 cell; no silent target overwrite')
        occupied.add((iy,ix));heat[iy,ix]=1.;off[:,iy,ix]=torch.tensor([x-ix,y-iy],device=device);size[:,iy,ix]=torch.log(torch.tensor([(r-l)/8.,(bot-t)/8.],device=device))
    return dict(heatmap=heat,offset=off,log_size=size,valid=valid)
def loss_for(outputs,tar):
    logits=outputs['center_logits'][0,0];truth=tar['heatmap'];valid=tar['valid'];pos=truth.bool()
    bce=F.binary_cross_entropy_with_logits(logits,truth,reduction='none');p=logits.sigmoid()
    # Focal-like positive/negative weighting and separate normalized regression only at centers.
    weight=torch.where(pos,(1-p)**2,p**2)
    cl=(bce*weight)[valid].sum()/max(1,int(pos.sum()))
    if pos.any():
        ofs=F.smooth_l1_loss(outputs['offset_logits'][0].sigmoid()[:,pos],tar['offset'][:,pos])
        siz=F.smooth_l1_loss(outputs['log_size'][0][:,pos],tar['log_size'][:,pos])
    else:
        ofs=outputs['offset_logits'].sum()*0;siz=outputs['log_size'].sum()*0
    return dict(center=cl,offset=ofs,size=siz)
def decode(outputs,h,w,cap=100,min_score=.001):
    """Unreviewed geometry only; no semantic facts or occupied cell."""
    if not 1<=cap<=300 or not 0<=min_score<=1:raise ValueError('invalid candidate budget')
    score=outputs['center_logits'][0,0].sigmoid().detach();fh,fw=score.shape
    if (fh,fw)!=((h+15)//16*2,(w+15)//16*2):raise ValueError('output geometry not native compatible')
    valid=torch.zeros_like(score,dtype=torch.bool);valid[:(h+7)//8,:(w+7)//8]=True
    score=score.masked_fill(~valid,-1.)
    peaks=valid&(score>=min_score)&(score==F.max_pool2d(score[None,None],3,1,1)[0,0])
    points=torch.nonzero(peaks).cpu().tolist();score=score.cpu();points.sort(key=lambda yx:(-float(score[tuple(yx)]),yx[0],yx[1]))
    offsets=outputs['offset_logits'][0].sigmoid().detach().cpu();sizes=outputs['log_size'][0].detach().cpu().clamp(-6,8).exp()*8;score=score.cpu()
    out=[]
    for y,x in points:
        cx=(x+float(offsets[0,y,x]))*8;cy=(y+float(offsets[1,y,x]))*8;bw,bh=(float(v) for v in sizes[:,y,x])
        if not all(math.isfinite(v) for v in (cx,cy,bw,bh)) or not(0<=cx<w and 0<=cy<h):continue
        bb=[max(0,math.floor(cx-bw/2)),max(0,math.floor(cy-bh/2)),min(w,math.ceil(cx+bw/2)),min(h,math.ceil(cy+bh/2))]
        if bb[0]<bb[2] and bb[1]<bb[3]:out.append(dict(bbox=bb,score=round(float(score[y,x]),8)))
        if len(out)>=cap:break
    return out
