"""Wave3 static source diagnostic, independent receipt and one fixed inference route."""
import argparse,collections,hashlib,io,json,statistics,sys,time
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from shop_source_evidence import NativeShopRouter
from shop_evidence_cascade import normalize,LineOCR
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
 if sha(p.read_bytes())!=h:raise ValueError('source/dependency pin mismatch '+p.name)
def read(p):return json.loads(p.read_text())
EXPECTED={'2e98e6661e669ea44799aa369a53a091769ed14628797b82b4030cdf5261fac4','7dd8d6ac32ef346aed054dae1a2fa7248b23c9a0a3074e924041d5bc8b9ee24c','a796a79fb8234ee5eb31c7353e814f9959b56414307c8d54b363bfd9190d1ede'}
def valid_box(box,im):
 return isinstance(box,(list,tuple)) and len(box)==4 and all(type(v) is int for v in box) and 0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height
def inside(p,ref):
 if p is None or ref is None:return False
 x=(p[0]+p[2])/2;y=(p[1]+p[3])/2
 return ref[0]<=x<ref[2] and ref[1]<=y<ref[3]
def iou(a,b):
 n=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
 return n/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-n)
def observe(c,field,truth,candidate,ground,unsupported):
 if truth is None:
  c[field+'_unscorable']+=1;c[field+'_unscorable_candidates']+=int(candidate is not None);return
 c[field+'_known']+=1
 reason='unsupported' if unsupported else 'withheld' if candidate is None else 'exact' if candidate==truth else 'wrong'
 c[field+'_'+reason]+=1
 if reason=='exact':c[field+'_grounded_exact']+=int(ground)
def exact_alias(names,locale,text):
 ids=names[locale,normalize(text)]
 return next(iter(ids)) if len(ids)==1 else None
