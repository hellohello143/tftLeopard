"""Fresh creator-only comparison of frozen native 640 baseline and adaptation."""
import argparse,json
from pathlib import Path
from PIL import Image
from evaluate_auto_shop import AutoShop,ROOT,sha,normalize,pct
from small_raster_transfer import Transfer
def run(manifest,base,excluded):
 assert sha((ROOT/'SMALL-RASTER-TRANSFER-FREEZE.json').read_bytes())=='0750d3fc57d6d1a5772f05b372abe4067f0012ed3400f6487b15411784bb4b7f'
 assert sha((ROOT/'small_raster_transfer.py').read_bytes())=='05a85b113c3f9d287df37dcb06660aee507df1ad16f6bc60f1bf64d658b8426e'
 assert sha((ROOT/'lowres_price_multiview.py').read_bytes())=='7c04d58cbc803ee69acce948b30717080afbfebf022f6188a0a0e9126e455699'
 seen=set()
 for path in excluded:
  for s in json.loads(path.read_text())['rows']:seen.add(s['source_sha256'])
 m=AutoShop();new=Transfer(m);rows=[];frames=[];groups=set();unknown_names=0
 try:
  for s in json.loads(manifest.read_text())['rows']:
   p=(base/s['file']).resolve();assert base.resolve() in p.parents
   digest=sha(p.read_bytes());assert digest==s['source_sha256'] and digest not in seen;seen.add(digest)
   im=Image.open(p).convert('RGB');assert im.size==(640,360) and list(im.size)==s['native_size']
   assert sorted(q['slot'] for q in s['slots'])==list(range(5))
   groups.add(s['group'])
   a=m.frame(im);b=new.frame(im);frames.append((a['total_ms'],b['total_ms'],a['geometry']['status'],b['geometry']['status'],s['visibility']))
   predA={r['slot']:r for r in a['slots']};predB={r['slot']:r for r in b['slots']}
   for q in s['slots']:
    truth=None;n=q.get('printed_name');price=q.get('printed_price');vis=q['visibility']
    if n:
     ids=m.names[s.get('locale','en_US'),normalize(n)]
     if len(ids)==1:truth=next(iter(ids))
     else:unknown_names+=1
    rows.append((truth,price,vis,predA.get(q['slot'],{}),predB.get(q['slot'],{})))
 finally:m.close()
 def stat(idx,key,truthidx):
  return {'correct':sum(r[truthidx] is not None and r[idx].get(key)==r[truthidx] for r in rows),'wrong':sum(r[truthidx] is not None and r[idx].get(key) not in (None,r[truthidx]) for r in rows),'withheld':sum(r[truthidx] is not None and r[idx].get(key) is None for r in rows),'empty_false':sum(r[2]=='visible_empty' and r[idx].get(key) is not None for r in rows),'unscorable_nonempty_candidates':sum(r[truthidx] is None and r[2]!='visible_empty' and r[idx].get(key) is not None for r in rows)}
 return {'source_manifest_sha256':sha(manifest.read_bytes()),'exclusion_manifest_sha256s':[sha(p.read_bytes()) for p in excluded],'native_size':[640,360],'source_stills':len(frames),'conservative_source_groups':len(groups),'slot_opportunities':len(rows),'known_named':sum(r[0] is not None for r in rows),'known_price':sum(r[1] is not None for r in rows),'visible_empty':sum(r[2]=='visible_empty' for r in rows),'unknown_or_unmappable_name_nonempty':sum(r[0] is None and r[2]!='visible_empty' for r in rows),'unmapped_frozen_names':unknown_names,'baseline':{'art':stat(3,'art',0),'fused':stat(3,'fused',0),'price':stat(3,'price',1),'frame_p95_ms':pct([r[0] for r in frames],95),'layout_candidates':sum(r[2]=='localized_profile_candidate' for r in frames)},'adapted':{'art_upper':stat(4,'art_upper',0),'fused':stat(4,'fused',0),'price':stat(4,'price',1),'frame_p95_ms':pct([r[1] for r in frames],95),'layout_candidates':sum(r[3]=='localized_profile_candidate' for r in frames)},'scope':'Fresh native 640×360 source-held comparison, independently frozen manual printed truth; prior dev and prior native cohort frames excluded by SHA. Exact capture patch and match IDs may be unverified; no temporal accuracy. Frame warm time includes automatic crop geometry, all price views + art and optional icon rank, excludes loading/decode/init. Candidate agreement, not trusted identity or occupancy. No per-slot rows exported.','trusted_identity_assignments':0}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--exclude-manifest',type=Path,action='append',required=True);p.add_argument('--aggregate',type=Path,required=True);a=p.parse_args();out=run(a.manifest,a.base,a.exclude_manifest);print(json.dumps(out,indent=2))
 with a.aggregate.open('x') as f:json.dump(out,f,indent=2)
