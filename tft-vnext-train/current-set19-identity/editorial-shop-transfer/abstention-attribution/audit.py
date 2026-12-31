"""Trace-only fixed replay of previous assisted shop branch; aggregate-only."""
import argparse,collections,io,json,re,sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent.parent)]
from experiment import H,pin,read,oracle_box,center_inside,score
def art_reasons(p,truth,threshold,available):
 if p is None:return ('unsupported_crop', 'unavailable')
 if truth is None:return ('alias_unresolved','unavailable')
 if truth not in available:return ('truth_not_in_asset_bank','unavailable')
 ranks=[k for k,_ in p['ranked']];pos='top1' if ranks[0]==truth else 'top3_not_top1' if truth in ranks else 'outside_top3'
 if p['canonical_id'] is not None:return ('accepted_correct' if p['canonical_id']==truth else 'accepted_wrong',pos)
 low=p['similarity']<threshold['score'];narrow=p['margin']<threshold['margin']
 assert low or narrow
 return ('score_and_margin' if low and narrow else 'score_only' if low else 'margin_only',pos)
def price_reason(out,observed,truth,valid_crop):
 if not valid_crop:return 'unsupported_crop'
 if out is not None:return 'accepted_correct' if out==truth else 'accepted_wrong'
 if not observed:return 'brightness_guard_before_reader'
 assert len(observed)==1
 token=observed[0].strip()
 if not token:return 'reader_no_token'
 if re.fullmatch(r'[0-9]+',token):return 'reader_numeric_but_outside_single_valid_digit'
 return 'reader_other_invalid_complete_token'
def replay(acq):
 from shop_source_evidence import NativeShopRouter
 from shop_evidence_cascade import normalize
 locks={'PLAN.md':'de5ca8b608dc2a1ade019da92af6b853207b400c5ec224159f5c3caeeecd7694','../experiment.py':'cf2b578033c304ec4541f10a1abdd02cf0efcff50eb23dd8eb365d403e5ba504','../PUBLIC-AGGREGATE.json':'857fe8279e3a8add38bf8411605d3bdb3677ce6a7487d4971bb61167ba4c7328','../PUBLIC-FILES.json':'9e725bbbbb7ac2ebf8b59ef93d5e26301a473348aa8e298caab7e639b425013f','../ORACLE-PROTOCOL.md':'176943f8499e62237fef47a1f50f83a806a91bd7dc8fd415b0e01348cab92023','../../SHOP-SOURCE-PROSPECTIVE-FREEZE.json':'ca7f74396b46f1505596e717763f4c8280afbe65bd19fb9c09dad7748a011fdc'}
 for n,h in locks.items():pin(HERE/n,h)
 for n,h in read(HERE.parent.parent/'SHOP-SOURCE-PROSPECTIVE-FREEZE.json')['hashes'].items():pin(HERE.parent.parent/n,h)
 private={'manifest':'081ecb0d13a776409b6fde0486f09b32e8f9556c73173ef015e222475cce7af8','blind-manual-v1':'fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988'}
 for k,h in private.items():pin(acq/('PRIVATE-editorial-dec31-'+k+'.json'),h)
 sources=read(acq/'PRIVATE-editorial-dec31-manifest.json')['new_sources'];labels=read(acq/'PRIVATE-editorial-dec31-blind-manual-v1.json');gt={f['sha256']:f for f in labels['frames']}
 old=read(HERE.parent/'PUBLIC-AGGREGATE.json')['metrics']['reviewed_card_single_art_and_price']
 assert len(sources)==len(gt)==4
 runner=NativeShopRouter();auto=runner.auto;seen=[];original_read=auto.ocr.read
 # The wrapped function observes exactly the same call and returns the same unmodified token.
 def traced_read(c):
  token=original_read(c);seen.append(token);return token
 auto.ocr.read=traced_read
 names=collections.Counter();prices=collections.Counter();abstain_positions=collections.Counter();cross=collections.defaultdict(collections.Counter);outrows=[];seen_sources=set();candidate_rank_counts=collections.Counter();alias=collections.Counter()
 try:
  for f in sources:
   p=(acq/'private'/f['file']).resolve();assert p.is_relative_to((acq/'private').resolve())
   raw=p.read_bytes();d=H(raw);assert d==f['content_sha256'] and d in gt and d not in seen_sources;seen_sources.add(d)
   im=Image.open(io.BytesIO(raw)).convert('RGB');assert im.size==(1024,576)
   for q in gt[d]['shop_slots']:
    card=q['roi_xyxy'];art=oracle_box(card,(2,1,126,73),im.size);pr=oracle_box(card,(116,78,128,96),im.size)
    result=auto.matcher.predict(im.crop(art),auto.th) if art else None
    seen.clear();value=auto.ocr.price(im.crop(pr)) if pr else None
    pred=result['canonical_id'] if result else None
    truth=None
    if q['name'] is not None:
     ids=auto.names['en_US',normalize(q['name'])];alias['unique_exact_alias' if len(ids)==1 else 'unresolved_alias']+=1
     truth=next(iter(ids)) if len(ids)==1 else None
     reason,pos=art_reasons(result,truth,auto.th,set(auto.matcher.ids));names[reason]+=1;candidate_rank_counts[pos]+=1
     if pred is None:abstain_positions[pos]+=1;cross[reason][pos]+=1
    if q['price'] is not None:prices[price_reason(value,seen,q['price'],pr is not None)]+=1
    outrows.append((q['status'],truth,q['price'],{'name':pred,'price':value},center_inside(art,card),center_inside(pr,card)))
 finally:runner.close()
 assert score(outrows)==old,'prior aggregate mismatch; no report'
 assert sum(names.values())==12 and sum(prices.values())==13 and sum(abstain_positions.values())==6
 return {'scope':'One exact fixed replay of prior supplied-card branch, 4 same-family 1024x576 source-editorial stills, no new sample; parity including known/hidden/empty status counts. Actual capture/catalog version ambiguity cannot be adjudicated. No name OCR in original assisted arm; identity guard only portrait ranks. Prices use fixed single native crop and same existing complete-token OCR. Neither top-k nor price glyph signal is calibrated correctness. No new thresholds, choices, defaults or trusted facts.','source_stills':4,'source_families':1,'source_raster':[1024,576],'reviewed_names':12,'reviewed_prices':13,'all_20_slot_prior_score_exact_parity':True,'printed_name_alias_resolution':dict(alias),'name_branch_reasons':dict(names),'name_reference_top3_position_counts_all':dict(candidate_rank_counts),'name_abstentions_by_truth_rank':dict(abstain_positions),'name_abstention_gate_by_truth_rank':{k:dict(v) for k,v in cross.items()},'price_branch_reasons':dict(prices),'prior_aggregate_sha256':locks['../PUBLIC-AGGREGATE.json'],'trusted_claims':0,'qualification':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('acq',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 if a.out.exists():raise SystemExit('no overwrite')
 d=replay(a.acq)
 with a.out.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
 print(json.dumps(d,indent=2))
