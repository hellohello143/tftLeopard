"""Frozen normalized-geometry native ridge versus unchanged halfscale."""
import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
import hashlib,json,sys,time
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
from native_ridge import locate as native
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2'
for g in [F,V,E/'thumbnail-ridges-fast']:sys.path.insert(0,str(g))
from backend import load_v2
from evaluate import load
from proposals import ious
from fast_ridges import locate as half
def matches(b,r):
    if not b or not r:return []
    m=np.array([ious(p,r) for p in b]);i,j=linear_sum_assignment((m>=.5)*(max(m.shape)+1+m),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if m[u,v]>=.5]
def go():
    f=P/'private/frozen-reference.json';d=json.loads(f.read_text())
    for p,sha in d['code_sha256'].items():assert hashlib.sha256((P/p).read_bytes()).hexdigest()==sha
    m,c=load(E/'v2/weights.npz');base=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so')
    arms=['prior_marker','half8','native8','half16','native16'];a={k:dict(frames=0,refs=0,props=0,matches=0,clear_refs=0,clear_matches=0,local_bench_refs=0,local_bench_matches=0,contact_res=[],times=[]) for k in arms}
    for i,row in enumerate(d['rows']):
        p=E.parents[1]/row['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
        with Image.open(p) as im:
            rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(q['xyxy']).tobytes()).hexdigest()==q['crop_sha256'] for q in row['refs'])
        rr=row['refs'];gt=[q['xyxy'] for q in rr];clear=[q['xyxy'] for q in rr if q['qualifier']=='clear'];bench=[q['xyxy'] for q in rr if q['screen_zone_hint']=='bench']
        for rep in range(4):
            order=arms[(rep+i)%len(arms):]+arms[:(rep+i)%len(arms)]
            for arm in order:
                t=time.perf_counter()
                with Image.open(p) as im:
                    rgb=im.convert('RGB')
                    if arm=='prior_marker':b=[q['estimated_body_xyxy'] for q in base.detect_hybrid(np.asarray(rgb),m,c)]
                    elif arm.startswith('half'):b=[[int(2*z) for z in q['body_xyxy']] for q in half(rgb.resize((640,360),Image.Resampling.BILINEAR),8 if arm.endswith('8') else 16)]
                    else:b=[q['body_xyxy'] for q in native(rgb,8 if arm.endswith('8') else 16)]
                dt=(time.perf_counter()-t)*1000;v=a[arm]
                if rep:v['times'].append(dt);continue
                q=matches(b,gt);v['frames']+=1;v['refs']+=len(gt);v['props']+=len(b);v['matches']+=len(q);v['clear_refs']+=len(clear);v['clear_matches']+=len(matches(b,clear));v['local_bench_refs']+=len(bench);v['local_bench_matches']+=len(matches(b,bench))
                for u,j in q:
                    contact=rr[j]['reviewed_contact_xy']
                    if contact:
                        l,t,r,bottom=b[u];v['contact_res'].append(float(np.hypot(.5*(l+r)-contact[0],bottom-1-contact[1])))
    for v in a.values():
        ds=v.pop('contact_res');ts=v.pop('times');v.update(missed=v['refs']-v['matches'],unmatched=v['props']-v['matches'],contact_match_count=len(ds),contact_median_px=round(float(np.median(ds)),2) if ds else None,decode_geometry_p50_ms=round(float(np.median(ts)),1),decode_geometry_p95_ms=round(float(np.percentile(ts,95)),1))
    return dict(scope='Six other 1280×720 VOD stills with source-only body reviews frozen before prediction. No same-frame prior low-res or earlier 6-source body test. Other project semantic review outputs untouched. Direct native ridge doubles normalized kernel lengths/offsets/ROI/projection and min peak separation; discrete filter centers differ and no bit-equivalence is claimed. Half prior unchanged 640 downsample and ×2 coordinates. One-to-one IoU≥0.50 on partial actor geometry only, clear and local bench subgroups separately. Contact median conditional on matched reviewed contact points, not occupancy or deployment; no unit ID. Timing from 18 postwarm decode→candidate calls per arm on shared CPU.',review_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),results=a)
if __name__=='__main__':print(json.dumps(go(),indent=2))
