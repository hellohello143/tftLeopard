"""Generated-only safety test adapter; no source admission, training or model inference integration."""
import sys
from pathlib import Path
from collections.abc import Sequence
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'supervised-center-head'))
from detector import backend
torch,_=backend()
from center_head import targets as base_targets

def rect(v,h,w):
    if not isinstance(v,(list,tuple)) or len(v)!=4 or any(type(q) is not int for q in v) or not(0<=v[0]<v[2]<=w and 0<=v[1]<v[3]<=h):raise ValueError('invalid native rectangle')
    return list(v)
def contained(b,roi):return roi[0]<=b[0] and roi[1]<=b[1] and b[2]<=roi[2] and b[3]<=roi[3]
def intersects(a,b):return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def generated_mask_targets(boxes,h,w,fh,fw,*,review,device='cpu'):
    """Require explicit fictional independent review. Never infer coverage from boxes/model."""
    if not isinstance(review,dict) or set(review)!={'scope','coverage','reviewers','reviewed_regions','ignore_regions'} or review['scope']!='generated_software_safety_only':raise ValueError('generated safety review only')
    if review['coverage'] not in ('exhaustive_within_regions','positive_only'):raise ValueError('coverage attestation required')
    reviewers=review['reviewers']
    if not isinstance(reviewers,list) or any(not isinstance(k,str) or not k.strip() for k in reviewers) or len({k.strip().casefold() for k in reviewers})<2:raise ValueError('independent explicit reviewers required')
    if not isinstance(review['reviewed_regions'],list) or not isinstance(review['ignore_regions'],list):raise ValueError('explicit rectangle lists required')
    rr=[rect(v,h,w) for v in review['reviewed_regions']];ig=[rect(v,h,w) for v in review['ignore_regions']]
    checked=[rect(b,h,w) for b in boxes]
    for b in checked:
        if not any(contained(b,r) for r in rr) or any(intersects(b,i) for i in ig):raise ValueError('positive body not independently visible in reviewed nonignored region')
    tar=base_targets(checked,h,w,fh,fw,device);pos=tar['heatmap'].bool()
    # Construct pixel coverage only from explicit review rectangles. The union allows adjacent reviewed regions.
    mask=torch.zeros((h,w),dtype=torch.bool,device=device)
    if review['coverage']=='exhaustive_within_regions':
        for l,t,r,b in rr:mask[t:b,l:r]=True
    for l,t,r,b in ig:mask[t:b,l:r]=False
    # Negative supervision requires every native pixel in a cell footprint reviewed and not ignored.
    valid=torch.zeros((fh,fw),dtype=torch.bool,device=device)
    for y in range((h+7)//8):
        for x in range((w+7)//8):
            valid[y,x]=mask[y*8:min(h,(y+1)*8),x*8:min(w,(x+1)*8)].all()
    valid|=pos  # exact explicit positive survives even where other pixels of its cell are unknown.
    if torch.any(valid & ~tar['valid']):raise ValueError('review mask outside valid native cell grid')
    tar['valid']=valid
    return tar
