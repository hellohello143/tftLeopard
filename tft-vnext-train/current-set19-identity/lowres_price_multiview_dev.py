import collections,json,time
from PIL import Image
from auto_shop_geometry import locate,PriceOCR
from small_raster_dev import small_variants
from lowres_price_multiview import read_price_views
from trait_shop_fusion import ROOT,ACQ,sha,pct
def main():
 man=json.loads((ROOT/'private/auto-shop-dev-grouped-manifest.json').read_text());o=PriceOCR();rows=collections.defaultdict(list)
 try:
  for s in man['rows']:
   p=ACQ/'private'/s['file'];assert sha(p.read_bytes())==s['source_sha256'];im=Image.open(p).convert('RGB')
   for label,img in small_variants(im):
    slots={x['slot']:x for x in locate(img)['slots']}
    for q in s['slots']:
     b=slots.get(q['slot']);t=time.perf_counter_ns();v=read_price_views(img,b['price'],o) if b else None;ms=(time.perf_counter_ns()-t)/1e6
     rows[label].append((q['printed_price'],v,ms))
 finally:o.close()
 out={}
 for k,rr in rows.items():out[k]={'known':sum(t is not None for t,v,_ in rr),'correct':sum(t is not None and v==t for t,v,_ in rr),'wrong':sum(t is not None and v not in (t,None) for t,v,_ in rr),'withheld':sum(t is not None and v is None for t,v,_ in rr),'empty_false':sum(t is None and v is not None for t,v,_ in rr),'warm_price_p95_ms':pct([m for _,_,m in rr],95)}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-LOWRES-PRICE-MULTIVIEW-DEV-AGGREGATE.json').open('x') as f:json.dump({'scope':'Only old development source downsample stress; six correlated complete-token OCR views, no independent OCR proof. No held-source data. No promotion.','results':out},f,indent=2)
if __name__=='__main__':main()
