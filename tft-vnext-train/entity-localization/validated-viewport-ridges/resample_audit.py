"""Generated 2560 derivative comparison on older reviewed 1280 source geometry.
Not a genuine 2560 acquisition or independent test."""
import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import sys,io,json,hashlib,time
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from viewport import run
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'fast-region-proposals'));from proposals import ious
def matches(a,b):
    if not a or not b:return 0
    q=np.array([ious(x,b) for x in a]);i,j=linear_sum_assignment((q>=.5)*(max(q.shape)+1+q),maximize=True);return int((q[i,j]>=.5).sum())
def go():
    paths=[E/'native1280-transfer/private/frozen-reference.json',E/'native-scaled-ridges/private/frozen-reference.json'];rows=[]
    # Use earlier already evaluated cohorts only; not fresh validation for a new 2560 source.
    for f in paths:rows+=json.loads(f.read_text())['rows']
    counts={k:dict(frames=0,refs=0,matches=0,proposals=0,ms=[]) for k in ['original1280','artificial2560']}
    parity=0
    for i,r in enumerate(rows):
        p=E.parents[1]/r['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
        with Image.open(io.BytesIO(raw)) as im:
            src=im.convert('RGB');up=src.resize((2560,1440),Image.Resampling.BILINEAR);b=io.BytesIO();up.save(b,format='PNG');ups=b.getvalue()
        gt=[q['xyxy'] for q in r['refs']];pred={}
        for arm,data,w,h,s in [('original1280',raw,1280,720,1),('artificial2560',ups,2560,1440,2)]:
            n=counts[arm]
            for j in range(3):
                t=time.perf_counter();a=run(data,'board_verified',[0,0,w,h]);json.dumps(a,allow_nan=False);dt=(time.perf_counter()-t)*1000
                if j:n['ms'].append(dt)
                else:
                    pred[arm]=[[z/s for z in v['bbox_xyxy_px']] for v in a['candidates']];n['frames']+=1;n['refs']+=len(gt);n['proposals']+=len(pred[arm]);n['matches']+=matches(pred[arm],gt)
        parity+=pred['original1280']==pred['artificial2560']
    for n in counts.values():
        ts=n.pop('ms');n.update(geometry_plus_sha_serialization_p50_ms=round(float(np.median(ts)),1),geometry_plus_sha_serialization_p95_ms=round(float(np.percentile(ts,95)),1))
    return dict(scope='All 12 previously scored 1280 body sources, unchanged original vs artificial 2560 bilinear upsample saved in memory PNG. Original real sources were 1280 only; do not count resulting 2560 derivatives or infer capture-native performance. Boxes mapped back to same 1280 reference coords. Same frozen ridge thresholds, partial body IoU>=.50. Timings include PNG/JPEG decode, SHA and JSON serialization, exclude synthetic resize/encoding. No real 2560 labels, no identity or occupancy.',identical_complete_box_lists=parity,results=counts)
if __name__=='__main__':print(json.dumps(go(),indent=2))
