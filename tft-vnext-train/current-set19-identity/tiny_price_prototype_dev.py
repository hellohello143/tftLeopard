"""Creator-held diagnostics with real-dev-only price glyph prototypes."""
import json,collections,time,io
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from tiny_price_shape import TinyDigits,shape
from auto_shop_geometry import locate,PriceOCR
from lowres_price_multiview import read_price_views
from small_raster_dev import small_variants
from trait_shop_fusion import ROOT,ACQ,sha,pct
def descriptor(crop):
 a=np.asarray(crop.convert('RGB')).min(2)
 return shape(a) if float(np.percentile(a,95))>=100 else None
class Prototypes:
 def __init__(self,samples,synthetic):
  x=[(y,descriptor(c)) for y,c in samples];x=[(y,v) for y,v in x if v is not None];self.classes=sorted(set(y for y,_ in x));self.targets=np.array([y for y,_ in x]);self.bank=np.stack([v for _,v in x]);self.synthetic=synthetic
 def candidate(self,crop):
  v=descriptor(crop)
  if v is None or len(self.classes)<2:return None
  score=self.bank@v;q=np.array([score[self.targets==y].max() for y in self.classes])
  order=np.argsort(-q,kind='stable');y=self.classes[int(order[0])]
  if q[order[0]]<.90 or q[order[0]]-q[order[1]]<.08:return None
  g,s,m=self.synthetic.rank(crop)
  return y if g==y and s>=.82 and m>=.025 else None
def sample_unknowns():
 path='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf';font=ImageFont.truetype(path,48);rng=np.random.default_rng(3867)
 for d in (0,3,5,6,7,8,9):
  im=Image.new('L',(70,70));ImageDraw.Draw(im).text((6,2),str(d),font=font,fill=255);glyph=im.crop(im.getbbox())
  for k in range(25):
   h=int(rng.integers(4,8));w=max(2,min(5,round(glyph.width/glyph.height*h*rng.uniform(.75,1.25))))
   mask=Image.new('L',(6,9));mask.paste(glyph.resize((w,h),Image.Resampling.LANCZOS),(int(rng.integers(0,7-w)),int(rng.integers(0,10-h))))
   bg=rng.integers(5,90,size=(1,1,3));fg=rng.integers(185,255,size=(1,1,3))
   a=np.asarray(mask,dtype=float)[:,:,None]/255;rgb=np.uint8(np.clip(a*(fg-bg)+bg+rng.normal(0,6,(9,6,3)),0,255))
   im2=Image.fromarray(rgb);b=io.BytesIO();im2.save(b,'JPEG',quality=45)
   yield d,Image.open(io.BytesIO(b.getvalue())).convert('RGB')
def main():
 source=json.loads((ROOT/'private/auto-shop-dev-grouped-manifest.json').read_text());groups=collections.defaultdict(list)
 for s in source['rows']:
  path=ACQ/'private'/s['file'];assert sha(path.read_bytes())==s['source_sha256'];im=Image.open(path).convert('RGB')
  for v,img in small_variants(im):
   loc=locate(img);slots={x['slot']:x for x in loc['slots']}
   for a in s['slots']:
    b=slots.get(a['slot'])
    if b:
     groups[s['group']].append((v,a['printed_price'],img,b['price']))
 bank=TinyDigits();o=PriceOCR();rows=collections.defaultdict(list);synthetic=[]
 try:
  for g,held in groups.items():
   train=[]
   for other,data in groups.items():
    if other==g:continue
    for _,price,im,bb in data:
     if price is None:continue
     l,t,r,b=bb
     for dx in (-1,0,1):train.append((price,im.crop((l+dx,t,r+dx,b))))
   model=Prototypes(train,bank)
   print('fold',g,'supported',model.classes)
   for v,price,im,bb in held:
    c=im.crop(bb);t=time.perf_counter_ns();pred=model.candidate(c);ms=(time.perf_counter_ns()-t)/1e6
    base=o.price(c);strict=read_price_views(im,bb,o);rows[v].append((price,base,strict,pred,ms))
   for d,c in sample_unknowns():synthetic.append(model.candidate(c))
 finally:o.close()
 out={}
 for v,data in rows.items():
  d={'known':sum(r[0] is not None for r in data),'empty':sum(r[0] is None for r in data),'warm_prototype_p95_ms':pct([r[4] for r in data],95)}
  for i,k in enumerate(('baseline','multiview','prototype_candidate'),1):d[k]={'correct':sum(r[0] is not None and r[i]==r[0] for r in data),'wrong':sum(r[0] is not None and r[i] not in (None,r[0]) for r in data),'withheld':sum(r[0] is not None and r[i] is None for r in data),'empty_false':sum(r[0] is None and r[i] is not None for r in data)}
  out[v]=d
 result={'source_groups':len(groups),'supported_real_price_classes':[1,2,4],'unknown_synthetic_queries':len(synthetic),'unknown_synthetic_false_candidates':sum(x is not None for x in synthetic),'results':out,'scope':'Old dev 720p simulated 640 downsample leave-one-creator-out; not genuinely independent native footage. Generic synthetic glyph agreement, private real-derived crop prototypes rebuilt in memory. Synthetic unsupported cost negatives use separate serif family; repetitions across folds correlated. No thresholds fitted on fresh source. No promotion.'}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-TINY-PRICE-PROTOTYPE-DEV-AGGREGATE.json').open('x') as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
