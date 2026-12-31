"""No adaptation to new-scene labels; aggregate-only score."""
import argparse,collections,hashlib,io,json,statistics,sys,time
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent.parent)]
from rail_gate import propose,iou,PROFILE
from fast_shop_geometry import locate_fast
def sha(data):return hashlib.sha256(data).hexdigest()
def pin(p,h):
 if sha(p.read_bytes())!=h:raise ValueError('pin mismatch '+p.name)
EXPECTED={
 '5d8fb417d39d7b4c80e4bfd6674e02af006638c345166a9c26b66075b64028a3',
 '4c7aac90537bd6336d1d25a99acea5e223cb40fd365ec541405ded105205e5c6',
 'c5461aec47621b0578c6f7f6be315244cc3ef1f646099a66e9bad21086372ac4'}
def evaluate(acq,receipt_path,receipt_sha):
 pin(HERE/'PLAN.md','f73c861fc6b8aaaa3845ea3f47a6b15128407790e044a8faa9a2d044b87040c4')
 pin(HERE.parent/'rail_gate.py','3b8573a7e03d6b6e849a9a7699714db5b9c89a0204e5eb7ab98833c1fd5e9038')
 pin(HERE.parent/'PUBLIC-FILES.json','63faa4000a8cd8b159d17574729ad8a92d2b08bc610ad0b4270a2cf6ac2257ec')
 pin(HERE.parent.parent/'fast_shop_geometry.py','5109d9fbd2210d9bcd7c358b124f7781db2f0b6db974b49698698dc2b827657c')
 pin(HERE.parent.parent/'auto_shop_geometry.py','172c326b864aaaba81e7e32331eb01d482e3c23bd8dbbabad46641de0ae30aa6')
 assert receipt_sha=='10c40547ebd3ad059941b8e2cc44c3a506edd48d72bde12ae81084bdd99840d9'
 pin(receipt_path,receipt_sha)
 review=json.loads(receipt_path.read_text())
 srcpath=acq/'PRIVATE-penguin-rendered-manifest.json';pin(srcpath,'7a2234b00598b368db4bb97de5022dc5f2f9d96898ca0117e659d4ae090f967c')
 refs={r['rendered_sha256']:r for r in json.loads(srcpath.read_text()) if r.get('rendered_preview_verified') and r['rendered_sha256'] in EXPECTED}
 assert review['model_outputs_consulted'] is False and review['reviewer']=='independent-review-agent-blind-source-only'
 frames=review['frames']
 assert len(frames)==3 and {r['source_sha256'] for r in frames}==EXPECTED
 counts=collections.defaultdict(collections.Counter);tim=[]
 for f in frames:
  ref=refs[f['source_sha256']];assert ref['source_group']=='penguinlanguage:kda-1226' and ref['capture_patch_source_claim']=='19.2'
  p=(acq/'private'/ref['rendered_file']).resolve();assert p.is_relative_to((acq/'private').resolve())
  raw=p.read_bytes();h=sha(raw);assert h==f['source_sha256']
  im=Image.open(io.BytesIO(raw)).convert('RGB');assert list(im.size)==ref['rendered_dimensions']==f['dimensions']==[768,403]
  assert sha(im.tobytes())==f['source_rgb_sha256']
  presence={'partial':'visible_partial'}.get(f['shop_presence'],f['shop_presence']);assert presence in ('visible_complete','visible_partial','verified_not_visible','unknown')
  known=[];unbounded=0
  for b in f['slots']:
   box=b['card_roi']
   if box is None:
    assert b['card_pixel_sha256'] is None;unbounded+=1;continue
   assert len(box)==4 and all(type(z) is int for z in box) and 0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height
   assert sha(im.crop(box).tobytes())==b['card_pixel_sha256']
   if b['slot_index'] is not None:
    assert type(b['slot_index']) is int and 1<=b['slot_index']<=5
    known.append((b['slot_index']-1,box))
  assert len({q[0] for q in known})==len(known)
  if presence=='visible_complete':assert len(known)==5
  if presence=='verified_not_visible':assert not known
  # Only measured displayed content rectangle and fixed source-scope profile enter model.
  t=time.perf_counter_ns();out=propose(raw,h,reviewed_viewport=f['reviewed_viewport_xyxy'],profile=PROFILE);tim.append((time.perf_counter_ns()-t)/1e6)
  base=locate_fast(im);assert base['status']=='unsupported_native_size'
  assert out['ownership'] is None and out['shop_visibility']==out['occupancy']=='unknown'
  pred={b['slot']:b['bbox_xyxy'] for b in out['slots']};c=counts[presence]
  c['frames']+=1;c['layout_candidates']+=bool(pred);c['default_layouts']+=bool(base['slots']);c[out['status']]+=1
  c['indexed_boxes']+=len(known);c['unindexed_boxes']+=len(f['slots'])-len(known)-unbounded;c['occluded_unbounded_slots']+=unbounded
  for index,box in known:
   if index in pred:
    c['indexed_boxes_proposed']+=1;c['iou_ge_0_5']+=iou(box,pred[index])>=.5;c['exact_boxes']+=pred[index]==box
  c['unscored_geometry_proposals']+=len(set(pred)-{i for i,_ in known})
  if presence=='verified_not_visible':c['false_geometry_proposals']+=len(pred)
 return {'scope':'Predeclared next-match December26 rendered source related to calibration, same creator; claimed patch19.2 not verified. No independent creator or qualification, no training or default change, no trusted observations.','creator_groups':1,'claimed_matches':1,'frames':3,'by_manual_presence':{k:dict(v) for k,v in counts.items()},'manual_receipt_sha256':receipt_sha,'timing_ms_decode_hash_geometry':{'median':statistics.median(tim),'max':max(tim)},'trusted_observations':0}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('acq',type=Path);a.add_argument('review',type=Path);a.add_argument('review_sha');a.add_argument('out',type=Path);a=a.parse_args()
 if a.out.exists():raise SystemExit('no overwrite')
 out=evaluate(a.acq,a.review,a.review_sha)
 with a.out.open('x') as f:json.dump(out,f,indent=2);f.write('\n')
 print(json.dumps(out,indent=2))
