"""Predeclared item NMS threshold comparison, aggregate only."""
import hashlib,importlib.util,json,sys,time
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
from ablation import pool,suppress,locate_alt
from item_shapes import item_shapes
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'item-shape-stage-audit'))
spec=importlib.util.spec_from_file_location('item_stage_assessor',E/'item-shape-stage-audit'/'audit.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def overlap_counts(boxes):
    q=np.asarray(boxes,dtype=float).reshape(-1,4)
    if not len(q):return dict(pairs_iou_gt20=0,pairs_iou_gt50=0,exact_duplicate_pairs=0,boxes_in_gt20_pairs=0)
    inter=np.maximum(0.,np.minimum(q[:,None,2:],q[None,:,2:])-np.maximum(q[:,None,:2],q[None,:,:2])).prod(2)
    area=(q[:,2:]-q[:,:2]).prod(1);iou=inter/np.maximum(1.,area[:,None]+area[None,:]-inter)
    np.fill_diagonal(iou,0)
    return dict(pairs_iou_gt20=int(np.triu(iou>.20,1).sum()),pairs_iou_gt50=int(np.triu(iou>.50,1).sum()),exact_duplicate_pairs=int(np.triu((q[:,None]==q[None,:]).all(2),1).sum()),boxes_in_gt20_pairs=int((iou>.20).any(1).sum()))
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('dependency mismatch')
    base=E.parent/'modern-global-acquisition';rows=json.loads((base/'PRIVATE-body-item-sprint-firstreview-frozen.json').read_text());assert len(rows)==18 and len({r['source_sha256'] for r in rows})==18
    stages=('uncapped','cap128','cap64','cap32','cap16');res={k:{s:Counter() for s in stages} for k in ['original20','alternative50']};raw=Counter();n=0;times={k:[] for k in res}
    def add(arm,st,pred,refs,cat):
        boxes=[q['source_item_like_xyxy'] for q in pred];m,ex=a.assess(boxes,refs);cm,ce=a.assess(boxes,refs,center=True)
        r=res[arm][st];r.update(proposals=len(boxes),iou_matches=m,center_matches=cm,iou_compatible_refs=int(ex.sum()),center_compatible_refs=int(ce.sum()),**overlap_counts(boxes))
        r.update(adjacent_candidate_iou_compatible=int((cat&ex).sum()),relation_unknown_iou_compatible=int((~cat&ex).sum()))
    for i,r in enumerate(rows):
        path=base/'private'/r['source_file'];assert sha(path.read_bytes())==r['source_sha256'];refs=r['item_icon_candidates'];n+=len(refs)
        with Image.open(path) as im:
            rgb=im.convert('RGB');assert list(rgb.size)==r['source_dimensions']==[1280,720]
            assert all(sha(rgb.crop(q['bbox_xyxy_half_open']).tobytes())==q['crop_rgb_sha256'] for q in refs)
            cand=pool(rgb);frozen=suppress(cand,rgb.size,None,False);alt=suppress(cand,rgb.size,None,True)
            for c in (16,32,64,128):
                assert frozen[:c]==item_shapes(rgb,c) and alt[:c]==suppress(cand,rgb.size,c,True)
        raw.update(candidates=len(cand))
        boxes=[q['bbox_xyxy_half_open'] for q in refs];cat=np.asarray([q['holder_relation_status']=='approximate_adjacency_candidate_not_verified' for q in refs],bool)
        pred={'original20':frozen,'alternative50':alt}
        raw_boxes=[[int(round(x*s)) for x,s in zip(q,(1280/704,720/396,1280/704,720/396))] for _,q in cand]
        raw['iou_matches']+=a.assess(raw_boxes,boxes)[0];raw['center_matches']+=a.assess(raw_boxes,boxes,True)[0]
        for k,out in pred.items():
            add(k,'uncapped',out,boxes,cat)
            for c in (128,64,32,16):add(k,f'cap{c}',out[:c],boxes,cat)
        fns={'original20':item_shapes,'alternative50':locate_alt}
        for rep in range(3):
            order=list(fns) if (i+rep)%2 else list(fns)[::-1]
            for k in order:
                t=time.perf_counter()
                with Image.open(path) as im:result=fns[k](im,64)
                ms=(time.perf_counter()-t)*1000
                assert result==pred[k][:64]
                if rep:times[k].append(ms)
    summary={}
    for k,z in res.items():
        out={}
        for st,c in z.items():
            c=dict(c)
            for m in ('iou','center'):c[m+'_missed_refs']=n-c[m+'_matches'];c[m+'_unmatched_hypotheses']=c['proposals']-c[m+'_matches']
            out[st]=c
        out['timing_cap64']=dict(warmed_calls=len(times[k]),p50_ms=round(float(np.median(times[k])),3),p95_ms=round(float(np.percentile(times[k],95)),3))
        summary[k]=out
    return dict(scope='Fixed .50 vs .20 normalized-coordinate NMS threshold, exact same score pool and caps on already reviewed partial item-like geometry. Rounded native overlap counts descriptive only, unmatched hypotheses not false positives. 18 old source files, no training, labels or semantic claims. 2 warmed read/decode+proposal calls per frame/arm at cap64.',frames=len(rows),selected_partial_refs=n,raw_same_pool=dict(raw),arms=summary)
if __name__=='__main__':print(json.dumps(run(),indent=2))
