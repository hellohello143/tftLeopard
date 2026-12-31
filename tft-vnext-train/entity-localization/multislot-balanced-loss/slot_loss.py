"""Fixed negative-slot contribution weight 1/4; positives/offsets/sizes unchanged."""
import sys
from pathlib import Path
import torch
from torch.nn import functional as F
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'supervised-center-multislot'))
from multislot_head import K
assert K==4
def loss_for(outputs,tar):
    logits=outputs['center_logits'][0];truth=tar['heatmap'];pos=truth.bool();valid=tar['valid']
    bce=F.binary_cross_entropy_with_logits(logits,truth,reduction='none');p=logits.sigmoid();weight=torch.where(pos,(1-p)**2,p**2/K)
    center=(bce*weight)[valid].sum()/max(1,int(pos.sum()))
    o=outputs['offset_logits'][0].permute(0,2,3,1);s=outputs['log_size'][0].permute(0,2,3,1)
    if pos.any():
        offset=F.smooth_l1_loss(o[pos].sigmoid(),tar['offset'].permute(0,2,3,1)[pos]);size=F.smooth_l1_loss(s[pos],tar['log_size'].permute(0,2,3,1)[pos])
    else:offset=o.sum()*0;size=s.sum()*0
    return dict(center=center,offset=offset,size=size)
