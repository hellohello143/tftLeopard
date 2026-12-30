"""Prospective exact-source panel glyph-count diagnostic, no unit tier."""
import argparse,json,time
from pathlib import Path
from PIL import Image
from panel_star_pip_candidate import candidate_pips
from shop_evidence_cascade import ROOT,sha,pct
def main(manifest,base):
 assert sha((ROOT/'panel_star_pip_candidate.py').read_bytes())=='391e480ec7b5c8943cdf703a14710734ef0253e88a218a5799643a7ab0e600cb'
 assert sha((ROOT/'PANEL-STAR-PIP-FREEZE.json').read_bytes())=='4c024939506bfa8670dfc70dfbdf188fd570b8ad52a86e56a5c971fbad99ca89'
 rows=[];groups=set();times=[];seen=set()
 for s in json.loads(manifest.read_text())['rows']:
  p=(base/s['file']).resolve();assert base.resolve() in p.parents and sha(p.read_bytes())==s['source_sha256'] and s['source_sha256'] not in seen;seen.add(s['source_sha256']);groups.add(s['group'])
  im=Image.open(p).convert('RGB');assert list(im.size)==s['native_size']
  state=s['pip_visibility'];assert state in ('visible_positive','visible_blank','hidden_or_unclear')
  truth=s.get('reviewed_visible_pip_count')
  if state=='visible_positive':assert type(truth) is int and 1<=truth<=5
  else:assert truth is None
  # Only independently reviewed panel existence and full outer box go to detector.
  t=time.perf_counter_ns();r=candidate_pips(im,s['source_sha256'],s.get('reviewed_panel'));times.append((time.perf_counter_ns()-t)/1e6)
  assert not r['verified_count'] and r['unit_star_tier'] is None
  rows.append((state,truth,r['candidate_visible_pip_count']))
 return {'source_stills':len(rows),'source_groups':len(groups),'visible_positive':sum(s=='visible_positive' for s,_,_ in rows),'explicit_visible_blank':sum(s=='visible_blank' for s,_,_ in rows),'hidden_or_unclear':sum(s=='hidden_or_unclear' for s,_,_ in rows),'correct_positive_candidate_counts':sum(s=='visible_positive' and t==v for s,t,v in rows),'wrong_positive_candidates':sum(s=='visible_positive' and v not in (None,t) for s,t,v in rows),'withheld_positive':sum(s=='visible_positive' and v is None for s,t,v in rows),'blank_false_candidates':sum(s=='visible_blank' and v is not None for s,t,v in rows),'unscorable_hidden_candidates':sum(s=='hidden_or_unclear' and v is not None for s,t,v in rows),'warm_candidate_p95_ms':pct(times,95),'review_manifest_sha256':sha(manifest.read_bytes()),'trusted_counts':0,'scope':'Exact-source reviewed panel geometry and independent visible-glyph labels; no automatic panel detection. Positive glyph count candidate only, explicit blank not unit tier zero, hidden/unclear not negatives. No patch/identity/ownership, no trusted star count. No thresholds changed or per-row data exported.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();r=main(a.manifest,a.base);print(json.dumps(r,indent=2))
 with a.aggregate.open('x')as f:json.dump(r,f,indent=2)
