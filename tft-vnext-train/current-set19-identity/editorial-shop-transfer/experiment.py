"""One-pass, source-bound offline shop diagnostic. No scene or prediction rows exported."""
import argparse, collections, hashlib, io, json, statistics, sys, time
from pathlib import Path
from PIL import Image, __version__ as pillow_version
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
H=lambda b:hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def pin(p,h):
 if H(p.read_bytes())!=h:raise ValueError('input pin mismatch: '+p.name)
def center_inside(box,reference,scale=1.):
 if box is None:return False
 l,t,r,b=reference;cx=(box[0]+box[2])*.5*scale;cy=(box[1]+box[3])*.5*scale
 return l<=cx<r and t<=cy<b
def oracle_box(card,offset,size):
 x,y,r,b=card;w,h=size
 b0=tuple(round(v*.8)+u for v,u in zip(offset,(x,y,x,y)))
 return b0 if 0<=x<=b0[0]<b0[2]<=r<=w and 0<=y<=b0[1]<b0[3]<=b<=h else None
def score(rows):
 cnt=collections.Counter();groups=collections.defaultdict(collections.Counter)
 for status,truth,price,p,art_ok,pr_ok in rows:
  c=groups[status];c['slots']+=1
  for k,y,inside in [('name',truth,art_ok),('price',price,pr_ok)]:
   value=p.get(k)
   if y is None:
    c[k+'_unscorable']+=1
    if value is not None:c[k+'_emitted_unscorable']+=1
   else:
    c[k+'_opportunities']+=1; cnt[k+'_opportunities']+=1
    cat='withheld' if value is None else 'exact' if y==value else 'wrong'
    c[k+'_'+cat]+=1;cnt[k+'_'+cat]+=1
    if cat=='exact' and inside:cnt[k+'_grounded_exact']+=1
  if truth is not None and price is not None:
   cnt['pair_opportunities']+=1
   if p.get('name')==truth and p.get('price')==price:
    cnt['pair_exact']+=1
    if art_ok and pr_ok:cnt['pair_grounded_exact']+=1
 keys=[k+'_'+v for k in ('name','price') for v in ('opportunities','exact','wrong','withheld','grounded_exact')]+['pair_opportunities','pair_exact','pair_grounded_exact']
 return {'totals':{k:cnt[k] for k in keys},'by_review_status':{k:dict(v) for k,v in sorted(groups.items())}}
