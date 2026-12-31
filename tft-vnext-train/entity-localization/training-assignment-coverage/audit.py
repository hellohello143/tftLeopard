"""Generated GT assignment feasibility audit; no training/real-image inference."""
import hashlib,importlib.util,json,math,sys
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import linear_sum_assignment
from cases import CASES,SAMPLER_SEEDS
P=Path(__file__).resolve().parent;E=P.parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(name,folder):
    q=E/folder;sys.path.insert(0,str(q));spec=importlib.util.spec_from_file_location(name,q/'detector.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def max_coverage(edges):
    edges=np.asarray(edges,bool)
    if edges.ndim!=2:raise ValueError('expected target-by-slot matrix')
    if not edges.size:return 0
    active=edges.any(0);a=edges[:,active]
    if not a.size:return 0
    i,j=linear_sum_assignment(a.astype(int),maximize=True)
    return int(a[i,j].sum())
def center_case(boxes):
    from center_head import targets
    arr=np.asarray(boxes,float).reshape(-1,4);n=len(arr)
    if not n:return dict(targets=0,unique_slots=0,collision_excess=0,target_encoder_accepts=True,midpoint_ltrb_feasible=0,offset_size_roundtrip_exact_float=0,decoder_log_size_within_clamp=0,reviewed_integer_geometry_count=0,duplicate_rectangles=0)
    c=(arr[:,:2]+arr[:,2:])*.5;grid=np.floor(c/8).astype(int);fraction=c/8-grid;size=(arr[:,2:]-arr[:,:2])/8;ls=np.log(size)
    midpoint=(grid+.5)*8;contains=np.all((midpoint>=arr[:,:2])&(midpoint<=arr[:,2:]),axis=1)
    reconstructed=np.concatenate([(grid+fraction)*8-np.exp(ls)*4,(grid+fraction)*8+np.exp(ls)*4],axis=1)
    cells=Counter(tuple(g) for g in grid);collision=n-len(cells)
    accepted=True
    try:targets(boxes,360,640,46,80)
    except ValueError as e:
        if 'multiple reviewed bodies' not in str(e):raise
        accepted=False
    assert accepted==(collision==0)
    return dict(targets=n,unique_slots=len(cells),collision_excess=collision,colliding_targets=sum(v for v in cells.values() if v>1),target_encoder_accepts=accepted,midpoint_ltrb_feasible=int(contains.sum()),offset_size_roundtrip_exact_float=int((np.max(np.abs(reconstructed-arr),axis=1)<1e-8).sum()),decoder_log_size_within_clamp=int(np.all((ls>=-6)&(ls<=8),axis=1).sum()),reviewed_integer_geometry_count=int(np.all(arr==np.rint(arr),axis=1).sum()),duplicate_rectangles=n-len({tuple(x) for x in arr}))
def anchor_case(torch,m,anchors,boxes,raw):
    g=torch.tensor(boxes,dtype=torch.float32).reshape(-1,4)
    with torch.inference_mode():im,t=m.transform([raw],[{'boxes':g}])
    gt=t[0]['boxes'];n=len(gt);N=len(anchors)
    labels,matched_boxes=m.rpn.assign_targets_to_anchors([anchors],[{'boxes':gt}]);labels=labels[0];matched_boxes=matched_boxes[0]
    if not n:
        assert (labels==0).all();return dict(targets=0,anchors=N,static_iou50_targets=0,static_high_targets=0,positive_forced_edge_targets=0,eligible_max_coverage=0,actual_valid_positive_targets=0,actual_rpn_positive_anchors=0,sampled_target_counts=[0]*len(SAMPLER_SEEDS),sampled_positive_counts=[0]*len(SAMPLER_SEEDS),uncovered_no_eligible_edge=0,uncovered_competition=0,zero_overlap_positive_anchors=0)
    mat=m.rpn.box_similarity(gt,anchors);matcher=m.rpn.proposal_matcher;high=matcher.high_threshold
    assert high==.7 and matcher.low_threshold==.3 and matcher.allow_low_quality_matches
    matched=matcher(mat);positive=matched>=0
    exp=torch.zeros_like(labels);exp[positive]=1;exp[matched==matcher.BETWEEN_THRESHOLDS]=-1
    assert torch.equal(labels,exp) and torch.equal(matched_boxes,gt[matched.clamp(min=0)])
    best=mat.max(1).values;high_edges=mat>=high;forced=(mat==best[:,None])&(mat>0);eligible=high_edges|forced
    idx=torch.nonzero(positive).flatten();gtidx=matched[idx];ok=mat[gtidx,idx]>0
    validgt=gtidx[ok];coverage=torch.bincount(validgt,minlength=n)>0
    ownedge=eligible[gtidx,idx]
    un=~coverage;eligiblegt=eligible.any(1)
    # Actual matcher can force an anchor based on another GT's best edge then assign to a better different GT.
    sampled_t=[];sampled_p=[]
    for seed in SAMPLER_SEEDS:
        torch.manual_seed(seed);pp,_=m.rpn.fg_bg_sampler([labels]);ii=torch.nonzero(pp[0]).flatten();gi=matched[ii];valid=mat[gi,ii]>0
        sampled_t.append(int(torch.unique(gi[valid]).numel()));sampled_p.append(int(ii.numel()))
    recon=0.;clipfail=0
    if ok.any():
        ii=idx[ok];aa=anchors[ii];gg=gt[matched[ii]];code=m.rpn.box_coder.encode([gg],[aa])[0];decoded=m.rpn.box_coder.decode(code,[aa]).reshape(-1,4)
        err=(decoded-gg).abs().max(1).values;recon=float(err.max());clipfail=int((err>1e-3).sum())
    return dict(targets=n,anchors=N,static_iou50_targets=int((mat>=.5).any(1).sum()),static_high_targets=int(high_edges.any(1).sum()),positive_forced_edge_targets=int(forced.any(1).sum()),eligible_max_coverage=max_coverage(eligible.cpu().numpy()),actual_valid_positive_targets=int(coverage.sum()),actual_rpn_positive_anchors=int(positive.sum()),per_target_valid_positive_anchors=torch.bincount(validgt,minlength=n).tolist(),actual_eligible_edge_exceptions=int((~ownedge&ok).sum()),sampled_target_counts=sampled_t,sampled_positive_counts=sampled_p,uncovered_no_eligible_edge=int((un&~eligiblegt).sum()),uncovered_competition=int((un&eligiblegt).sum()),zero_overlap_positive_anchors=int((~ok).sum()),box_coder_max_reconstruction_abs_pixel_error=round(recon,7),box_coder_reconstruction_error_gt1e_3=clipfail)
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha(Path(P/path).read_bytes())!=h:raise ValueError('dependency mismatch')
    am=module('anchor_assignment_reference','supervised-body-anchor-ablation');torch,tv=am.backend();torch.set_num_threads(1)
    sys.path.insert(0,str(E/'supervised-center-head'))
    x=torch.zeros(3,360,640);models={};geometry={}
    for k in ('original','compact_level_half_octave'):
        torch.manual_seed(1);m=am.build(dict(anchor_profile=k,min_size=640,max_size=1280,rpn_pre=1000,rpn_post=300,max_detections=100)).eval()
        with torch.inference_mode():
            im,_=m.transform([x]);f=m.backbone(im.tensors);anchor=m.rpn.anchor_generator(im,list(f.values()))[0]
        models[k]=(m,anchor)
        geometry[k]=dict(anchors=len(anchor),transformed_unpadded_hw=list(im.image_sizes[0]),padded_hw=list(im.tensors.shape[-2:]),matcher_high=m.rpn.proposal_matcher.high_threshold,matcher_low=m.rpn.proposal_matcher.low_threshold,force_low_quality=m.rpn.proposal_matcher.allow_low_quality_matches,sampler_batch=m.rpn.fg_bg_sampler.batch_size_per_image,sampler_positive_fraction=m.rpn.fg_bg_sampler.positive_fraction)
    result={}
    with torch.inference_mode():
        for k,boxes in CASES.items():result[k]=dict(center=center_case(boxes),anchors={name:anchor_case(torch,m,a,boxes,x) for name,(m,a) in models.items()})
    return dict(scope='Generated explicit arbitrary geometry stress only. Exact RPN matcher/sampler and static anchor lattice; no detector prediction from GT, no optimizer, no game evidence or accuracy. Subpixel/repeated boxes structural nonadmissible controls.',torch=torch.__version__,torchvision=tv.__version__,sampler_seeds=SAMPLER_SEEDS,geometry=geometry,cases=result)
if __name__=='__main__':print(json.dumps(run(),indent=2))
