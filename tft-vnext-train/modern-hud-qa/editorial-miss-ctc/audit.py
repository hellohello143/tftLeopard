"""Bounded unconstrained transcript evidence for fifteen previously frozen v6 view attempts."""
import collections
import hashlib
import importlib.util
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DIRECT=ROOT/'tft-public-footage/native-direct'
def load_pinned(name,path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('code pin mismatch '+name)
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def pdf(r,im):
    # Exactly the existing CompactPPReader preprocessing, including width policy,
    # BGR conversion, right padding and float32 normalization.
    im=im.convert('RGB');used=min(320,max(1,math.ceil(48*im.width/im.height)))
    w=r.tensor_width(used)
    a=np.asarray(im.resize((used,48),Image.Resampling.BILINEAR),dtype=np.float32)[:,:,::-1]
    x=np.zeros((1,3,48,w),dtype=np.float32);x[0,:,:,:used]=a.transpose((2,0,1))/127.5-1
    o=r.s.run(None,{'x':x})[0][0]
    if o.shape[-1]!=len(r.vocab):raise ValueError('vocab mismatch')
    if np.min(o)<0 or not np.allclose(o.sum(axis=-1),1,atol=1e-3):
        logits=o-o.max(axis=-1,keepdims=True);o=np.exp(logits);o/=o.sum(axis=-1,keepdims=True)
    return o

def assess(m,raw,vocab,field,truth,parser):
    p=m.normalize(raw);lp=m.ln(p);g,score,idx=m.greedy(raw)
    # Discover candidates independently of truth and grammar. Merge duplicate
    # token tuples, retain greedy and empty explicitly, never renormalize.
    candidates=set(m.shortlist(lp,width=4,top=5))|{g,()}
    masses={t:m.logp_exact(lp,t) for t in candidates}
    ranked=sorted(masses,key=lambda t:(-masses[t],t))
    convert=lambda t:''.join(vocab[i] for i in t)
    sem=lambda t:parser(field,convert(t))
    target=str(truth)
    lut={v:i for i,v in enumerate(vocab)}
    if len(lut)!=len(vocab) or not all(c in lut for c in target):raise ValueError('nonunique/missing canonical tokens')
    exact_literal=tuple(lut[c] for c in target)
    # For integer level truth this is a digit-only canonical probe, not a
    # claim of exact printed full-label tokens. Semantics parsed only AFTER
    # unconstrained candidate discovery, never select a supposed correct output.
    v=sem(g);correct=lambda x:type(x) is type(truth) and x==truth
    is_correct=[t for t in ranked if correct(sem(t))]
    result={"greedy_parses_correct":correct(v),"greedy_guard_passes":v is not None and score>=.90,
            "listed_semantic_match":bool(is_correct),
            "listed_semantic_top_mass_matches":correct(sem(ranked[0])),
            "canonical_probe_in_finite_set":exact_literal in candidates,
            "best_finite_candidate_is_not_greedy":masses[ranked[0]]>masses[g]+1e-12,
            "canonical_probe_marginal":math.exp(m.logp_exact(lp,exact_literal)),
            "greedy_exact_marginal":math.exp(masses[g]),
            "unlisted_residual":max(0.,1.-math.fsum(math.exp(v) for v in masses.values())),
            "listed_candidates":len(candidates)}
    if result["listed_semantic_match"] and not result["greedy_parses_correct"]:
        result["greedy_error_correct_candidate_in_finite_set"]=True
    return v,score,result

def run():
    a=load_pinned('oracle',HERE.parent/'frozen-roi-recovery/replay.py','96e2b46c5f337a25bdf3bf04da66178800c7234012bc7b99e41b97a194506f56')
    p=load_pinned('prior',HERE.parent/'editorial-resize-diagnostic/replay.py','5bcd0442d33a9a6402637cb08135dad11f0ebd9e52a99e2e9d659ddf7bb5fc34')
    m=load_pinned('marginal',DIRECT/'level-ctc-marginal-audit/marginal.py','618d1271f5e20076458efb0742064d577c6f8a0e3c725c5be32d9921d31f8181')
    p.validate_pins()
    docs={k:json.loads(a.pinned(a.ACQ/name,h)) for k,(name,h) in a.PINS.items()}
    base=a.unique(docs["baseline"]["results"],"source_sha256")
    refs=a.unique(docs["transform"]["frames"],"source_sha256")
    sources=a.unique(docs["manifest"]["new_sources"],"content_sha256")
    if set(base)!=set(refs) or set(base)!=set(sources):raise ValueError('source cohort mismatch')
    sys.path.insert(0,str(DIRECT))
    import lowres_source_v32_exact as low
    import predictor_v2 as rec
    low.configure();r=rec.pp_reader()
    outcomes=collections.defaultdict(list);n=0
    for h,z in base.items():
        path=p.safe_source(a.ACQ/'private',sources[h]['file']);a.pinned(path,h)
        with Image.open(path) as im:
            im=im.convert('RGB').resize((640,360),Image.Resampling.LANCZOS)
        if not a.sha(im.tobytes())==refs[h]['transformed_rgb_sha256']==z['transformed_rgb_sha256']:raise ValueError('not frozen source')
        for k,f in [('stage','phase.round_raw'),('level','lobby.level')]:
            ref=refs[h]['hud'][k];pred=z['transformed']['fields'][f]
            if ref['status']!='visible' or pred['value'] is not None:continue
            for att in pred['attempts']:
                views=att['readback'].get('views',att['readback'].get('digit_views'))
                prev=None
                for view in views:
                    q=view['source_roi_xyxy']
                    mode=Image.Resampling.BICUBIC if q==prev else Image.Resampling.BILINEAR;prev=q
                    crop=im.crop(q).convert('RGB');crop=crop.resize((crop.width*2,crop.height*2),mode)
                    # The ONLY model evaluation for this view. Greedy score/decision
                    # must match the cached output before posterior results count.
                    v,score,summary=assess(m,pdf(r,crop),r.vocab,f,ref['value'],rec.parse)
                    accepted=v if v is not None and score>=.90 else None
                    if accepted!=view["value"] or abs(view["score"]-score)>1e-7:raise ValueError('not exact cached decode')
                    outcomes[k].append(summary);n+=1
    if n!=15:raise ValueError('unexpected trace count')
    export={}
    for k,rows in outcomes.items():
        export[k]={"views":len(rows),"counts":{field:sum(bool(z.get(field)) for z in rows) for field in [
            "greedy_parses_correct","greedy_guard_passes","listed_semantic_match","listed_semantic_top_mass_matches",
            "canonical_probe_in_finite_set","best_finite_candidate_is_not_greedy","greedy_error_correct_candidate_in_finite_set"]},
            "distribution":{name:{"minimum":min(z[name] for z in rows),"median":statistics.median(z[name] for z in rows),"maximum":max(z[name] for z in rows)} for name in ['canonical_probe_marginal','greedy_exact_marginal','unlisted_residual']}}
    return {"scope":"Previously disclosed 3 misses, 15 fixed existing view crops; no new independent gameplay or calibration; no change to recognition, thresholds or model defaults.","greedy_decision_and_score_replayed":n,"posterior_algorithm":"exact CTC target marginal on row normalized model probabilities; finite unconstrained width-4/top-5 prefix shortlist plus greedy and empty. Not global top-k; no grammar forcing.","literal_caution":"stage uses canonical stage string, level uses integer digit-only probe, NOT manually verified full label spelling; separately grammar-semantic match in finite list.","by_field":export}
if __name__=='__main__':print(json.dumps(run(),indent=2,allow_nan=False))
