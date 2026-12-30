"""Post-game source-local evidence fusion; trait context is reviewed, not OCR."""
import json, hashlib, time
from collections import defaultdict
from pathlib import Path
from PIL import Image
from shop_evidence_cascade import normalize,sha,pct,ReferenceMatcher,ROOT,ACQ
class TraitIndex:
 def __init__(self,root=ROOT):
  self.rows=json.loads((root/'TRAIT-CATALOG.json').read_text())['rows']
  ids={r['official_trait_id']:r for r in self.rows}
  self.names=defaultdict(set)
  for row in self.rows:self.names['en_US',normalize(row['display_name_en_US'])].add(row['trait_key'])
  p=root/'private/official-traits-ko_KR-16.24.1.json'
  assert sha(p.read_bytes())=='3471810607a699273a1c7b6abc7b0572ab207a7b84075ffb064f2c6dfd5b355a'
  for r in json.loads(p.read_text())['data'].values():
   if r['id'] in ids:self.names['ko_KR',normalize(r['name'])].add(ids[r['id']]['trait_key'])
  self.traits={r['trait_key']:r for r in self.rows}
  self.prices={x['canonical_id']:x['actual_price'] for x in json.loads((root/'3D-REFERENCE-CATALOG.json').read_text())['rows']}
 def candidates(self,locale,context,source_hash,card_art_sha256):
  if not isinstance(context,dict) or context.get('source_sha256')!=source_hash or context.get('card_art_sha256')!=card_art_sha256 or context.get('same_card_association_verified') is not True or context.get('verified') is not True or not context.get('trait_evidence_id') or not context.get('cost_evidence_id'):return set()
  raw=context.get('printed_traits');cost=context.get('printed_cost')
  if not isinstance(raw,list) or len(raw)!=2 or type(cost) is not int or not 1<=cost<=7:return set()
  ks=[]
  for r in raw:
   if not isinstance(r,str):return set()
   keys=self.names[locale,normalize(r)]
   if len(keys)!=1:return set()
   k=next(iter(keys))
   if self.traits[k]['context_variable_or_progression']:return set()
   ks.append(k)
  if len(set(ks))!=2:return set()
  return {i for i in set(self.traits[ks[0]]['canonically_associated_ids'])&set(self.traits[ks[1]]['canonically_associated_ids']) if self.prices.get(i)==cost}
def fuse(art_prediction,compatible):
 base=art_prediction['canonical_id'];top=art_prediction['ranked'][0][0]
 return (base,'art') if base else (top,'trait_cost_art_agreement') if compatible=={top} else (None,'unknown')
def evaluate():
 freeze=ROOT/'private/trait-shop-review-frozen.json';assert sha(freeze.read_bytes())=='857bc3d7908752187188b581b0fedd1f45e9d7aa210212ecf3b60159ecfbb0db'
 manifest=json.loads(freeze.read_text());index=TraitIndex()
 catalog=json.loads((ROOT/'catalog.json').read_text());names=defaultdict(set)
 aliases=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows']
 for i,locales in aliases.items():
  for l,n in locales.items():names[l,normalize(n)].add(i)
 matcher=ReferenceMatcher(catalog,ROOT/'private');th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 out=defaultdict(list)
 for s in manifest['rows']:
  p=ACQ/'private'/s['file'];assert sha(p.read_bytes())==s['source_sha256']
  im=Image.open(p).convert('RGB')
  for bb,h in [('art','artsha'),('nameroi','namesha'),('traitroi','traitsha'),('costroi','costsha')]:assert sha(im.crop(s[bb]).tobytes())==s[h]
  art=im.crop(s['art']);truth=None
  if s['printed_truth']:
   ti=names[s['locale'],normalize(s['printed_truth'])]
   assert len(ti)==1,(s['locale'],s['printed_truth'],ti)
   truth=next(iter(ti))
  c=s['context']|{'source_sha256':s['source_sha256'],'verified':True,'same_card_association_verified':True,'card_art_sha256':s['artsha'],'trait_evidence_id':s['traitsha'],'cost_evidence_id':s['costsha']}
  # Truth and name strip are not passed to the predictor.
  t=time.perf_counter_ns();p0=matcher.predict(art,th);ta=time.perf_counter_ns()
  comp=index.candidates(s['locale'],c,s['source_sha256'],s['artsha']) if p0['canonical_id'] is None else set()
  fused,kind=fuse(p0,comp);end=time.perf_counter_ns()
  out[s['group']].append((truth,p0['canonical_id'],fused,kind,len(comp),(ta-t)/1e6,(end-t)/1e6))
 report={}
 for group,rows in out.items():
  r={'named':sum(x[0] is not None for x in rows),'empty':sum(x[0] is None for x in rows),'context_rescues':sum(x[3]=='trait_cost_art_agreement' for x in rows),'context_calls':sum(x[1] is None for x in rows),'unique_context_candidates_when_called':sum(x[1] is None and x[4]==1 for x in rows)}
  for idx,k in [(1,'art'),(2,'fused')]:
   r[k]={'correct':sum(x[0] is not None and x[idx]==x[0] for x in rows),'wrong':sum(x[0] is not None and x[idx] not in (None,x[0]) for x in rows),'withheld_named':sum(x[0] is not None and x[idx] is None for x in rows),'empty_false_admissions':sum(x[0] is None and x[idx] is not None for x in rows),'warm_roi_p95_ms':pct([x[idx+4] for x in rows],95)}
  report[group]=r
 return {'source_stills':len(report),'source_groups_conservative':2,'source_group_note':'Two Korean stills may depict the same streamer/account; distinct video stills not independent verified matches. English 1, Korean 2. Capture build and match IDs unverified. Oracle-reviewed context computational time excludes human review. Shop identity only; not confirmed board/bench ownership or end-to-end trait recognition.','art_threshold':th,'frozen_labels_sha256':sha(freeze.read_bytes()),'results':report,'promotion':False}
if __name__=='__main__':
 out=evaluate();print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-TRAIT-SHOP-FUSION-BOUND-AGGREGATE.json').open('x') as f:json.dump(out,f,indent=2)
