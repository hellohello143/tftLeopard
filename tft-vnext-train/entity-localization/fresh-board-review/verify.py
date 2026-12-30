import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import json,hashlib,time,sys
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2'
for d in (F,V,E/'thumbnail-ridges-fast'):sys.path.insert(0,str(d))
from backend import load_v2
from fast_ridges import locate
from evaluate import load
from proposals import ious
def match(boxes,refs):
    if not boxes or not refs:return []
    a=np.array([ious(x,refs) for x in boxes]);i,j=linear_sum_assignment((a>=.5)*(max(a.shape)+1+a),maximize=True)
    return [(int(p),int(q)) for p,q in zip(i,j) if a[p,q]>=.5]
def go():
    model=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so');weights,cut=load(E/'v2/weights.npz')
    f=P/'private/frozen-reference.json';d=json.loads(f.read_text());assert hashlib.sha256((E/'thumbnail-ridges-fast/fast_ridges.py').read_bytes()).hexdigest()==d['rule_sha256'];arms=['prior','ridge8','ridge16'];st={k:dict(matches=0,proposals=0,ts=[],contact_residuals=[]) for k in arms}; total=0;contacts=0;rails=0;example=None
    for i,r in enumerate(d['rows']):
        p=E.parents[1]/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
        with Image.open(p) as im:
            rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in r['refs'])
        gt=[q['xyxy'] for q in r['refs']];total+=len(gt);contacts+=sum(q['reviewed_visible_contact_xy'] is not None for q in r['refs']);rails+=sum(q['reviewed_rail_point'] is not None for q in r['refs'])
        for rep in range(4):
            order=arms[(i+rep)%3:]+arms[:(i+rep)%3]
            for arm in order:
                ts=time.perf_counter()
                with Image.open(p) as im:
                    if arm=='prior':bb=[q['estimated_body_xyxy'] for q in model.detect_hybrid(np.array(im.convert('RGB')),weights,cut)]
                    else:bb=[q['body_xyxy'] for q in locate(im,8 if arm=='ridge8' else 16)]
                ms=(time.perf_counter()-ts)*1000;a=st[arm]
                if rep:a['ts'].append(ms);continue
                matched=match(bb,gt);a['matches']+=len(matched);a['proposals']+=len(bb)
                for u,j in matched:
                    pt=r['refs'][j]['reviewed_visible_contact_xy']
                    if pt:
                        x,y,right,bot=bb[u];a['contact_residuals'].append(float(np.hypot(.5*(x+right)-pt[0],bot-1-pt[1])))
                if i==4 and arm=='ridge8':example=dict(source_sha256=r['sha256'],boxes=bb,refs=r['refs'],matched=matched,frame=r['file'])
    for a in st.values():
        ts=a.pop('ts');dis=a.pop('contact_residuals');a.update(refs=total,matches_with_reviewed_contacts=len(dis),bottom_center_to_reviewed_contact_median_px=round(float(np.median(dis)),2) if dis else None,missed=total-a['matches'],unmatched_to_references=a['proposals']-a['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1))
    report=dict(scope='Five new VODs from two creator groups absent from the prior 30 low-resolution board benchmark (not necessarily absent from unrelated phase sources). No training/tuning on frames and no technique change. Pre-frozen partial body boxes, approximate rail points, and visibly discernible foot contacts, all original 640x360 stills. IoU>=.50 one-to-one. Source-local footpoint residual diagnostic only on true matches with reviewed foot contact; never a cell or ownership prediction. Timing shared CPU 15 postwarm calls per arm, file decode plus full proposals.',frames=len(d['rows']),distinct_source_creators=len(set(r['creator'] for r in d['rows'])),selected_bodies=total,reviewed_rail_points=rails,reviewed_visible_contacts=contacts,reference_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),arms=st)
    (P/'public/aggregate.json').write_text(json.dumps(report,indent=2));(P/'private/predeclared-example.json').write_text(json.dumps(example,indent=2));print(json.dumps(report));print('example',len(example['matched']),len(example['refs']),len(example['boxes']))
if __name__=='__main__':go()
