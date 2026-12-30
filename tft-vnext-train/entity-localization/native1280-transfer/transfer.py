"""New high-resolution body-only replay; existing prior weights and source frozen."""
import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
import hashlib,json,time,sys
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
import joblib
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2';R=E/'health-rail-v1'
for g in (F,V,R,E/'thumbnail-ridges-fast'):sys.path.insert(0,str(g))
from backend import load_v2
from evaluate import load
from proposals import ious
from rail import detect as detect_rail
from fast_ridges import locate as ridge
def match(b,r):
    if not b or not r:return []
    a=np.array([ious(x,r) for x in b]);i,j=linear_sum_assignment((a>=.5)*(max(a.shape)+1+a),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if a[u,v]>=.5]
def go():
    fp=P/'private/frozen-reference.json';d=json.loads(fp.read_text());m,c=load(E/'v2/weights.npz');mod=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so')
    artifact=R/'private/research.joblib';prot=json.loads((R/'private/frozen-keane-inputs.json').read_text());assert hashlib.sha256(artifact.read_bytes()).hexdigest()==prot['model_sha256'] and hashlib.sha256((R/'rail.py').read_bytes()).hexdigest()==prot['predictor_sha256'];a=joblib.load(artifact)
    arms=['native','rail','native_union_rail','halfscale_ridge8','halfscale_ridge16'];acc={g:{arm:dict(frames=0,proposals=0,refs=0,matches=0,clear_refs=0,clear_matches=0,bench_refs=0,bench_matches=0,contact_residuals=[],ms=[]) for arm in arms} for g in ['all','drag_grid','others']}
    for i,row in enumerate(d['rows']):
        f=E.parents[1]/row['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256']
        with Image.open(f) as im:
            rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in row['refs'])
        allr=row['refs'];ref=[v['xyxy'] for v in allr];clear=[v['xyxy'] for v in allr if v['qualifier']=='clear'];bench=[v['xyxy'] for v in allr if v['screen_zone_hint']=='bench']
        for rep in range(3):
            order=arms[(i+rep)%len(arms):]+arms[:(i+rep)%len(arms)]
            for arm in order:
                t=time.perf_counter()
                with Image.open(f) as im:
                    rgb=im.convert('RGB')
                    if arm.startswith('halfscale'):
                        small=rgb.resize((640,360),Image.Resampling.BILINEAR);q=ridge(small,8 if arm.endswith('8') else 16);boxes=[[2*z for z in p['body_xyxy']] for p in q]
                    else:
                        n=[p['estimated_body_xyxy'] for p in mod.detect_hybrid(np.asarray(rgb),m,c)] if arm!='rail' else [];rr=[p['body_xyxy'] for p in detect_rail(rgb,a)] if arm!='native' else []
                        if arm=='native_union_rail':
                            boxes=list(n)
                            for z in rr:
                                if not boxes or np.max(ious(z,boxes))<.48:boxes.append(z)
                        else:boxes=n or rr
                dt=(time.perf_counter()-t)*1000
                for g in ['all','drag_grid' if row['grid_visible'] else 'others']:
                    v=acc[g][arm]
                    if rep:v['ms'].append(dt);continue
                    matched=match(boxes,ref);v['frames']+=1;v['proposals']+=len(boxes);v['refs']+=len(ref);v['matches']+=len(matched);v['clear_refs']+=len(clear);v['clear_matches']+=len(match(boxes,clear));v['bench_refs']+=len(bench);v['bench_matches']+=len(match(boxes,bench))
                    for u,j in matched:
                        contact=allr[j]['reviewed_contact_xy']
                        if contact:
                            l,t,r,b=boxes[u];v['contact_residuals'].append(float(np.hypot((l+r)/2-contact[0],b-1-contact[1])))
    for g in acc.values():
        for v in g.values():
            ts=v.pop('ms');ds=v.pop('contact_residuals');v.update(missed=v['refs']-v['matches'],unmatched_to_partial_refs=v['proposals']-v['matches'],reviewed_contact_matched_count=len(ds),contact_median_px=round(float(np.median(ds)),2) if ds else None,decode_geometry_p50_ms=round(float(np.median(ts)),1),decode_geometry_p95_ms=round(float(np.percentile(ts,95)),1))
    return dict(scope='Six distinct new 1280x720 source preview VODs, no earlier same-frame resolution upgrades included. Approximate manual source-local all visible plausible bodies, 61 selected including ambiguous partial/effects; strict clear subset separate. Native prior and original low-saturation rail unchanged; halfscale 640 ridge method uses original 640 rules with 2x mapping back to full pixels. IoU>=.5 one-to-one, partial labels not exhaustive. Contact residual median conditional on matched reviewed contacts, never cell/deployment/occupancy. Two visible drag-grid screens have UI occlusion and uncertain held/selection; scene state externally reviewed. Timings decode and complete body geometry, no OCR or identity. No real-source training or threshold fitting.',reference_sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),results=acc)
if __name__=='__main__':print(json.dumps(go(),indent=2))
