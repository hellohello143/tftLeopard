"""Combine icon rank evidence with art and separately reviewed price; no promotion."""
import json,time,numpy as np
from collections import defaultdict
from PIL import Image
from trait_icon_diagnostic import descriptor,query
from trait_shop_fusion import TraitIndex,ROOT,ACQ,sha,normalize,pct,ReferenceMatcher
def main():
 index=TraitIndex();a=ROOT/'private/riot-trait-icons';rr=json.loads((a/'manifest.json').read_text());ids={r['official_trait_id']:r['trait_key'] for r in index.rows}
 bank=[];keys=[]
 for r in rr:
  p=a/r['file'];assert sha(p.read_bytes())==r['sha256'];v=descriptor(np.asarray(Image.open(p).convert('RGBA'),dtype=np.float32)[:,:,3]/255)
  if v is not None and r['official_id'] in ids:bank.append(v);keys.append(ids[r['official_id']])
 bank=np.stack(bank)
 cat=json.loads((ROOT/'catalog.json').read_text());matcher=ReferenceMatcher(cat,ROOT/'private')
 alias=json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'];names=defaultdict(set)
 for i,ls in alias.items():
  for l,n in ls.items():names[l,normalize(n)].add(i)
 src=[]
 for s in json.loads((ROOT/'private/trait-shop-review-frozen.json').read_text())['rows']:
  src.append((s['group'],ACQ/'private'/s['file'],s['source_sha256'],s['slot'],s['art'],s['artsha'],s['locale'],s['printed_truth'],s['context']['printed_cost']))
 em=json.loads((ROOT/'private/emily-trait-icon-frozen.json').read_text())
 for s in em['rows']:src.append(('emily',ROOT/em['file'],em['sha256'],s['slot'],s['art'],s['artsha'],'en_US',s['printed'][0] if s['printed'] else None,s['printed'][2] if s['printed'] else None))
 th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold'];rows=defaultdict(list)
 for group,path,h,slot,bb,artsha,l,truth,price in src:
  assert sha(path.read_bytes())==h
  im=Image.open(path).convert('RGB');art=im.crop(bb);assert sha(art.tobytes())==artsha
  start=time.perf_counter_ns();p=matcher.predict(art,th);t=time.perf_counter_ns();base=p['canonical_id'];proposal=base
  if base is None:
   inferred=[];x=[321,456,591,725,860][slot]
   for y in (665,682):
    v=query(im.crop((x+6,y-7,x+20,y+7)))
    if v is not None:inferred.append(keys[int(np.argmax(bank@v))])
   if len(set(inferred))==2 and type(price) is int and all(not index.traits[k]['context_variable_or_progression'] for k in inferred):
    k1,k2=inferred;possible={i for i in set(index.traits[k1]['canonically_associated_ids'])&set(index.traits[k2]['canonically_associated_ids']) if index.prices.get(i)==price}
    if possible=={p['ranked'][0][0]}:proposal=next(iter(possible))
  end=time.perf_counter_ns()
  y=None
  if truth:
   candidates=names[l,normalize(truth)];assert len(candidates)==1;y=next(iter(candidates))
  rows[group].append((y,base,proposal,(t-start)/1e6,(end-start)/1e6))
 report={}
 for g,v in rows.items():
  r={'named':sum(x[0] is not None for x in v),'empty':sum(x[0] is None for x in v)}
  for i,k in ((1,'art'),(2,'art_icon_and_reviewed_price')):
   r[k]={'correct_agreement':sum(x[0] is not None and x[0]==x[i] for x in v),'wrong':sum(x[0] is not None and x[i] not in (None,x[0]) for x in v),'withheld_named':sum(x[0] is not None and x[i] is None for x in v),'empty_false_agreement':sum(x[0] is None and x[i] is not None for x in v),'warm_roi_p95_ms':pct([x[i+2] for x in v],95)}
  report[g]=r
 out={'source_stills':4,'conservative_source_groups':3,'results':report,'scope':'Post-hoc composition on previously reviewed art/icon diagnostic corpus, no fresh holdout. Ranked icon evidence is uncalibrated, price separately manually reviewed, fixed manual card boxes. No accepted new identity or board ownership evidence; future genuinely separated source required. No manual trait strings used to predict.','trusted_new_identity_assignments':0}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-ICON-SHOP-FUSION-DIAGNOSTIC-AGGREGATE.json').open('x') as f:json.dump(out,f,indent=2)
if __name__=='__main__':main()
