"""Frozen generated-only MobileNet verifier transfer onto the old actual 30-board diagnostic."""
import sys,time,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from verify import load,Embedder,MODEL_SHA,MODEL,sha,rank,pool,P,E,candidates
sys.path.insert(0,str(E/'silhouette-proposals'));from audit_dev import match
def go():
    f=json.loads((P/'private/freeze.json').read_text());artifact=P/'private/generated-verifier.npz';assert sha(artifact)==f['artifact_sha'] and sha(MODEL)==f['backbone_sha'];assert all(sha(P/k)==v for k,v in f['code_sha256'].items());st=time.perf_counter();emb=Embedder();params=load(artifact);startup=(time.perf_counter()-st)*1000
    arms=['ridge8','ridge16','ridge24','mixed24','pool_unranked24','verified_top8','verified_top16','verified_top24','threshold_top24']
    agg={k:dict(matches=0,refs=0,proposals=0,weak_or_absent_refs=0,weak_or_absent_matches=0) for k in arms};times={'ridge24':[],'mixed24':[],'full_feature_rerank':[]};seen=set();n=0
    for stage in ['ridge-body-refine','ridge-transfer','ridge-verifier','thumbnail-ridges','lowres-board-scale','sparse-rail-cascade']:
      for r in json.loads((E/stage/'private/frozen-reference.json').read_text())['rows']:
       p=E.parents[1]/r['file'];assert sha(p)==r['sha256'] and r['sha256'] not in seen;seen.add(r['sha256'])
       if not r.get('board',True):continue
       refs=r['refs'];gt=[v['xyxy'] for v in refs];weak=[v['xyxy'] for v in refs if v.get('rail_class') in ('not_observed','dark_or_weak')]
       with Image.open(p) as im:
         rgb=im.convert('RGB');assert rgb.size==(640,360) and all(hashlib.sha256(rgb.crop(v['xyxy']).tobytes()).hexdigest()==v['crop_sha256'] for v in refs)
       r24=candidates(rgb,'ridge24','board_verified');mix=candidates(rgb,'mixed24','board_verified');fp=pool(rgb);rv=rank(rgb,emb,params,'board_verified');tf=[v for v in rv if v['verifier_rank_score']>=params[2]]
       paths=dict(ridge8=r24[:8],ridge16=r24[:16],ridge24=r24,mixed24=mix,pool_unranked24=fp[:24],verified_top8=rv[:8],verified_top16=rv[:16],verified_top24=rv[:24],threshold_top24=tf[:24])
       for k,q in paths.items():
          a=agg[k];bb=[v['bbox_xyxy_px'] for v in q];a['proposals']+=len(bb);a['refs']+=len(gt);a['matches']+=len(match(bb,gt));a['weak_or_absent_refs']+=len(weak);a['weak_or_absent_matches']+=len(match(bb,weak))
       # Direct complete local file/hash/decode→proposal and optional feature rank→JSON, one extra warm call/source.
       for k in list(times)[::1 if n%2 else -1]:
          t=time.perf_counter();raw=p.read_bytes();dig=hashlib.sha256(raw).hexdigest();assert dig==r['sha256']
          import io
          with Image.open(io.BytesIO(raw)) as im:qq=rank(im,emb,params,'board_verified') if k=='full_feature_rerank' else candidates(im,k,'board_verified');encoded=json.dumps(qq,allow_nan=False)
          times[k].append((time.perf_counter()-t)*1000)
          assert qq==(rv if k=='full_feature_rerank' else r24 if k=='ridge24' else mix)
       n+=1
    neg=[];cases=[r for r in json.loads((E/'carousel-phase-evidence/private/frozen-phase.json').read_text())['rows'] if r['screen']=='rejected_non_game_or_ending']
    for r in cases:
       p=E.parent/'modern-global-acquisition/private'/r['file'];assert sha(p)==r['sha256']
       with Image.open(p) as im:
          rgb=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR);z=rank(rgb,emb,params,'board_verified');sel=[v for v in z if v['verifier_rank_score']>=params[2]]
          assert not rank(rgb,emb,params,'unknown');neg.append(len(sel[:24]))
    for a in agg.values():a.update(missed=a['refs']-a['matches'],unmatched=a['proposals']-a['matches'])
    return dict(scope='Frozen linear verifier trained solely on original generated crop examples. Same old 30 actual 640 diagnostic frames (not independent prospective); local candidate pool ridge24+silhouette24 fixed dedup IoU .65 then synthetic-trained raw margin. Top-k budgets and synthetic-calibrated threshold separately; partial reference IoU>=.5 not actual precision. 16 old rejected non-game/result controls intentionally forced, derived640. Unknown scene abstains. One warmed full file/hash/decode/geometry+optional feature rank+JSON call per old source. No new held data, no identity/owner/canonical state.',frames=n,results=agg,discard_wrong_scene=dict(frames=len(neg),forced_threshold_proposals=sum(neg),frames_with_candidate=sum(v>0 for v in neg),unknown_scene_proposals=0),startup_ms=round(startup,1),timing_p50_p95_ms={k:[round(float(z),1) for z in np.percentile(v,[50,95])] for k,v in times.items()})
if __name__=='__main__':print(json.dumps(go(),indent=2))
