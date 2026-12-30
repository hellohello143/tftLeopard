"""Frozen official icon shape diagnostic on actual local shop rows."""
import json,math,time
from collections import defaultdict
import numpy as np
from PIL import Image,ImageOps
from pathlib import Path
from trait_shop_fusion import TraitIndex,ROOT,ACQ,sha,normalize,pct
def descriptor(a):
 yy,xx=np.where(a>=.35)
 if len(xx)<4:return None
 crop=Image.fromarray(np.uint8(np.clip(a[yy.min():yy.max()+1,xx.min():xx.max()+1],0,1)*255))
 crop=ImageOps.contain(crop,(16,16),Image.Resampling.LANCZOS)
 out=Image.new('L',(18,18));out.paste(crop,((18-crop.width)//2,(18-crop.height)//2))
 v=np.asarray(out,dtype=np.float32).ravel()/255
 return v/max(float(np.linalg.norm(v)),1e-8)
def query(roi):
 a=np.asarray(roi.convert('RGB'),dtype=np.float32)
 lum=a.min(2)/255;lum=np.where((a.max(2)-a.min(2))<=60,lum,0.)
 # keep bright inner glyph; reject dark circle and colored background.
 return descriptor(np.clip((lum-.45)/.55,0,1))
def main():
 root=ROOT/'private/riot-trait-icons';records=json.loads((root/'manifest.json').read_text());assert len(records)==50 and all('sha256' in r for r in records)
 index=TraitIndex();ids={r['official_trait_id']:r['trait_key'] for r in index.rows}
 bank=[];keys=[]
 for r in records:
  p=root/r['file'];assert sha(p.read_bytes())==r['sha256']
  a=np.asarray(Image.open(p).convert('RGBA'),dtype=np.float32)[:,:,3]/255
  d=descriptor(a)
  if d is not None and r['official_id'] in ids:bank.append(d);keys.append(ids[r['official_id']])
 bank=np.stack(bank)
 frozen=json.loads((ROOT/'private/trait-shop-review-frozen.json').read_text());src=[]
 for s in frozen['rows']:
  src.append((s['group'],ACQ/'private'/s['file'],s['source_sha256'],s['slot'],s['locale'],s['context']['printed_traits']))
 em=json.loads((ROOT/'private/emily-trait-icon-frozen.json').read_text())
 for s in em['rows']:src.append(('emily',ROOT/em['file'],em['sha256'],s['slot'],'en_US',s['printed'][1] if s['printed'] else []))
 rows=defaultdict(list);empties=defaultdict(list)
 for group,p,h,slot,locale,truth in src:
  assert sha(p.read_bytes())==h
  im=Image.open(p).convert('RGB');left=[321,456,591,725,860][slot]
  centers=[665,682] if len(truth)<3 else [648,665,682]
  for i,y in enumerate(centers):
   # source crop geometry fixed; title/person or name pixels excluded.
   roi=im.crop((left+6,y-7,left+20,y+7))
   t=time.perf_counter_ns();v=query(roi);scores=bank@v if v is not None else None
   order=np.argsort(-scores,kind='stable') if scores is not None else []
   latency=(time.perf_counter_ns()-t)/1e6
   if truth:
    k=index.names[locale,normalize(truth[i])];assert len(k)==1;real=next(iter(k));rank=([keys[j] for j in order].index(real)+1) if len(order) else None
    rows[group].append((rank,latency))
   else:empties[group].append(v is not None)
 report={}
 for g,v in rows.items():report[g]={'visible_trait_icons':len(v),'top1':sum(r==1 for r,_ in v),'top3':sum(r is not None and r<=3 for r,_ in v),'no_descriptor':sum(r is None for r,_ in v),'p95_ms':pct([t for _,t in v],95),'explicit_empty_icon_rois':len(empties[g]),'empty_nonzero_descriptors':sum(empties[g])}
 out={'source_stills':4,'reference_templates':len(keys),'source_group_note':'3 conservative groups; two earlier Korean stills may be same account, new Emily source separate. Exact game/patch unknown. Manual slot positions and number of visible icon rows; no automatic geometry. Rank-only diagnostics, no trusted icon or shop decisions. No threshold selection from this cohort.','groups':report,'promotion':False}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-TRAIT-ICON-DIAGNOSTIC-AGGREGATE.json').open('x') as f:json.dump(out,f,indent=2)
if __name__=='__main__':main()
