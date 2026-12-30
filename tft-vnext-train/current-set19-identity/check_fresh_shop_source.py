"""Pre-registered out-of-publisher reproduction of the frozen shop cascade."""
import argparse,collections,json,time
from PIL import Image
from pathlib import Path
from shop_evidence_cascade import ROOT,ACQ,ReferenceMatcher,LineOCR,observe,normalize,sha,pct
def run():
 p=ROOT/'private/fanstanza-independent-frozen.json'; fr=json.loads(p.read_text())
 cat=json.loads((ROOT/'catalog.json').read_text()); matcher=ReferenceMatcher(cat,ROOT/'private')
 names=collections.defaultdict(set)
 for r in cat['rows']:names[normalize(r['display_name_en_US'])].add(r['canonical_id'])
 th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold'];engine=LineOCR();out=[]
 try:
  for s in fr['rows']:
   f=ACQ/'private/new-source-dec30-unit'/s['file'];assert sha(f.read_bytes())==s['source_hash']
   im=Image.open(f).convert('RGB');a,n=im.crop(s['art']),im.crop(s['name_roi']);assert sha(a.tobytes())==s['artsha'] and sha(n.tobytes())==s['namesha']
   pred=observe(a,n,matcher,th,engine,names)
   truth=None if s['printed'] is None else next(iter(names[normalize(s['printed'])]))
   out.append((pred,truth))
 finally:engine.close()
 agg={'new_publisher_groups':1,'provenance':'Author-published Nov15 Set19 pre-release; 2 static displayed screenshots, same likely controlled/PBE source; no exact build, not current 19.2 competitive footage. Diagnostic only. No source media or predictions exported.','freeze_sha256':sha(p.read_bytes()),'frames':2,'known':sum(t is not None for _,t in out),'visible_empties':sum(t is None for _,t in out),'ocr_calls':sum(r['ocr'] is not None for r,_ in out)}
 for mode in ('art','fused'):
  tag='art_ms' if mode=='art' else 'full_ms'
  agg[mode]={'correct':sum(t is not None and r[mode]==t for r,t in out),'wrong_named':sum(t is not None and r[mode] not in (None,t) for r,t in out),'empty_false_pos':sum(t is None and r[mode] is not None for r,t in out),'known_unassigned':sum(t is not None and r[mode] is None for r,t in out),'warm_roi_p95_ms':pct([r[tag] for r,_ in out],95)}
 return agg
if __name__=='__main__':
 out=run();print(json.dumps(out,indent=2));p=argparse.ArgumentParser();p.add_argument('--aggregate',type=Path);a=p.parse_args()
 if a.aggregate:
  with a.aggregate.open('x')as f:json.dump(out,f,indent=2)
