"""Freeze panel profile and exact doubled independently reviewed competitor geometry."""
from pathlib import Path
import json
from PIL import Image
from shop_evidence_cascade import ROOT,sha
from evaluate_janelle_ring_context import overlap
A=ROOT.parent/'modern-global-acquisition/private';F=A/'luna-twitch-named-upgrades'
pairs=json.loads((ROOT/'private/named-resolution-pairs-frozen.json').read_text())['rows']
comp=ROOT.parent/'entity-localization/fresh-board-review/private/janelle-native-competitor-review.json';assert sha(comp.read_bytes())=='a77611fbdd7418674e8dbe8bde48a8fa5dfec792fa21972be9f3807b71d8b658'
c={r['source_sha256']:r for r in json.loads(comp.read_text())['rows']}
out=[]
for s in pairs:
 lp=A/s['low_file'];hp=F/s['high_file'];assert sha(lp.read_bytes())==s['low_sha'] and sha(hp.read_bytes())==s['high_sha']
 lo=Image.open(lp).convert('RGB');hi=Image.open(hp).convert('RGB')
 lb=[560,68,640,115];hb=[v*2 for v in lb] # full standard detail panel portrait strip, same profile both resolutions
 r={k:s[k] for k in ('low_file','high_file','low_sha','high_sha','printed_name')}
 r.update(low_panel=lb,high_panel=hb,low_panel_hash=sha(lo.crop(lb).tobytes()),high_panel_hash=sha(hi.crop(hb).tobytes()))
 if s['low_sha'] in c:
  data=c[s['low_sha']]['candidates'];ordered=sorted(((overlap(b['bbox_xyxy_px'],s['low_roi']),b['id']) for b in data if b['visual_role']=='plausible_unit_body'),reverse=True)
  target=ordered[0][1] if ordered and ordered[0][0]>=.30 and (len(ordered)==1 or ordered[0][0]-ordered[1][0]>=.15) else None
  r['contextual_target_overlap_id']=target;r['high_competitors']=[]
  for b in data:
   assert sha(lo.crop(b['bbox_xyxy_px']).tobytes())==b['crop_rgb_sha256']
   box=[2*v for v in b['bbox_xyxy_px']];pt=[2*v for v in b['point_xy_px']]
   r['high_competitors'].append({'observation_id':b['id'],'source_sha256':s['high_sha'],'bbox_xyxy_px':box,'point_xy_px':pt,'crop_hash':sha(hi.crop(box).tobytes())})
 out.append(r)
with (ROOT/'private/named-panel-ring-resolution-frozen.json').open('x') as f:json.dump({'scope':'Same-source standard full detail-panel artwork strip, exact doubled coordinates. Two Janelle competitor sets exactly doubled from independent previous reviewed native boxes and estimated contacts; no movement/reselection. Contextual target overlap inherited before inference. Kurumx no independently reviewed competitor set so panel only. No new scenes/accuracy independence, exact patch unverified.','rows':out},f,indent=2)
