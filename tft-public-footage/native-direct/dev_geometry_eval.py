"""Development geometry validation only on current staged and live-dev sources; no numeric truth."""
import json,hashlib,collections,time
from pathlib import Path
from PIL import Image
import numpy as np
from geometry import panel_candidates,candidate_boxes
P=Path(__file__).resolve().parent;W=P.parent.parent;D=W/'tft-vnext-train/modern-hud-qa/private';SRC=W/'tft-vnext-train/modern-global-acquisition/private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iou(a,b):
 if a is None or b is None:return 0.
 i=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return i/max(1,(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i)
def cov(a,b):
 if a is None or b is None:return 0.
 i=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]));return i/max(1,(b[2]-b[0])*(b[3]-b[1]))
def main():
 p=json.loads((P/'private/direct-profile.json').read_text());g=json.loads((P/'private/panel-policy.json').read_text());allout={}
 for key,file in [('live_dev','highres-dev-geometry-only.json'),('official_staged','official-geometry-only.json')]:
  x=json.loads((D/file).read_text())['rows'];names=sorted({r['local_name'] for r in x});summary=collections.defaultdict(collections.Counter);times=[];private=[]
  for name in names:
   rr=[r for r in x if r['local_name']==name];d=rr[0]['source_sha256'];q=SRC/name
   if not q.exists():q=next(z for z in (W/'tft-vnext-train').glob('**/'+name) if z.is_file() and sha(z)==d)
   assert sha(q)==d;im=Image.open(q).convert('RGB');assert im.size==(1280,720);st=time.perf_counter();panel=panel_candidates(im)[0];eligible=panel['score']>=g['score_threshold'] and panel['rail_dark']>=g['rail_dark_threshold'] and panel['divider_mean']>=g['divider_mean_threshold'];expected=any(r['field']!='phase.round_raw' and r['tight_roi_xyxy'] is not None for r in rr);a=summary['shop_panel'];a['frames']+=1;a['visible_economy_proxy']+=expected;a['eligible']+=eligible;a['visible_eligible']+=expected and eligible;a['hidden_eligible']+=not expected and eligible;drow={'name':name,'source_sha256':d,'panel':panel,'panel_eligible':eligible,'fields':{}}
   for r in rr:
    field=r['field'];props=candidate_boxes(im,field,p['glyph_hypotheses'][field]);truth=r['tight_roi_xyxy'];z=summary[field];z['targets']+=1;z['visible']+=truth is not None;z['hidden']+=truth is None;z['any_proposals']+=bool(props)
    if truth is not None:
     scores=[iou(q['roi'],truth) for q in props];z['top1_iou_ge05']+=bool(scores and scores[0]>=.5);z['top3_iou_ge05']+=bool(scores and max(scores[:3])>=.5);z['top5_iou_ge05']+=bool(scores and max(scores)>=.5);z['top1_truth_coverage_ge075']+=bool(props and cov(props[0]['roi'],truth)>=.75)
    drow['fields'][field]=props
   times.append((time.perf_counter()-st)*1000);private.append(drow)
  (P/'private'/f'{key}-geometry-proposals.json').write_text(json.dumps(private,indent=2)+'\n');allout[key]={'counts':{k:dict(a) for k,a in summary.items()},'geometry_only_latency_ms':{'p50':float(np.percentile(times,50)),'p95':float(np.percentile(times,95)),'n':len(times)}}
 (P/'dev-geometry-aggregate.json').write_text(json.dumps({'scope':'development/staged source groups only, geometry validation not independent, no numeric labels read, no source pixels trained; manual readback visibility proxy is not complete scene truth','profile_sha256':sha(P/'private/direct-profile.json'),'panel_policy_sha256':sha(P/'private/panel-policy.json'),'groups':allout},indent=2)+'\n');print(json.dumps(allout,indent=2))
if __name__=='__main__':main()
