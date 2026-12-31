"""Retained item-like proposal stage loss; private source scope only; aggregate result."""
import hashlib,json
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from trace_item import trace
from item_shapes import item_shapes
P=Path(__file__).resolve().parent;E=P.parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def assess(boxes,refs,center=False):
    b=np.asarray(refs,dtype=float).reshape(-1,4);n=len(b);valid=np.zeros(n,bool);gather=[]
    for begin in range(0,len(boxes),32768):
        a=np.asarray(boxes[begin:begin+32768],dtype=float).reshape(-1,4)
        if center:
            dist=np.linalg.norm((a[:,:2]+a[:,2:])[:,None]*.5-(b[:,:2]+b[:,2:])[None,:]*.5,axis=2)
            good=dist<=6.;q=np.where(good,1.-dist/6.,0.)
        else:
            overlap=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
            union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-overlap
            iou=overlap/np.maximum(union,1.);good=iou>=.5;q=np.where(good,iou,0.)
        valid|=good.any(axis=0);sel=good.any(axis=1)
        if sel.any():gather.append((good[sel],q[sel]))
    if not gather:return 0,valid
    good=np.concatenate([z[0] for z in gather]);q=np.concatenate([z[1] for z in gather])
    i,j=linear_sum_assignment(good*(min(good.shape)+1+q),maximize=True)
    return int(good[i,j].sum()),valid
def tags(r):
    boxes=np.asarray([q['bbox_xyxy_half_open'] for q in r],float).reshape(-1,4);wh=boxes[:,2:]-boxes[:,:2];small=wh.min(1);ratio=wh.max(1)/small
    adjacent=np.asarray([q['holder_relation_status']=='approximate_adjacency_candidate_not_verified' for q in r],bool)
    return dict(adjacent_candidate=adjacent,relation_unknown=~adjacent,min_lt12=small<12,min_12_lt24=(small>=12)&(small<24),min_ge24=small>=24,elongated_gt1_5=ratio>1.5)
def run():
    for l in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=l.split(maxsplit=1)
        if sha((P/path).read_bytes())!=h:raise ValueError('dependency mismatch')
    base=E.parent/'modern-global-acquisition';rows=json.loads((base/'PRIVATE-body-item-sprint-firstreview-frozen.json').read_text())
    assert len(rows)==18 and len({r['source_sha256'] for r in rows})==18
    total={};first={k:Counter() for k in ('iou','center')};n=0
    for r in rows:
        f=base/'private'/r['source_file'];assert sha(f.read_bytes())==r['source_sha256'];refs=r['item_icon_candidates']
        with Image.open(f) as im:
            rgb=im.convert('RGB')
            assert list(rgb.size)==r['source_dimensions']==[1280,720]
            assert all(sha(rgb.crop(q['bbox_xyxy_half_open']).tobytes())==q['crop_rgb_sha256'] for q in refs)
            out,stages=trace(rgb)
            for cap in (16,32,64,128):assert out[:cap]==item_shapes(rgb,cap)
        bb=[q['bbox_xyxy_half_open'] for q in refs];n+=len(bb);cats=tags(refs);old={k:np.ones(len(bb),bool) for k in first}
        for name,boxes in stages.items():
            a=total.setdefault(name,dict(coordinates_or_candidates=0,iou_matches=0,center_matches=0,iou_exists=0,center_exists=0,subsets={}))
            a['coordinates_or_candidates']+=len(boxes)
            for metric in first:
                m,exists=assess(boxes,bb,metric=='center');a[metric+'_matches']+=m;a[metric+'_exists']+=int(exists.sum())
                assert not np.any(exists&~old[metric]);first[metric][name]+=int((old[metric]&~exists).sum());old[metric]=exists
                for group,mask in cats.items():
                    s=a['subsets'].setdefault(group,dict(refs=0,iou_compatible=0,center_compatible=0))
                    if metric=='iou':s['refs']+=int(mask.sum())
                    s[metric+'_compatible']+=int((mask&exists).sum())
        for metric in first:first[metric]['survives_cap16']+=int(old[metric].sum())
    return dict(scope='Retrospective prior 18 nonqualifying development sources, 167 selected item-like region boxes, exact frozen shape proposal stage parity. First two stages hypothetical geometry search coordinates not actual predictions. IoU>=.5 and center within6px separate cardinality; subset compatibility is per-reference existence, not exhaustive precision or occupancy. No training, canonical identity or owner.',frames=len(rows),selected_item_like_refs=n,stages=total,first_absence_per_reference={k:dict(v) for k,v in first.items()})
if __name__=='__main__':print(json.dumps(run(),indent=2))
