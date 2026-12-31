"""Exact local/private replay with aggregate counts; no raw references emitted."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import hashlib,json,sys,time
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from radial import locate,mix,iou
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate as baseline

def sha(data):return hashlib.sha256(data).hexdigest()
def count(boxes,refs,center=False):
    if not boxes or not refs:return 0
    a=np.asarray(boxes,float);b=np.asarray(refs,float)
    if center:
        ac=(a[:,:2]+a[:,2:])*.5;bc=(b[:,:2]+b[:,2:])*.5
        d=np.linalg.norm(ac[:,None]-bc[None,:],axis=2);good=d<=8.;q=np.maximum(0.,1-d/8.)
    else:
        q=np.array([[iou(x,y) for y in refs] for x in boxes]);good=q>=.5
    i,j=linear_sum_assignment(good*(min(q.shape)+1+q),maximize=True)
    return int(good[i,j].sum())
def measure(boxes,refs):
    return dict(refs=len(refs),proposals=len(boxes),iou_hits=count(boxes,refs),center_hits=count(boxes,refs,True))
def run():
    for l in (P/'PROTOCOL.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('lock mismatch '+path)
    summary={};seen=set()
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows']
        tot={};times=defaultdict(list)
        for i,r in enumerate(rows):
            path=root/r['file'];digest=sha(path.read_bytes())
            if digest!=r['sha256'] or digest in seen:raise ValueError('invalid or duplicate source')
            seen.add(digest)
            with Image.open(path) as im:
                rgb=im.convert('RGB')
                if rgb.size!=(640,360) or not all(sha(rgb.crop(ref['xyxy']).tobytes())==ref['crop_sha256'] for ref in r['refs']):raise ValueError('changed source crop')
                rr=baseline(rgb,40);nn=locate(rgb,40,'board_verified')
            refs=[ref['xyxy'] for ref in r['refs']]
            subsets={k:[ref['xyxy'] for ref in r['refs'] if ref.get(f)==v] for k,f,v in [('field','zone_hint','field'),('bench','zone_hint','bench'),('clear','qualifier','clear'),('partial','qualifier','partial')]} if corpus=='arena-skin-review' else {}
            def add(name,cs):
                bb=[x['body_xyxy'] for x in cs];t=tot.setdefault(name,{})
                val=measure(bb,refs)
                for k,v in subsets.items():
                    val[k+'_refs']=len(v);val[k+'_iou_hits']=count(bb,v);val[k+'_center_hits']=count(bb,v,True)
                for k,v in val.items():t[k]=t.get(k,0)+v
            for cap in (8,16):
                expected={'ridge':rr[:cap],'radial':nn[:cap],'hybrid':mix(rr,nn,cap)}
                for arm,cs in expected.items():add(arm+str(cap),cs)
                arms=['ridge','radial','hybrid']
                for rep in range(4):
                    for arm in arms[(i+rep)%3:]+arms[:(i+rep)%3]:
                        t=time.perf_counter()
                        with Image.open(path) as im:
                            if arm=='ridge':cs=baseline(im,cap)
                            elif arm=='radial':cs=locate(im,cap,'board_verified')
                            else:cs=mix(baseline(im,cap),locate(im,40,'board_verified'),cap)
                        if rep:times[arm+str(cap)].append((time.perf_counter()-t)*1000)
                        if cs!=expected[arm]:raise ValueError('unstable outputs '+arm)
            add('ridge_pool40',rr);add('radial_pool40',nn);add('union_pool80',rr+nn)
        for name,row in tot.items():
            row.update(iou_missed=row['refs']-row['iou_hits'],iou_unmatched_proposals=row['proposals']-row['iou_hits'],center_missed=row['refs']-row['center_hits'],center_unmatched_proposals=row['proposals']-row['center_hits'])
            if name in times:
                row.update(p50_ms=round(float(np.median(times[name])),2),p95_ms=round(float(np.percentile(times[name],95)),2),timed_calls=len(times[name]))
        summary[corpus]=dict(frames=len(rows),arms=tot)
    return summary
if __name__=='__main__':print(json.dumps(run(),indent=2))
