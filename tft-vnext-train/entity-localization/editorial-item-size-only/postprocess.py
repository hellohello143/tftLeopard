"""Isolated postprocess-only timing; updates local aggregate's timing section."""
from pathlib import Path
import json,sys,time,hashlib
import numpy as np
from PIL import Image
from size_only import adjust
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition'
sys.path.insert(0,str(E/'fast-region-proposals'))
from item_shapes import item_shapes
def run():
    r=json.load(open(E/'editorial-item-geometry/private/frozen-review-v1.json'))
    p={x['source_sha256']:x['panel_outer_xyxy'] for x in json.load(open(E/'panel-item-route/private/frozen-input.json'))['frames']}
    out=json.load(open(P/'AGGREGATE.json'));Q=out['prior_normalized_side_quantiles'];tim={'median':[],'directional':[]}
    for row in r['frames']:
      path=S/'private'/row['source_file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
      with Image.open(path) as im:
        im=im.convert('RGB');rgb=np.asarray(im);w=im.width
        boxes=[z['source_item_like_xyxy'] for z in item_shapes(im,64)];sizes=[round(q*w) for q in Q]
        for i in range(12):
          for method in (('median','directional') if i%2==0 else ('directional','median')):
            t=time.perf_counter();v=adjust(rgb,boxes,sizes,round(Q[2]*w),p[row['sha256']],method);tim[method].append((time.perf_counter()-t)*1000);assert len(v)==64
    return {k:{'calls':len(v),'median':round(float(np.median(v)),3),'p95':round(float(np.percentile(v,95)),3)} for k,v in tim.items()}
if __name__=='__main__':print(json.dumps(run(),indent=2))