def run(acq,receipt,receipt_sha):
 pin(HERE/'PLAN.md','141fcfb656c3f1e1cbe2d7447a7024e75a86e204a67d8e208e7973fd2df42b74')
 src=acq/'PRIVATE-youtube-wave3-own-shop-review.json';pin(src,'2b7a4953072f97b6107fda6e43190612e036084e823204940d5e8f922eb56e45')
 f=HERE.parent/'SHOP-SOURCE-PROSPECTIVE-FREEZE.json';pin(f,'ca7f74396b46f1505596e717763f4c8280afbe65bd19fb9c09dad7748a011fdc')
 for n,h in read(f)['hashes'].items():pin(HERE.parent/n,h)
 assert receipt_sha=='37f5ace41a29a0e22d5f6f1dbdaf288b6c5c1ca92d3a3449295fa5bd043c83ce'
 pin(receipt,receipt_sha);review=read(receipt);frames=review['frames'];assert review['model_outputs_consulted'] is False
 assert len(frames)==3 and {s['source_sha256'] for s in frames}==EXPECTED
 source={r['sha256']:r for r in read(src)}
 router=NativeShopRouter();ocr=LineOCR();counts=collections.defaultdict(collections.Counter);literal=collections.Counter();times=[];warm=[];layouts=collections.Counter();groups=set()
 try:
  for fr in frames:
   h=fr['source_sha256'];r=source[h];base=(acq/'private').resolve();path=(base/r['local_name']).resolve();assert path.is_relative_to(base)
   raw=path.read_bytes();assert sha(raw)==h and r['verified'] and r['dimensions']==fr['dimensions']==[1280,720]
   im=Image.open(io.BytesIO(raw)).convert('RGB');assert im.size==(1280,720)
   assert sha(im.tobytes())==fr['source_rgb_sha256']
   groups.add(r['creator_or_uploader'])
   vp=fr['reviewed_viewport_xyxy'];supported=vp==[0,0,1280,720] and fr['layout_supported_for_full_viewport'] is True
   if vp is not None:assert valid_box(vp,im)
   t=time.perf_counter_ns();pred=router.run(path,h,group_key='local-static-review',locator='approved-private',all_prices=True,viewport=vp,layout_hint='auto' if supported else 'unsupported_windowed');times.append((time.perf_counter_ns()-t)/1e6)
   assert pred['capture_patch'] is None and pred['ownership'] is None and pred['shop_visibility']=='unknown'
   if pred['warm_compute_ms'] is not None:warm.append(pred['warm_compute_ms'])
   unsupported=pred['layout_status'].startswith('unsupported');layouts[pred['layout_status']]+=1;preds={q['slot']:q for q in pred['slots']}
   rows=fr['slots'];presence=fr['shop_presence'];c=counts[presence];c['stills']+=1;c['layout_candidates']+=int(pred['layout_status']=='localized_profile_candidate')
   assert len({q['slot_index'] for q in rows if q['slot_index'] is not None})==sum(q['slot_index'] is not None for q in rows)
   for s in rows:
    boxes={}
    for k in ('card','name','price'):
     b=s[k+'_roi'];boxes[k]=b
     if b is not None:assert valid_box(b,im) and sha(im.crop(b).tobytes())==s[k+'_pixel_sha256']
     else:assert s[k+'_pixel_sha256'] is None
    idx=s['slot_index'];status=s['status'];by=counts['slot_status:'+status];by['slots']+=1
    name=s['printed_name'];price=s['printed_price'];literal_locale=s['locale']
    # The reviewer directly read English printed labels on mixed UI; use the English alias namespace only for that literal, never infer the client locale.
    locale='en_US' if literal_locale in ('en_US_printed_labels_mixed_ui_locale_unverified','en_US_printed_labels_locale_unverified') else literal_locale
    truth=exact_alias(router.auto.names,locale,name) if name is not None and locale else None
    by['literal_locale:'+literal_locale]+=int(name is not None)
    if name is not None and truth is None:by['literal_name_unmapped']+=1
    if idx is None:
     by['unindexed_name_literals']+=int(name is not None);by['unindexed_price_literals']+=int(price is not None)
     continue
    assert type(idx) is int and 1<=idx<=5
    a=preds[idx-1];assert a['canonical_id'] is None and a['occupancy']=='unknown'
    g=a['geometry'];identity=a['identity_candidate'];cost=a['price_candidate'];card=boxes['card']
    if card is not None:
     by['card_boxes']+=1
     if g:
      by['card_boxes_proposed']+=1;by['whole_slot_envelope_iou_ge_0_5']+=int(iou(g['slot']['bbox_xyxy_px'],card)>=.5)
    name_box=g['art']['bbox_xyxy_px'] if g else None;price_box=g['price_region']['bbox_xyxy_px'] if g else None
    observe(by,'identity',truth,identity,inside(name_box,card),unsupported);observe(by,'price',price,cost,inside(price_box,card),unsupported)
    if status=='visible_empty':by['empty_identity_candidates']+=int(identity is not None);by['empty_price_candidates']+=int(cost is not None)
    # Separate assisted literal OCR no prediction feedback, only bounded exact printed name.
    if name is not None and boxes['name'] is not None and locale!='en_US':
     literal['unsupported_non_english_bounded_literal']+=1
    if name is not None and boxes['name'] is not None and locale=='en_US':
     txt=ocr.read(im.crop(boxes['name']));literal['literal_name_opportunities']+=1
     literal['literal_exact_normalized']+=int(normalize(txt)==normalize(name))
     if truth is None:literal['catalog_unmapped_truth']+=1
     else:
      predid=exact_alias(router.auto.names,locale,txt)
      literal['canonical_exact']+=int(predid==truth);literal['canonical_withheld']+=int(predid is None);literal['canonical_wrong']+=int(predid is not None and predid!=truth)
   if presence=='verified_not_visible':
    c['no_shop_layout_proposals']+=int(pred['layout_status']=='localized_profile_candidate')
    c['no_shop_identity_candidates']+=sum(v['identity_candidate'] is not None for v in preds.values());c['no_shop_price_candidates']+=sum(v['price_candidate'] is not None for v in preds.values())
 finally:router.close();ocr.close()
 return {'scope':'Three previously retained recent-listing static previews, separate uploader labels, source capture date/build/native unknown. Single fixed source-bound name/price route with measured displayed content review; no current-live qualification or training. Crop OCR separate assisted. Whole-slot envelope geometry vs manual visible card face box imperfect. Unknown/hidden/partial unscorable, unsupported counted against known truth. No source rows, text, pixels or candidate identities exported.','frames':3,'creator_group_labels':len(groups),'displayed_raster':[1280,720],'review_sha256':receipt_sha,'layouts':dict(layouts),'by_review':{k:dict(v) for k,v in counts.items()},'assisted_literal_name_reader':dict(literal),'timing_ms_three_calls':{'source_adapter_median':statistics.median(times),'source_adapter_max':max(times),'engine_call_count':len(warm),'engine_median':statistics.median(warm) if warm else None},'trusted_claims':0,'qualification':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('acq',type=Path);p.add_argument('review',type=Path);p.add_argument('review_sha');p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise SystemExit('no overwrite')
 d=run(a.acq,a.review,a.review_sha)
 with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
 print(json.dumps(d,indent=2))
