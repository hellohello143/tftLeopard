"""Predeclared exact-score local neighborhood ablation. Aggregate only."""
import hashlib,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from peak_ablation import select,locate_alt
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate
spec=importlib.util.spec_from_file_location('stage_geometry_reference',E/'ridge-stage-loss-audit'/'audit.py')
stage=importlib.util.module_from_spec(spec);spec.loader.exec_module(stage)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('dependency mismatch')
    summary={};seen=set()
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows'];n=0
        res={k:{'raw_peaks':dict(),'uncapped':dict(),**{f'cap{c}':{'time':[]} for c in (8,16,40)}} for k in ('original','smaller')}
        for i,r in enumerate(rows):
            path=root/r['file'];digest=sha(path.read_bytes())
            if digest!=r['sha256'] or digest in seen:raise ValueError('invalid or duplicate source')
            seen.add(digest)
            refs=[z['xyxy'] for z in r['refs']];n+=len(refs)
            with Image.open(path) as im:
                rgb=im.convert('RGB')
                if rgb.size!=(640,360) or not all(sha(rgb.crop(ref['xyxy']).tobytes())==ref['crop_sha256'] for ref in r['refs']):raise ValueError('changed source crop')
                traced={k:select(rgb,40,alternative=(k=='smaller'),trace=True) for k in res}
            funcs={'original':locate,'smaller':locate_alt}
            def add(k,b,boxes):
                a=res[k][b];a['proposals']=a.get('proposals',0)+len(boxes)
                for key,center in [('iou',False),('center',True)]:a[key+'_matches']=a.get(key+'_matches',0)+stage.assess(boxes,refs,center)[0]
            for k,q in traced.items():
                add(k,'raw_peaks',q['raw_projected_boxes']);add(k,'uncapped',[z['body_xyxy'] for z in q['uncapped_retained']])
            for c in (8,16,40):
                for rep in range(2):
                    order=list(res) if (i+rep)%2==0 else list(res)[::-1]
                    for k in order:
                        t=time.perf_counter()
                        with Image.open(path) as im:result=funcs[k](im,c)
                        elapsed=(time.perf_counter()-t)*1000
                        if traced[k]['uncapped_retained'][:c]!=result:raise ValueError('fixed-output parity mismatch')
                        if rep:res[k][f'cap{c}']['time'].append(elapsed)
                        else:add(k,f'cap{c}',[z['body_xyxy'] for z in result])
        for arm in res.values():
            for a in arm.values():
                t=a.pop('time',[])
                if t:a.update(p50_ms=round(float(np.median(t)),3),p95_ms=round(float(np.percentile(t,95)),3),warmed_calls=len(t))
                for k in ('iou','center'):a[k+'_missed_refs']=n-a[k+'_matches'];a[k+'_unmatched_hypotheses']=a['proposals']-a[k+'_matches']
        summary[corpus]=dict(frames=len(rows),partial_refs=n,arms=res)
    return dict(scope='One predeclared 3x9 vs original 5x15 local maximum window. Immutable score, threshold, projection, greedy suppression and rank. Previously examined 10 partial review stills, no precision or gameplay accuracy. Five warmed file decode+geometry calls per arm/corpus/cap; shared CPU; timing not full pipeline.',corpora=summary)
if __name__=='__main__':print(json.dumps(run(),indent=2))
