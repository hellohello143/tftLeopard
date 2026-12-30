import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import json,hashlib,sys,time
from PIL import Image
import numpy as np
from refine import propose
P=Path(__file__).resolve().parent;E=P.parent
for g in ['fast-region-proposals','thumbnail-ridges-fast']:sys.path.insert(0,str(E/g))
from fast_ridges import locate
from evaluate import pairs
def run():
    fs={'new_8_vods':P/'private/frozen-reference.json','seen_creator_transfer':E/'ridge-transfer/private/frozen-reference.json','earlier_4':E/'ridge-verifier/private/frozen-reference.json','earlier_3_combat':E/'thumbnail-ridges/private/frozen-reference.json','older_3':E/'lowres-board-scale/private/frozen-reference.json','older_4':E/'sparse-rail-cascade/private/frozen-reference.json'};agg={}
    for name,f in fs.items():
        d=json.loads(f.read_text())
        if name.startswith('new'):assert hashlib.sha256((P/'refine.py').read_bytes()).hexdigest()==d['rule_sha256']
        a={k:dict(frames=0,refs=0,proposals=0,matches=0,times=[]) for k in ['fixed8','local8','fixed16','local16']}
        for i,r in enumerate(d['rows']):
            if not r.get('board',True):continue
            p=E.parents[1]/r['file']; assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
            with Image.open(p) as im:
                rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(q['xyxy']).tobytes()).hexdigest()==q['crop_sha256'] for q in r['refs'])
            refs=[q['xyxy'] for q in r['refs']]
            for rep in range(2):
                keys=list(a);keys=keys[(i+rep)%4:]+keys[:(i+rep)%4]
                for arm in keys:
                    st=time.perf_counter(); cap=8 if arm.endswith('8') else 16
                    with Image.open(p) as im:
                        rr=locate(im,cap);rgb=np.array(im.convert('RGB')) if arm.startswith('local') else None
                        boxes=[propose(rgb,*q['source_ridge_point'],q['body_xyxy']) if rgb is not None else q['body_xyxy'] for q in rr]
                    dt=(time.perf_counter()-st)*1000;v=a[arm];v['times'].append(dt)
                    if rep==0:v['frames']+=1;v['refs']+=len(refs);v['proposals']+=len(boxes);v['matches']+=pairs(boxes,refs)
        for v in a.values():
            ts=v.pop('times');v.update(missed=v['refs']-v['matches'],unmatched=v['proposals']-v['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1))
        agg[name]=a
    return dict(scope='Fixed source-blind analytic saliency/shape box refinement only. No real-source training or learned templates. Detector, scores and any returned marker count unchanged between paired arms. Eight unused VODs without replacement from previously seen creators, frozen before predictions. Incomplete source-local body boxes and no unit ID. Body IoU>=.5, phase externally supplied. Shared-CPU decode to candidates, two calls/arm/frame.',sets=agg)
if __name__=='__main__':print(json.dumps(run(),indent=2))