def run(acq):
 from shop_source_evidence import NativeShopRouter
 from shop_evidence_cascade import normalize
 if pillow_version!='13.0.0':raise ValueError('wrong Pillow transform version')
 locks={'PROTOCOL.md':'812460e0561496b17947ddccf0f01f99a30edff78c62ac1484741286088db3f3','ORACLE-PROTOCOL.md':'176943f8499e62237fef47a1f50f83a806a91bd7dc8fd415b0e01348cab92023','../SHOP-SOURCE-PROSPECTIVE-FREEZE.json':'ca7f74396b46f1505596e717763f4c8280afbe65bd19fb9c09dad7748a011fdc','../lowres_price_multiview.py':'7c04d58cbc803ee69acce948b30717080afbfebf022f6188a0a0e9126e455699','../small_raster_transfer.py':'05a85b113c3f9d287df37dcb06660aee507df1ad16f6bc60f1bf64d658b8426e'}
 for n,h in locks.items():pin(HERE/n,h)
 for n,h in read(ROOT/'SHOP-SOURCE-PROSPECTIVE-FREEZE.json')['hashes'].items():pin(ROOT/n,h)
 files={'manifest':'081ecb0d13a776409b6fde0486f09b32e8f9556c73173ef015e222475cce7af8','blind-manual-v1':'fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988','transform-visibility-v1':'7af78552273e99a0c3ca02d92a20841544ede7a5c2ff9fd5fe607bfe06274137'}
 def frozen(n):
  p=acq/('PRIVATE-editorial-dec31-'+n+'.json');pin(p,files[n]);return read(p)
 sources=frozen('manifest')['new_sources'];labels=frozen('blind-manual-v1');transforms={r['source_sha256']:r['transformed_rgb_sha256'] for r in frozen('transform-visibility-v1')['frames']}
 assert labels['label_and_roi_sha256']=='1531ee27d1880ef051b1cbdd5a2af86159c309a4728654ba9879483e1003be25'
 gt={f['sha256']:f for f in labels['frames']}
 assert len(sources)==len(gt)==len(transforms)==4
 assert all(not v[k] for v in sources for k in ('training_allowed','qualifying_evaluation_allowed','redistribution_allowed'))
 engine=NativeShopRouter();runs=collections.defaultdict(list);st=collections.defaultdict(collections.Counter);ts=collections.defaultdict(list)
 groups=set();unmapped=0;oracle_declines=collections.Counter();layout_visible=collections.Counter()
 try:
  for i,f in enumerate(sources):
   base=(acq/'private').resolve();p=(base/f['file']).resolve();assert p.is_relative_to(base)
   raw=p.read_bytes();d=H(raw);assert d==f['content_sha256'] and d in gt and d in transforms
   rows=gt[d]['shop_slots'];assert [r['slot'] for r in rows]==[1,2,3,4,5];groups.add(gt[d]['source_group'])
   t=time.perf_counter();native=engine.run(p,d,group_key='editorial',locator='local',all_prices=True);ts['source_native_adapter'].append((time.perf_counter()-t)*1000)
   assert native['layout_status']=='unsupported_native_size' and all(not s['geometry'] and s['price_candidate'] is None and s['identity_candidate'] is None for s in native['slots']);st['native'][native['layout_status']]+=1
   t=time.perf_counter();im=Image.open(io.BytesIO(raw)).convert('RGB');assert im.size==(1024,576);sm=im.resize((640,360),Image.Resampling.LANCZOS)
   v=engine.low.frame(sm,all_prices=True);ts['resized_decode_resize_engine'].append((time.perf_counter()-t)*1000);ts['resized_initialized_engine'].append(v['total_ms']);assert H(sm.tobytes())==transforms[d]
   st['resized'][v['geometry']['status']]+=1
   if v['geometry']['status']=='localized_profile_candidate':layout_visible['has_visible_shop' if any(r['status']!='hidden' for r in rows) else 'hidden']+=1
   preds={s['slot']:s for s in v['slots']};geom={s['slot']:s for s in v['geometry']['slots']}
   # Assisted predictor receives only pixels + the five frozen card rectangles, no label/visibility.
   oracle={};t=time.perf_counter()
   for j,card in enumerate([r['roi_xyxy'] for r in rows]):
    art=oracle_box(card,(2,1,126,73),im.size);pr=oracle_box(card,(116,78,128,96),im.size)
    oracle_declines['art']+=int(art is None);oracle_declines['price']+=int(pr is None)
    oracle[j]=({'name':engine.auto.matcher.predict(im.crop(art),engine.auto.th)['canonical_id'] if art else None,'price':engine.auto.ocr.price(im.crop(pr)) if pr else None},art,pr)
   ts['reviewed_card_initialized_engine'].append((time.perf_counter()-t)*1000)
   for j,q in enumerate(rows):
    aliases=engine.auto.names['en_US',normalize(q['name'])] if q['name'] else None;truth=next(iter(aliases)) if aliases and len(aliases)==1 else None;unmapped+=int(q['name'] is not None and truth is None)
    common=(q['status'],truth,q['price']);card=q['roi_xyxy'];runs['native_default'].append((*common,{},False,False))
    g=geom.get(j,{});s=preds.get(j,{});a=center_inside(g.get('art'),card,1.6);b=center_inside(g.get('price'),card,1.6)
    for mode,key in [('resized_fused','fused'),('resized_art_upper','art_upper')]:
     runs[mode].append((*common,{'name':s.get(key),'price':s.get('price')},a,b))
    x,art,pr=oracle[j];runs['reviewed_card_single_art_and_price'].append((*common,x,center_inside(art,card),center_inside(pr,card)))
 finally:engine.close()
 assert len(groups)==1
 return {'sample':{'stills':4,'source_families':1,'slots':20,'reference':'19.2 / Data Dragon 16.24.1; exact capture build unknown','manual_original_labels':'one independent reviewer, fixed before model; same source family as prior development','printed_names_unmapped':unmapped},'metrics':{k:score(r) for k,r in runs.items()},'layout':{k:dict(x) for k,x in st.items()},'resized_layout_accepted_types':dict(layout_visible),'oracle_regions_rejected_outside_card':dict(oracle_declines),'timing_ms_four_frames':{k:{'median':round(statistics.median(v),3),'max':round(max(v),3)} for k,v in ts.items()},'private_input_pins':files,'trusted_claims':0,'qualification':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('acquisition',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise SystemExit('refusing to overwrite one-pass result')
 result=run(a.acquisition)
 with a.out.open('x') as s:json.dump(result,s,indent=2,sort_keys=True);s.write('\n')
 print(json.dumps({m:d['totals'] for m,d in result['metrics'].items()}))
