import json,hashlib,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from approximate import run as approx
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'validated-viewport-ridges'));from viewport import run as validated
sys.path.insert(0,str(E/'native-scaled-ridges'));from highres_frame import run as full
def iou(a,b):
 n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def pairs(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def go():
 f=P/'private/frozen-reference.json';d=json.loads(f.read_text());assert all(hashlib.sha256((P/k).read_bytes()).hexdigest()==v for k,v in d['code_sha256'].items());arms=['full8','display8','full16','display16'];out={k:dict(frames=0,refs=0,props=0,matches=0,clear_refs=0,clear_matches=0,bench_refs=0,bench_matches=0,drag_display_matched=None,ts=[]) for k in arms};unknown=noninteger=0
 for i,r in enumerate(d['rows']):
    p=E.parents[1]/r['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
    with Image.open(p) as im:rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in r['refs'])
    vp=r['caller_approximate_display_rect'];a=validated(raw,'board_verified',None);b=validated(raw,'board_verified',vp);assert not a['candidates'] and not b['candidates'];unknown+=1;noninteger+=b['reason']=='unsupported_exact_viewport_scale'
    gt=[v['xyxy'] for v in r['refs']];clear=[v['xyxy'] for v in r['refs'] if v['qualifier']=='clear'];bench=[v['xyxy'] for v in r['refs'] if v['zone_hint']=='bench']
    for rep in range(4):
     order=arms[(i+rep)%4:]+arms[:(i+rep)%4]
     for k in order:
         cap=8 if k.endswith('8') else 16;t=time.perf_counter();data=p.read_bytes();q=full(data,'board_verified','halfscale',cap) if k.startswith('full') else approx(data,vp,cap);json.dumps(q,allow_nan=False);dt=(time.perf_counter()-t)*1000;a=out[k]
         if rep:a['ts'].append(dt);continue
         b=[v['bbox_xyxy_px'] for v in q['candidates']];mm=pairs(b,gt);a['frames']+=1;a['refs']+=len(gt);a['props']+=len(b);a['matches']+=len(mm);a['clear_refs']+=len(clear);a['clear_matches']+=len(pairs(b,clear));a['bench_refs']+=len(bench);a['bench_matches']+=len(pairs(b,bench))
         if i==0:a['drag_display_matched']=any(r['refs'][j]['qualifier']=='dragged_highlight_display' for u,j in mm)
 for a in out.values():
    ts=a.pop('ts');a.update(missed=a['refs']-a['matches'],unmatched=a['props']-a['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),warm_calls=len(ts))
 return dict(scope='Three new 1280 embedded-display stills same creator/three VODs, exact game viewport unverified and approximate displayed rectangle not exact integer ratio; verified route abstains. Independent native-pixel body review before predictions. Separate uncalibrated full preview vs approximate displayed-crop normalization diagnostic, source preview raster coordinates only. Partial selected body IoU≥.50, no calibrated cell registration, actual occupancy, identity or deployment (highlighted drag not settled). Full bytes/hash/decode/geometry/JSON timing, no OCR. No original pixels/labels.',strict_unknown_viewport_abstained=unknown,approximate_noninteger_rect_rejected=noninteger,preview_only_results=out)
if __name__=='__main__':print(json.dumps(go(),indent=2))
