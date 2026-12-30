"""Prospective literal-name / portrait agreement diagnostic on frozen panels."""
import argparse,json,time,collections
from pathlib import Path
from PIL import Image
from selected_panel_literal_candidate import PanelLiteral
from shop_evidence_cascade import ROOT,sha,pct,normalize
def run(manifest,base):
 assert sha((ROOT/'selected_panel_literal_candidate.py').read_bytes())=='47d923b1aaceac002beb1f5aae673d3984ad10fa2368dc3bb52122050aa07980'
 assert sha((ROOT/'SELECTED-PANEL-LITERAL-FREEZE.json').read_bytes())=='a9264a7cfd38a1f4a6b6afa0f2d4d828b94d6c4b20084bdc6f1064f82c35f6be'
 m=PanelLiteral();rows=[];groups=set();seen=set();times=[]
 try:
  for s in json.loads(manifest.read_text())['rows']:
   p=(base/s['file']).resolve();assert base.resolve() in p.parents
   h=sha(p.read_bytes());assert h==s['source_sha256'] and h not in seen;seen.add(h);groups.add(s['group'])
   im=Image.open(p).convert('RGB');assert list(im.size)==s['native_size'];locale=s['locale']
   truth=s.get('reviewed_printed_name');state=s['panel_visibility'];assert state in ('visible_name','hidden_or_unclear','no_panel')
   if state=='visible_name':assert isinstance(truth,str) and truth.strip()
   else:assert truth is None
   canonical_matches={i for i,ls in m.alias.items() if locale.replace('-','_') in ls and truth is not None and normalize(ls[locale.replace('-','_')])==normalize(truth)}
   target=next(iter(canonical_matches)) if len(canonical_matches)==1 else None
   t=time.perf_counter_ns();o=m.candidate(im,h,s.get('reviewed_panel'),locale);times.append((time.perf_counter_ns()-t)/1e6)
   assert o['canonical_identity'] is None and o['body_association'] is None
   rows.append((state,truth,target,len(canonical_matches),o['literal_text_candidate'],o['portrait_art_candidate'],o['corroborated_reference_candidate']))
 finally:m.close()
 o={'source_manifest_sha256':sha(manifest.read_bytes()),'source_stills':len(rows),'source_groups':len(groups),'visible_names':sum(r[1] is not None for r in rows),'exact_unique_alias_labels':sum(r[2] is not None for r in rows),'ambiguous_name_labels':sum(r[3]>1 for r in rows),'unmapped_visible_name_labels':sum(r[1] is not None and r[3]==0 for r in rows),'literal_exact':sum(r[1] is not None and r[4] is not None and normalize(r[1])==normalize(r[4]) for r in rows),'literal_wrong':sum(r[1] is not None and r[4] is not None and normalize(r[1])!=normalize(r[4]) for r in rows),'literal_withheld_known':sum(r[1] is not None and r[4] is None for r in rows),'portrait_correct_unique_candidate':sum(r[2] is not None and r[2]==r[5] for r in rows),'portrait_wrong_unique_candidate':sum(r[2] is not None and r[5] not in (None,r[2]) for r in rows),'corroborated_correct_unique_candidate':sum(r[2] is not None and r[2]==r[6] for r in rows),'corroborated_wrong_unique_candidate':sum(r[2] is not None and r[6] not in (None,r[2]) for r in rows),'corroborated_withheld_unique':sum(r[2] is not None and r[6] is None for r in rows),'ambiguous_or_unknown_corroborated':sum(r[2] is None and r[6] is not None for r in rows),'explicit_no_panel_literal_false':sum(r[0]=='no_panel' and r[4] is not None for r in rows),'hidden_or_unclear_literal_candidates':sum(r[0]=='hidden_or_unclear' and r[4] is not None for r in rows),'warm_candidate_p95_ms':pct(times,95),'trusted_identity_assignments':0,'scope':'Exact-source manually reviewed panel existence/outer geometry, frozen source-native profile and locale. Literal label and exact unique reference alias scored separately; multiple variants not treated as unique identity. Explicit no-panel control is manual-gated, not automatic localization. Machine candidate only, no canonical identity or body relation, no truth in OCR/art predictor. No per-source rows exported.'}
 return o
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();o=run(a.manifest,a.base);print(json.dumps(o,indent=2))
 with a.aggregate.open('x')as f:json.dump(o,f,indent=2)
