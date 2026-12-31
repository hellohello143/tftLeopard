"""Frozen pipeline introspection across partial reviewed body geometry. Aggregate only."""
import hashlib,json,sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from trace_ridges import trace
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'thumbnail-ridges-fast'))
from fast_ridges import locate
def sha(raw):return hashlib.sha256(raw).hexdigest()
def geometry_matrix(a,b,center):
    a=np.asarray(a,float).reshape(-1,4);b=np.asarray(b,float).reshape(-1,4)
    if center:
        c=(a[:,:2]+a[:,2:])*.5;d=(b[:,:2]+b[:,2:])*.5
        dist=np.linalg.norm(c[:,None]-d[None,:],axis=2);return dist<=8.,np.maximum(0.,1-dist/8.)
    overlap=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
    union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-overlap
    iou=overlap/np.maximum(union,1.)
    return iou>=.5,iou
def assess(a,b,center=False):
    good,q=geometry_matrix(a,b,center);exists=good.any(axis=0)
    # Drop proposals incompatible with every reference; does not affect max cardinality.
    active=good.any(axis=1);good=good[active];q=q[active]
    if not good.size:return 0,exists
    i,j=linear_sum_assignment(good*(min(good.shape)+1+q),maximize=True)
    return int(good[i,j].sum()),exists
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('dependency mismatch')
    summary={};seen=set()
    for corpus,root in [('arena-skin-review',E.parent),('fresh-board-review',E.parents[1])]:
        rows=json.loads((E/corpus/'private/frozen-reference.json').read_text())['rows'];tot={};loss={k:Counter() for k in ('iou','center')};n=0
        for r in rows:
            path=root/r['file'];digest=sha(path.read_bytes())
            if digest!=r['sha256'] or digest in seen:raise ValueError('invalid or duplicate source')
            seen.add(digest)
            with Image.open(path) as im:
                rgb=im.convert('RGB')
                if rgb.size!=(640,360) or not all(sha(rgb.crop(ref['xyxy']).tobytes())==ref['crop_sha256'] for ref in r['refs']):raise ValueError('changed source crop')
                out,stages=trace(rgb)
                for cap in (8,16,40):
                    if out[:cap]!=locate(rgb,cap):raise ValueError('immutable output mismatch')
            boxes=[x['xyxy'] for x in r['refs']];n+=len(boxes)
            old={k:np.ones(len(boxes),bool) for k in loss}
            for name,bb in stages.items():
                a=tot.setdefault(name,dict(coordinates_or_proposals=0,iou_matches=0,center_matches=0,iou_compatible_references=0,center_compatible_references=0))
                a['coordinates_or_proposals']+=len(bb)
                for k in loss:
                    m,exists=assess(bb,boxes,center=(k=='center'))
                    if np.any(exists&~old[k]):raise ValueError('non-nested compatible-reference ceiling')
                    loss[k][name]+=int((old[k]&~exists).sum());old[k]=exists
                    a[k+'_matches']+=m;a[k+'_compatible_references']+=int(exists.sum())
            for k in loss:loss[k]['survives_cap8']+=int(old[k].sum())
        summary[corpus]=dict(frames=len(rows),selected_partial_refs=n,stage_totals=tot,first_absence_per_reference={k:dict(v) for k,v in loss.items()})
    return dict(scope='Immutable score-map trace; first two stages hypothetical dense/search coordinates, not actual detector emissions. Later stages actual thresholded local maxima, greedy suppression and budget prefixes. Source/annotation hashes, exact retained output parity, no learning/tuning, ten previously reviewed partial diagnostic sources only. First absence by compatible reference existence, not matching member identity. No precision or production accuracy.',corpora=summary)
if __name__=='__main__':print(json.dumps(run(),indent=2))
