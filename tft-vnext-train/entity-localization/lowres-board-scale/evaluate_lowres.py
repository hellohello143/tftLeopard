import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
import json,sys,hashlib,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from small_frame import body_candidates
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2'
for x in (F,V):sys.path.insert(0,str(x))
from evaluate import load,pairs
from proposals import ious
from backend import load_v2
def metric(out,ref,t):
    if not out or not ref:return 0
    arr=np.array([ious(b,ref) for b in out]); rr,cc=linear_sum_assignment((arr>=t)*(max(arr.shape)+1+arr),maximize=True)
    return int(np.count_nonzero(arr[rr,cc]>=t))
def run():
    docs={name:json.loads(f.read_text()) for name,f in [('next_3_creator_vods',P/'private/frozen-reference.json'),('seen_4_creator_vods',E/'sparse-rail-cascade/private/frozen-reference.json')]};assert hashlib.sha256((P/'small_frame.py').read_bytes()).hexdigest()==docs['next_3_creator_vods']['rule_sha256']
    mod=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so');m,c=load(E/'v2/weights.npz');det=lambda arr:mod.detect_hybrid(arr,m,c);result={}
    for key,d in docs.items():
        result[key]=res={arm:dict(frames=0,ref=0,proposals=0,match_IoU50=0,diagnostic_match_IoU30=0,ts=[]) for arm in ('unchanged','up2')}
        for i,r in enumerate(d['rows']):
            p=E.parents[1]/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256'];refs=[q['xyxy'] for q in r['refs']]
            with Image.open(p) as im:
                rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(q['xyxy']).tobytes()).hexdigest()==q['crop_sha256'] for q in r['refs'])
            for rep in range(4):
                for arm in list(res)[::1 if (rep+i)%2 else -1]:
                    ts=time.perf_counter()
                    with Image.open(p) as im:bb=body_candidates(im,det,normalize=arm=='up2')
                    ts=(time.perf_counter()-ts)*1000;a=res[arm]
                    if rep: a['ts'].append(ts)
                    if rep==0:a['frames']+=1;a['ref']+=len(refs);a['proposals']+=len(bb);a['match_IoU50']+=metric(bb,refs,.5);a['diagnostic_match_IoU30']+=metric(bb,refs,.3)
        for a in res.values():
            ts=a.pop('ts');a.update(missed_IoU50=a['ref']-a['match_IoU50'],unmatched_IoU50=a['proposals']-a['match_IoU50'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1))
    return dict(scope='Frozen prior weights, fixed bilinear 2x below <=800x400 then restores original coordinates. Primary one-to-one IoU >=.5; loose IoU .3 secondary, not interchangeable. Selected visible partial references at 640x360 only; no identity/occupancy and no claims about other patches or whole-state speed. Four previously seen sources plus three other creator/VOD groups predeclared for confirmation. Decode and complete marker geometry timed on shared hardware.',sets=result)
if __name__=='__main__':print(json.dumps(run(),indent=2))
