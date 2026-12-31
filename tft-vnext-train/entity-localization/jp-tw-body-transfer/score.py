"""Five fresh JP/TW body-only scenes and one independently known postgame control."""
import sys,json,hashlib,time
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'));from frame import run
sys.path.insert(0,str(E/'validated-viewport-ridges'));from viewport import run as strict
sys.path.insert(0,str(E/'embedded-viewport-transfer'));from approximate import run as approx
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
 n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return n/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def matches(a,b):
 if not a or not b:return []
 q=np.array([[iou(x,y) for y in b] for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return [(int(u),int(v)) for u,v in zip(i,j) if q[u,v]>=.5]
def group():return dict(frames=0,refs=0,props=0,matches=0,clear_refs=0,clear_matches=0,bench_refs=0,bench_matches=0,neutral_refs=0,neutral_matches=0,ms=[])
def go():
 proto=P/'private/protocol.json';f=json.loads((P/'private/frozen-reference.json').read_text());assert sha(proto)==f['protocol_sha256'];assert all(sha(P/k)==v for k,v in json.loads(proto.read_text())['code_sha256'].items());out={k:{c:group() for c in (8,16)} for k in ['gameplay_full_preview','embedded_full_preview_diagnostic','embedded_display_crop_diagnostic']};controls={}
 for idx,row in enumerate(f['rows']):
    p=E.parent/row['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];refs=row['refs']
    with Image.open(p) as im:
        rgb=im.convert('RGB');assert rgb.size==(640,360) and all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in refs)
    scene=row['scene']
    if scene=='postgame_negative':
        q=run(p,'unknown',8);assert not q['candidates'];z=strict(raw,'unknown',None);assert not z['candidates'];controls['postgame_unknown_correct_abstention']=True
        controls['forced_wrong_scene_unreviewed_candidates']={c:len(run(p,'board_verified',c)['candidates']) for c in [8,16]};continue
    arms={'gameplay_full_preview':lambda c:run(p,'board_verified',c)}
    if scene=='embedded_display':
        z=strict(raw,'board_verified',None);assert not z['candidates'] and z['reason']=='board_or_viewport_unverified'
        z=strict(raw,'board_verified',row['display_rect']);assert not z['candidates'] and z['reason']=='unsupported_exact_viewport_scale'
        controls['embedded_exact_viewport_abstention']=True
        arms={'embedded_full_preview_diagnostic':lambda c:run(p,'board_verified',c),'embedded_display_crop_diagnostic':lambda c:approx(p.read_bytes(),row['display_rect'],c)}
    GT={'refs':[x['xyxy'] for x in refs],'clear_refs':[x['xyxy'] for x in refs if x['qualifier']=='clear' and x['zone_hint']!='neutral'],'bench_refs':[x['xyxy'] for x in refs if x['zone_hint']=='bench'],'neutral_refs':[x['xyxy'] for x in refs if x['zone_hint']=='neutral']}
    # Main actor reference metric excludes separate PvE neutral cohort; unmatched may include neutrals or unreviewed actors.
    GT['refs']=[x['xyxy'] for x in refs if x['zone_hint']!='neutral']
    first={}
    for rep in range(4):
      for arm in list(arms)[::1 if (idx+rep)%2 else -1]:
       for cap in [8,16][::1 if (idx+rep)%2 else -1]:
        t=time.perf_counter();r=arms[arm](cap);s=json.dumps(r,allow_nan=False);dt=(time.perf_counter()-t)*1000;a=out[arm][cap]
        if rep:assert first[(arm,cap)]==s;a['ms'].append(dt);continue
        first[(arm,cap)]=s;props=[v['bbox_xyxy_px'] for v in r['candidates']];a['frames']+=1;a['props']+=len(props)
        for k,b in GT.items():a[k]+=len(b);a[k.replace('refs','matches')]+=len(matches(props,b))
 for arm in out.values():
    for a in arm.values():
       ts=a.pop('ms');a.update(missed=a['refs']-a['matches'],unmatched_vs_non_neutral_partial=a['props']-a['matches'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1),warm_calls=len(ts))
 return dict(scope='Five new JP/TW actual 640 gameplay previews from three creators, including Double Up scout (no owner/queue inference), early PvE neutral geometry separate, a shifted embedded display, plus one distinct known postgame result. Selected partial visible body geometry; not exhaustive truth or precision. Four full scene source-raster diagnostic, embedded strict abstains, separate uncalibrated full preview/approx display-crop arms. Forced wrong-scene result diagnostic only. Three warm read/hash/decode/geometry/JSON calls per cap/source. No unit identity, rank, deployment, grid or occupancy.',results=out,controls=controls)
if __name__=='__main__':print(json.dumps(go(),indent=2))
