"""Isolated development-only tiny shop diagnostics; old 720-derived pixels only."""
import io,json,sys,time,collections
from pathlib import Path
import numpy as np
from PIL import Image
from auto_shop_geometry import locate,PriceOCR
from trait_shop_fusion import ROOT,ACQ,sha,normalize,ReferenceMatcher
from icon_retrieval import features,crop_fraction
# Existing generated-only numeric model, not privately finetuned field model.
sys.path.insert(0,str(ROOT.parent/'ocr-resolution-robust'))
from resolution_predictor import predict_native_crop
class UpperArt:
 def __init__(self,matcher):
  self.ids=matcher.ids;v=[]
  for cid in self.ids:
   im=matcher.originals[(cid,'splash')]
   vv=[]
   for frac in (.65,.75,.85):
    top=im.crop((0,0,im.width,round(im.height*frac)))
    for sx in (1.0,.85):
     vv.append(features(crop_fraction(top,sx)))
   v.append(vv)
  self.bank=np.asarray(v,np.float32)
 def rank(self,im):
  a=im.crop((0,0,im.width,round(im.height*.70)))
  v=features(a);s=(self.bank@v).max(1);ix=np.argsort(-s,kind='stable')
  return self.ids[ix[0]],float(s[ix[0]]),float(s[ix[0]]-s[ix[1]])
def small_variants(im):
 yield 'lanczos',im.resize((640,360),Image.Resampling.LANCZOS)
 a=im.resize((640,360),Image.Resampling.BOX);b=io.BytesIO();a.save(b,'JPEG',quality=45);yield 'box_jpeg45',Image.open(io.BytesIO(b.getvalue())).convert('RGB')
def digits(o,im):
 b=o.price(im);q=float(np.percentile(np.asarray(im.convert('RGB')).min(2),95));r=None;n=None
 if q>=100:
  # Full token only. Existing OCR contrast preprocessing still applied;
  # upsample the tiny native digit crop, not full frame.
  r=o.price(im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST))
  num=predict_native_crop(im,'economy.gold',1.,strict=True)
  n=num['value'] if isinstance(num['value'],int) and 1<=num['value']<=7 else None
 return b,r,n
def run():
 cat=json.loads((ROOT/'catalog.json').read_text());m=ReferenceMatcher(cat,ROOT/'private');u=UpperArt(m)
 names=collections.defaultdict(set)
 for i,ls in json.loads((ROOT/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows'].items():
  for locale,name in ls.items():names[locale,normalize(name)].add(i)
 th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 man=json.loads((ROOT/'private/auto-shop-dev-grouped-manifest.json').read_text());o=PriceOCR();out=collections.defaultdict(list)
 try:
  for s in man['rows']:
   p=ACQ/'private'/s['file'];assert sha(p.read_bytes())==s['source_sha256'];image=Image.open(p).convert('RGB');assert image.size==(1280,720)
   for variant,im in small_variants(image):
    loc=locate(im);slots={a['slot']:a for a in loc['slots']}
    for label in s['slots']:
     i=label['slot'];truth=None if not label['printed_name'] else next(iter(names[s['locale'],normalize(label['printed_name'])]));pr=label['printed_price']
     if i not in slots:out[variant].append(dict(truth=truth,price_truth=pr,base=None,top=None,fs=0.,fm=0.,up=None,us=0.,um=0.,prices=[None,None,None]));continue
     b=slots[i];a=im.crop(b['art']);p0=m.predict(a,th);upper=u.rank(a);pp=digits(o,im.crop(b['price']))
     out[variant].append(dict(truth=truth,price_truth=pr,base=p0['canonical_id'],top=p0['ranked'][0][0],fs=p0['similarity'],fm=p0['margin'],up=upper[0],us=upper[1],um=upper[2],prices=pp))
 finally:o.close()
 def stats(rows,pred,tkey):
  vals=[(x[tkey],pred(x)) for x in rows]
  return dict(correct=sum(y is not None and p==y for y,p in vals),wrong=sum(y is not None and p not in (None,y) for y,p in vals),withheld=sum(y is not None and p is None for y,p in vals),empty_false=sum(y is None and p is not None for y,p in vals))
 def joint(x):
  b,r,n=x['prices']
  if b is not None:return b
  if r is not None and n==r:return r
  return None
 aggregate={}
 for v,rows in out.items():
  def rescue(x):
   if x['base'] is not None:return x['base']
   return x['top'] if x['top']==x['up'] and x['fs']>=.70 and x['fm']>=.035 and x['us']>=.70 and x['um']>=.04 else None
  aggregate[v]={'known':sum(x['truth'] is not None for x in rows),'empties':sum(x['truth'] is None for x in rows),'art_baseline':stats(rows,lambda x:x['base'],'truth'),'art_upper_consensus_candidate':stats(rows,rescue,'truth'),'price_base':stats(rows,lambda x:x['prices'][0],'price_truth'),'price_nearest2x':stats(rows,lambda x:x['prices'][1],'price_truth'),'price_synthetic_strict':stats(rows,lambda x:x['prices'][2],'price_truth'),'price_agreement_rescue':stats(rows,joint,'price_truth')}
 print(json.dumps(aggregate,indent=2))
 (ROOT/'private/small-raster-dev-rows.json').open('x').write(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-SMALL-RASTER-DEV-AGGREGATE.json').open('x') as f:json.dump({'scope':'Simulated 640×360 downsample of four prior 720×1280 development stills only; not native or independent. No fresh Setsuko/Kurumx pixels used. No promotion.','results':aggregate},f,indent=2)
if __name__=='__main__':run()
