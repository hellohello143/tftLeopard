"""Two fresh PC 1280 partial visible body cohorts, frozen exact halfscale only."""
import json,hashlib,time
from pathlib import Path
import numpy as np
from PIL import Image
from highres_transfer import run
from audit_dev import match,ARMS,verify
P=Path(__file__).resolve().parent;E=P.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def group():return dict(refs=0,matches=0,props=0,clear_refs=0,clear_matches=0,bench_refs=0,bench_matches=0,marker_absent_refs=0,marker_absent_matches=0,weak_refs=0,weak_matches=0,times=[])
def go():
 verify();hf=P/'private/highres-freeze.json';d=json.loads((P/'private/prospective-reference.json').read_text());assert sha(hf)==d['protocol_sha256'];f=json.loads(hf.read_text());assert sha(P/'private/freeze.json')==f['original_freeze_sha256'] and sha(P/'highres_transfer.py')==f['wrapper_sha256']
 agg={k:group() for k in ARMS}
 for ix,row in enumerate(d['rows']):
    p=E.parent/row['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];refs=row['refs']
    with Image.open(p) as im:
      rgb=im.convert('RGB');assert rgb.size==(1280,720) and all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in refs)
    gt={'refs':[v['xyxy'] for v in refs],'clear_refs':[v['xyxy'] for v in refs if v['qualifier']=='clear'],'bench_refs':[v['xyxy'] for v in refs if v['zone_hint']=='bench'],'marker_absent_refs':[v['xyxy'] for v in refs if v['marker_visibility']=='not_observed'],'weak_refs':[v['xyxy'] for v in refs if v['marker_visibility']=='weak_visible']};base={}
    for rep in range(4):
     for k in ARMS[::1 if (rep+ix)%2 else -1]:
        t=time.perf_counter();r=run(p.read_bytes(),k,'board_verified');v=json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000;a=agg[k]
        if rep:assert v==base[k];a['times'].append(dt);continue
        base[k]=v;pb=[q['bbox_xyxy_px'] for q in r['candidates']];a['props']+=len(pb)
        for name,rr in gt.items():a[name]+=len(rr);a[name.replace('refs','matches')]+=len(match(pb,rr))
 for a in agg.values():
    ts=a.pop('times');a.update(missed=a['refs']-a['matches'],unmatched=a['props']-a['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),warm_calls=len(ts))
 return dict(scope='Two genuinely new creator PC source previews at1280; fixed whole-raster halfscale to640 and exact x2 projection. Independent selected body refs before predictions, markerless bench geometry and clear planning/near-PvE field. Stage context does not prove visible neutral enemy, none independently clear so zero neutral refs rather than fabricated denominator. No mobile, no identity/deployment, no calibrated viewport, no exhaustive truth. Same budget ridge16 vs8+8 mixture and ridge24 vs16+8 mixture, duplicates retained. 3 warm file/hash/decode/resize+geometry+JSON calls per source/arm.',frames=len(d['rows']),results=agg)
if __name__=='__main__':print(json.dumps(go(),indent=2))
