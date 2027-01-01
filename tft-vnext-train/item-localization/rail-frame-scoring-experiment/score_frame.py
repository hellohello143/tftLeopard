"""Exact frame-scope scoring for independent hinted item groups.

This is an experimental runtime path for the existing synthetic rail-support
classifier. Preserve per-group NMS, metadata, order and abstention. The caller
has already localized approximate regions and size hints; no game IDs.
"""
from __future__ import annotations
import numpy as np

ROW_CAP=256

def predict_frame(model,rgb,groups,candidate_fn,edge,prior,choose,iou,threshold=.55,row_cap=ROW_CAP):
    """Return [(entries,feature_matrix,probabilities,predictions)] in group order.

    Concatenation is bounded to row_cap rows per predict_proba call. A single
    oversized group is segmented for scoring only, then selected independently.
    Empty groups do not call the model or disappear from the output.
    """
    if type(row_cap) is not int or row_cap<=0:raise ValueError("invalid scoring batch cap")
    results=[];pending=[];count=0;calls=0
    def score(mat):
        nonlocal calls
        calls+=1
        return model.predict_proba(mat)[:,1]
    def finish(j,entries,mat,prob):
        results[j]=(entries,mat,prob,choose(entries,prob,threshold,iou))
    def flush():
        nonlocal pending,count
        if not pending:return
        proba=score(np.concatenate([r[2] for r in pending],axis=0))
        offset=0
        for j,entries,mat in pending:
            n=len(mat);finish(j,entries,mat,proba[offset:offset+n]);offset+=n
        pending=[];count=0
    for roi,size in groups:
        j=len(results);results.append(None)
        entries,mat=candidate_fn(rgb,roi,size,edge,prior)
        n=len(mat)
        if n!=len(entries):raise ValueError("candidate feature rows and metadata differ")
        if n==0:
            finish(j,entries,mat,np.empty(0,dtype=np.float64));continue
        if n>row_cap:
            flush()
            prob=np.concatenate([score(mat[i:i+row_cap]) for i in range(0,n,row_cap)])
            finish(j,entries,mat,prob);continue
        if count+n>row_cap:flush()
        pending.append((j,entries,mat));count+=n
    flush()
    return results,calls

def predict_groupwise(model,rgb,groups,candidate_fn,edge,prior,choose,iou,threshold=.55):
    """Reference route: same feature and scoring model, one call per group."""
    rows=[];calls=0
    for roi,size in groups:
        entries,mat=candidate_fn(rgb,roi,size,edge,prior)
        if len(entries):
            p=model.predict_proba(mat)[:,1];calls+=1
        else:p=np.empty(0,dtype=np.float64)
        rows.append((entries,mat,p,choose(entries,p,threshold,iou)))
    return rows,calls
