import json,collections,time
from PIL import Image
from auto_shop_geometry import locate,PriceOCR
from small_raster_dev import small_variants
from tiny_price_shape import TinyDigits
from trait_shop_fusion import ROOT,ACQ,sha,pct
def main():
 bank=TinyDigits();o=PriceOCR();man=json.loads((ROOT/'private/auto-shop-dev-grouped-manifest.json').read_text());rows=collections.defaultdict(list)
 try:
  for s in man['rows']:
   p=ACQ/'private'/s['file'];assert sha(p.read_bytes())==s['source_sha256'];im=Image.open(p).convert('RGB')
   for variant,img in small_variants(im):
    slots={x['slot']:x for x in locate(img)['slots']}
    for label in s['slots']:
     truth=label['printed_price'];b=slots.get(label['slot'])
     if not b:rows[variant].append((truth,None,None,None,None,0));continue
     crop=img.crop(b['price']);t=time.perf_counter_ns();shape=bank.candidate(crop);ms=(time.perf_counter_ns()-t)/1e6
     base=o.price(crop);near=o.price(crop.resize((crop.width*2,crop.height*2),Image.Resampling.NEAREST))
     # Shape corroborates complete OCR; dissent between valid complete tokens is withheld.
     corroborated=shape if shape is not None and shape in (base,near) and all(v in (None,shape) for v in (base,near)) else None
     rows[variant].append((truth,base,near,shape,corroborated,ms))
 finally:o.close()
 out={}
 for v,rr in rows.items():
  d={'known':sum(x[0] is not None for x in rr),'empty':sum(x[0] is None for x in rr),'shape_p95_ms':pct([x[5] for x in rr],95)}
  for i,k in enumerate(('base','nearest2x','shape','corroborated'),1):d[k]={'correct':sum(x[0] is not None and x[i]==x[0] for x in rr),'wrong':sum(x[0] is not None and x[i] not in (None,x[0]) for x in rr),'withheld':sum(x[0] is not None and x[i] is None for x in rr),'empty_false':sum(x[0] is None and x[i] is not None for x in rr)}
  out[v]=d
 result={'scope':'Old 720p dev stills only, generated downsample views, no native 640 held sources. Fixed local general font templates, no source pixel training, shape score not calibrated. No trusted prices.','font_count':len(bank.fonts),'template_count':len(bank.targets),'results':out}
 print(json.dumps(result,indent=2))
 with (ROOT/'PUBLIC-TINY-PRICE-SHAPE-DEV-AGGREGATE.json').open('x') as f:json.dump(result,f,indent=2)
if __name__=='__main__':main()
