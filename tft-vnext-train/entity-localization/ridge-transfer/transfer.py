import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import json,hashlib,time,sys
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2'
for d in [F,V,E/'thumbnail-ridges-fast']:sys.path.insert(0,str(d))
from backend import load_v2
from evaluate import load
from proposals import ious
from fast_ridges import locate
def pairs(mat,mask):
    if not mat.size:return []
    n=max(mat.shape);rr,cc=linear_sum_assignment(mask*(n+1+mat),maximize=True);return [(int(i),int(j)) for i,j in zip(rr,cc) if mask[i,j]]
def run():
    f=P/'private/frozen-reference.json';doc=json.loads(f.read_text());assert hashlib.sha256((E/'thumbnail-ridges-fast/fast_ridges.py').read_bytes()).hexdigest()==doc['rule_sha256'];mod=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so');m,c=load(E/'v2/weights.npz')
    arms=['prior','ridge8','ridge16'];ss={k:dict(frames=0,proposals=0,refs=0,matches=0,classes={},ts=[]) for k in arms}
    for i,r in enumerate(doc['rows']):
        p=E.parents[1]/r['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
        with Image.open(p) as im:
            rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(q['xyxy']).tobytes()).hexdigest()==q['crop_sha256'] for q in r['refs'])
        refs=[q['xyxy'] for q in r['refs']];xy=np.array([q['rail_point_xy_px'] or [-9999,-9999] for q in r['refs']])
        for rep in range(3):
            order=arms[(rep+i)%3:]+arms[:(rep+i)%3]
            for k in order:
                t=time.perf_counter()
                with Image.open(p) as im:
                    if k=='prior':
                        out=mod.detect_hybrid(np.asarray(im.convert('RGB')),m,c);boxes=[q['estimated_body_xyxy'] for q in out]
                        pts=[[(q['marker_xyxy'][0]+q['marker_xyxy'][2])/2,(q['marker_xyxy'][1]+q['marker_xyxy'][3])/2] for q in out]
                    else:
                        out=locate(im,8 if k=='ridge8' else 16);boxes=[q['body_xyxy'] for q in out];pts=[q['source_ridge_point'] for q in out]
                dt=(time.perf_counter()-t)*1000;a=ss[k]
                if rep:a['ts'].append(dt);continue
                a['frames']+=1;a['refs']+=len(refs);a['proposals']+=len(boxes)
                iou=np.array([ious(b,refs) for b in boxes]).reshape(len(boxes),len(refs));ij=pairs(iou,iou>=.5);a['matches']+=len(ij);hit=set(j for u,j in ij)
                dd=np.abs(np.asarray(pts).reshape(-1,1,2)-xy[None,:,:]);mv=(dd[:,:,0]<=9)&(dd[:,:,1]<=3);ijm=pairs(1/(1+dd.sum(-1)),mv);mhits=set(j for u,j in ijm);same_body={j for u,j in ijm if iou[u,j]>=.5}
                for j,q in enumerate(r['refs']):
                    cc=a['classes'].setdefault(q['rail_class'],dict(selected_bodies=0,body_matched=0,rail_point_matched=0,matched_rail_projects_to_correct_body=0))
                    cc['selected_bodies']+=1;cc['body_matched']+=j in hit;cc['rail_point_matched']+=j in mhits;cc['matched_rail_projects_to_correct_body']+=j in same_body
    for a in ss.values():
        w=a.pop('ts');a.update(missed=a['refs']-a['matches'],unmatched=a['proposals']-a['matches'],p50_ms=round(float(np.median(w)),1),p95_ms=round(float(np.percentile(w,95)),1))
    return dict(scope='Eight creator-disjoint (relative to earlier low-res ridge studies) Twitch stills from three new channels: 69 selected visible body boxes. References include source-local rough rail center and coarse color/absence independently frozen before predictions. Bodies matched one-to-one IoU>=.5; visible rail center matched one-to-one within ±9px horizontally, ±3px vertically. Source-level no identity, no exhaustive corpus or precision, no exact capture patch inferred. Timings are 16 postwarm calls per arm decode through proposals in a shared environment.',source_video_groups=len(set(r['group'] for r in doc['rows'])),source_creators=len(set(r['creator'] for r in doc['rows'])),reference_sha256=hashlib.sha256(f.read_bytes()).hexdigest(),stats=ss)
if __name__=='__main__':print(json.dumps(run(),indent=2))
