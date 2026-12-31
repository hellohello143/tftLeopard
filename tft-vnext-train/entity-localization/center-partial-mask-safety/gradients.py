"""Generated leaf-tensor gradient audit, no model training or optimizer."""
import hashlib,json
from pathlib import Path
from masked_targets import generated_mask_targets,torch
from center_head import targets,loss_for
P=Path(__file__).resolve().parent
H,W,FH,FW=33,41,6,6
FIRST=[1,2,12,14]
OMITTED=[26,10,34,18]
REVIEW=dict(scope='generated_software_safety_only',coverage='exhaustive_within_regions',reviewers=['fictional independent A','fictional independent B'],reviewed_regions=[[0,0,24,24]],ignore_regions=[[16,0,24,8]])
CELLS={'visible_positive':(1,0),'omitted_body':(1,3),'ignored_background':(0,2),'verified_background':(2,1),'unreviewed_background':(4,4),'padding_only':(5,5)}
def gradient(tar):
    o=dict(center_logits=torch.zeros(1,1,FH,FW,requires_grad=True),offset_logits=torch.zeros(1,2,FH,FW,requires_grad=True),log_size=torch.zeros(1,2,FH,FW,requires_grad=True))
    losses=loss_for(o,tar);sum(losses.values()).backward()
    g={k:v.grad.detach() for k,v in o.items()}
    result={}
    for name,(y,x) in CELLS.items():
        result[name]=dict(center_gradient=float(g['center_logits'][0,0,y,x]),offset_gradient=[float(a) for a in g['offset_logits'][0,:,y,x]],log_size_gradient=[float(a) for a in g['log_size'][0,:,y,x]],center_loss_valid=bool(tar['valid'][y,x]),reviewed_positive=bool(tar['heatmap'][y,x]))
    unk=~tar['valid'];nonpos=~tar['heatmap'].bool()
    return dict(cells=result,valid_center_cells=int(tar['valid'].sum()),positive_cells=int(tar['heatmap'].sum()),all_invalid_center_gradients_zero=bool((g['center_logits'][0,0][unk]==0).all()),all_nonpositive_offset_gradients_zero=bool((g['offset_logits'][0][:,nonpos]==0).all()),all_nonpositive_size_gradients_zero=bool((g['log_size'][0][:,nonpos]==0).all()))
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if hashlib.sha256((P/path).read_bytes()).hexdigest()!=h:raise ValueError('dependency mismatch')
    complete=targets([FIRST,OMITTED],H,W,FH,FW)
    unsafe=targets([FIRST],H,W,FH,FW)
    partial=generated_mask_targets([FIRST],H,W,FH,FW,review=REVIEW)
    q=dict(complete_correct=gradient(complete),unsafe_omission_treated_complete=gradient(unsafe),explicit_partial_review_mask=gradient(partial))
    assert q['complete_correct']['cells']['omitted_body']['center_gradient']<0
    assert q['unsafe_omission_treated_complete']['cells']['omitted_body']['center_gradient']>0
    assert q['explicit_partial_review_mask']['cells']['omitted_body']['center_gradient']==0
    assert q['explicit_partial_review_mask']['cells']['visible_positive']['center_gradient']<0
    return dict(scope='Fictional geometry and zero-valued leaf tensor logits; intentional missing-label comparison; exact existing center-head loss_for; no optimizer, model training, real imagery or accuracy.',torch=torch.__version__,native_hw=[H,W],padded_feature_hw=[FH,FW],cases=q)
if __name__=='__main__':print(json.dumps(run(),indent=2))
