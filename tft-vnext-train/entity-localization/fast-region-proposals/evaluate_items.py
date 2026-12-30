"""No-fitting diagnostic: compare item-like square proposals to reviewed regions."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from item_shapes import item_shapes
from proposals import ious
P=Path(__file__).resolve().parent
def evaluate(out):
    base=P.parents[1]/'modern-global-acquisition'
    rows=json.loads((base/'PRIVATE-body-item-sprint-firstreview-frozen.json').read_text())
    assert len(rows)==18 and len({r['source_sha256'] for r in rows})==18
    metrics={k:[0,0,0] for k in (16,32,64)};times=[]
    for row in rows:
        f=base/'private'/row['source_file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==row['source_sha256']
        def run():
            with Image.open(f) as im:
                im.load();return item_shapes(im)
        boxes=run()
        for _ in range(3):
            s=time.perf_counter_ns();v=run();times.append((time.perf_counter_ns()-s)/1e6);assert v==boxes
        gt=[r['bbox_xyxy_half_open'] for r in row['item_icon_candidates']]
        for cap,st in metrics.items():
            bb=[x['source_item_like_xyxy'] for x in boxes[:cap]];mat=np.array([ious(b,gt) for b in bb])
            score=0
            if len(bb) and len(gt):
                i,j=linear_sum_assignment((mat>=.5)*(max(len(bb),len(gt))+1+mat),maximize=True);score=int((mat[i,j]>=.5).sum())
            st[0]+=score;st[1]+=len(bb);st[2]+=len(gt)
    report={'scope':'Development-only, incomplete reviewed item-like region geometry, no identity/holder/occupancy; no fitting to source images. Each item region gets at most one match, IoU >= .5. Full source decode and proposal-only time. Do not conflate unmatched with confirmed false positives or item-like boxes with equipped items.',
     'source_sha256':hashlib.sha256((P/'item_shapes.py').read_bytes()).hexdigest(),'source_count':len(rows),'warm_repeats':3,
     'p50_ms':float(np.quantile(times,.50,method='higher')),'p95_ms':float(np.quantile(times,.95,method='higher')),
     'caps':{str(k):dict(matches=m,proposals=p,refs=g,misses=g-m,unmatched=p-m,label_relative_precision=m/max(1,p),label_relative_recall=m/max(1,g),label_relative_f1=2*m/max(1,p+g)) for k,(m,p,g) in metrics.items()}}
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True,type=Path);a=ap.parse_args();evaluate(a.out)
