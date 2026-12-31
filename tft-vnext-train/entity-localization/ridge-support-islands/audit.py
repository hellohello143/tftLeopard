"""Old disclosed development diagnostic of frozen support-island selection only."""
import hashlib,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from islands import locate_alt
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate
from trace_ridges import trace
spec=importlib.util.spec_from_file_location('frozen_stage_matching',E/'ridge-stage-loss-audit'/'audit.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def overlaps(boxes):
    a=np.asarray(boxes,float).reshape(-1,4)
    if not len(a):return 0
    inter=np.maximum(0.,np.minimum(a[:,None,2:],a[None,:,2:])-np.maximum(a[:,None,:2],a[None,:,:2])).prod(2)
    area=(a[:,2:]-a[:,:2]).prod(1);iou=inter/np.maximum(1.,area[:,None]+area[None,:]-inter);return int(np.triu(iou>.5,1).sum())
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1);assert sha((P/path).read_bytes())==h
    summary={}
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows'];n=0
        arms={k:{'raw':{},'uncapped':{},**{f'cap{c}':{'ms':[]} for c in (8,16,40)}} for k in ('old','island')}
        for i,r in enumerate(rows):
            path=root/r['file'];assert sha(path.read_bytes())==r['sha256']
            with Image.open(path) as im:
                rgb=im.convert('RGB');assert rgb.size==(640,360) and all(sha(rgb.crop(x['xyxy']).tobytes())==x['crop_sha256'] for x in r['refs'])
                old,stages=trace(rgb);new=locate_alt(rgb,40,trace=True)
            refs=[z['xyxy'] for z in r['refs']];n+=len(refs)
            def add(k,s,boxes):
                a=arms[k][s];a['proposals']=a.get('proposals',0)+len(boxes)
                for m,c in [('iou',False),('center',True)]:a[m+'_matches']=a.get(m+'_matches',0)+mod.assess(boxes,refs,c)[0]
                a['overlap_pairs_iou_gt50']=a.get('overlap_pairs_iou_gt50',0)+overlaps(boxes)
            add('old','raw',stages['thresholded_local_max']);add('old','uncapped',stages['uncapped_duplicate_suppression'])
            add('island','raw',[z['body_xyxy'] for z in new['raw']]);add('island','uncapped',[z['body_xyxy'] for z in new['retained']])
            for cap in (8,16,40):
                for rep in (0,1):
                    for k in ('old','island') if (i+rep)%2==0 else ('island','old'):
                        fn=locate if k=='old' else locate_alt;t=time.perf_counter()
                        with Image.open(path) as im:q=fn(im,cap)
                        elapsed=(time.perf_counter()-t)*1000
                        assert q==(old if k=='old' else new['retained'])[:cap]
                        if rep:arms[k][f'cap{cap}']['ms'].append(elapsed)
                        else:add(k,f'cap{cap}',[x['body_xyxy'] for x in q])
        for a in arms.values():
            for r in a.values():
                if 'ms' in r:
                    t=r.pop('ms');r.update(p50_ms=round(float(np.median(t)),3),p95_ms=round(float(np.percentile(t,95)),3),warmed_calls=len(t))
                for k in ('iou','center'):r[k+'_missed']=n-r[k+'_matches'];r[k+'_unmatched_unknown']=r['proposals']-r[k+'_matches']
        summary[corpus]=dict(partial_refs=n,frames=len(rows),arms=arms)
    return dict(scope='One predeclared score-support-island selection vs old frozen peak/suppression; ten previous disclosed dev sources only. Same cap, old score/ROI/threshold/box geometry, no actual body identity or completeness. Partial reference matching separate IoU and center, unknown unmatched. Five warm calls per arm/corpus/cap, decode+geometry only.',corpora=summary)
if __name__=='__main__':print(json.dumps(run(),indent=2))
