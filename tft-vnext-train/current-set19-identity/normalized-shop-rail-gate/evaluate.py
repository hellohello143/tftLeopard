"""One pass; private frozen input receipts, aggregate output only."""
import argparse, collections,hashlib,json,statistics,sys,time
from pathlib import Path
from PIL import Image
from rail_gate import propose,iou,PROFILE
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from fast_shop_geometry import locate_fast
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,d):
 if sha(p.read_bytes())!=d:raise ValueError('pin mismatch '+p.name)
def read(p):return json.loads(p.read_text())
def run(acq):
 pin(HERE/'PLAN.md','82568d6436886ea737b65f7b4640f18c278bb9e1e778b0960e514afdc6829094')
 pin(HERE.parent/'fast_shop_geometry.py','5109d9fbd2210d9bcd7c358b124f7781db2f0b6db974b49698698dc2b827657c')
 pin(HERE.parent/'auto_shop_geometry.py','172c326b864aaaba81e7e32331eb01d482e3c23bd8dbbabad46641de0ae30aa6')
 pins={'PRIVATE-penguin-dev-shop-named-cards.json':'44d5b7921685cdcd43a40fd7e279d6aa0de958f461409c996b9c17af0c26ea6c','PRIVATE-penguin-dev-body-geometry-frozen.json':'4690e2890f11af7641560e4d68f61a665fdbeb91aab7d2bb5e36185869965634','PRIVATE-penguin-rendered-manifest.json':'7a2234b00598b368db4bb97de5022dc5f2f9d96898ca0117e659d4ae090f967c'}
 for n,d in pins.items():pin(acq/n,d)
 rows=read(acq/'PRIVATE-penguin-dev-shop-named-cards.json')['rows'];assert len(rows)==4 and len({row['source_group'] for row in rows})==1
 known=read(acq/'PRIVATE-penguin-rendered-manifest.json');by_hash={f['rendered_sha256']:f for f in known if f.get('rendered_preview_verified')}
 neg=next(f for f in read(acq/'PRIVATE-penguin-dev-body-geometry-frozen.json')['rows'] if f['source_sha256']=='7197787ae430342220bd972d7566dbc58fa50c9e1ae88f6f8a4df49a24a14004')
 assert "final drag screenshot shop absent" in read(acq/'PRIVATE-penguin-dev-shop-named-cards.json')['scope']
 counts=collections.defaultdict(collections.Counter);timing=[]
 for i,frame in enumerate(rows+[neg]):
  p=(acq/frame['source_file']).resolve();assert p.is_relative_to((acq/'private').resolve())
  d=frame['source_sha256'];meta=by_hash[d];raw=p.read_bytes();assert sha(raw)==d and meta['rendered_preview_verified'] and meta['rendered_file']==p.name and meta['rendered_dimensions']==frame['dimensions']==[1000,525]
  # The acquisition & review identify the full rendered still surface, not native capture. Source-scope only.
  start=time.perf_counter_ns();out=propose(raw,d,reviewed_viewport=[0,0,1000,525],profile=PROFILE);timing.append((time.perf_counter_ns()-start)/1e6)
  base=locate_fast(Image.open(p).convert('RGB'));assert base['status']=='unsupported_native_size'
  c=counts['calibration_one' if i==0 else 'within_group_other_three' if i<4 else 'known_no_shop_challenge'];c['stills']+=1;c['proposed_layouts']+=int(bool(out['slots']));c['withheld_layouts']+=int(not out['slots']);c['default_layouts']+=int(bool(base['slots']))
  assert out['ownership'] is None and out['occupancy']==out['shop_visibility']=='unknown'
  if i<4:
   by_i={b['slot']:b['bbox_xyxy'] for b in out['slots']}
   assert len(frame['slots'])==5
   with Image.open(p).convert('RGB') as im:
    for s in frame['slots']:
     # Exact source pixel binding for existing independent manual rectangles.
     assert sha(im.crop(s['card_roi']).tobytes())==s['card_pixel_sha256']
     c['reviewed_card_boxes']+=1;slot=s['slot_index']
     if slot in by_i:
      v=iou(by_i[slot],s['card_roi']);c['matched_iou_ge_0_5']+=int(v>=.5);c['exact_box']+=int(v==1.)
      c['visible_empty_box_proposals']+=int(s['occupancy']=='visible_empty')
     c['template_ungated_exact_box']+=int(s['card_roi']==[299+99*slot,450,395+99*slot,525])
  else:
   c['unconfirmed_geometry_emissions_on_no_shop']=len(out['slots'])
 return {'scope':'Rendered same-family December preexisting development stills, one calibration plus three correlated, plus one previous no-shop review; no independent scene group; no native qualification, no trusted status/candidates published. No prediction-driven rectangle refinement. Exact captured patch unknown (publisher claims 19.1c).','groups':{k:dict(v) for k,v in counts.items()},'source_groups':1,'timing_ms_including_decode_sha_median':statistics.median(timing),'timing_ms_max':max(timing),'private_input_hashes':list(pins.values()),'trusted_observations':0}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('acq',type=Path);a.add_argument('result',type=Path);a=a.parse_args()
 if a.result.exists():raise SystemExit('no overwrite')
 d=run(a.acq)
 with a.result.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
 print(json.dumps(d,indent=2))
