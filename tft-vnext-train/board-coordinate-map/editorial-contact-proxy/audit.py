"""Replay existing frozen body/contact labels; no row-level outputs."""
from pathlib import Path
from PIL import Image
from scipy.optimize import linear_sum_assignment
import hashlib,json,sys
import numpy as np
P=Path(__file__).resolve().parent
B=P.parent
S=B.parent/'modern-global-acquisition'
E=B.parent/'entity-localization'
sys.path[:0]=[str(B),str(E/'thumbnail-ridges-fast')]
from board_coordinates import polygon_margin
from fast_ridges import locate

def pinned(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('source pin mismatch')
    return raw

def associations(pred,ref):
    a=np.asarray(pred,float).reshape(-1,4);b=np.asarray(ref,float).reshape(-1,4)
    if len(a)==0 or len(b)==0:return {}
    inter=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
    union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-inter
    q=inter/np.maximum(union,1e-12);ok=q>=.5
    i,j=linear_sum_assignment(ok*(min(ok.shape)+1+q),maximize=True)
    return {int(k):int(l) for l,k in zip(i,j) if ok[l,k]}

def point(box,bottom=False):
    x,y,X,Y=box
    return [(x+X)/2,Y-1 if bottom else (y+Y)/2]

def pad(point,quads,r):
    if point is None:return None
    found=[i for i,q in enumerate(quads) if polygon_margin(q,np.asarray(point,float))>r]
    return found[0] if len(found)==1 else None

def evaluate(points,oracle,quads,ids,err_ids):
    observed=[i for i in err_ids if points[i] is not None]
    stats={'pad_denominator':len(ids),'point_error_denominator':len(observed)}
    if observed:
      dif=np.asarray([points[i] for i in observed])-np.asarray([oracle[i] for i in observed])
      dist=np.linalg.norm(dif,axis=1)
      stats.update(mean_abs_x_px=round(float(np.abs(dif[:,0]).mean()),3),
                   mean_abs_y_px=round(float(np.abs(dif[:,1]).mean()),3),
                   mean_signed_y_px=round(float(dif[:,1].mean()),3),
                   median_euclidean_px=round(float(np.median(dist)),3),
                   max_euclidean_px=round(float(dist.max()),3))
    else:
      stats.update(mean_abs_x_px=None,mean_abs_y_px=None,mean_signed_y_px=None,median_euclidean_px=None,max_euclidean_px=None)
    for r in (8,12):
      hits=[(i,pad(points[i],quads,r)) for i in ids]
      stats[f'r{r}']={'correct':sum(i==j for i,j in hits),'wrong_pad':sum(j is not None and j!=i for i,j in hits),'withheld':sum(j is None for i,j in hits)}
    return stats

def run():
    pinned(P/'PROTOCOL.md','4152de8f5c52c4507ee3a5c8f4801c80096b5e840461975e42e46377d38934b9')
    pinned(E/'thumbnail-ridges-fast/fast_ridges.py','a495b2d2cf390328c20cfc0cf7e74fec25a56e2e8aba045353b521511300e87c')
    m=json.loads(pinned(B/'editorial-bench-control/private/manual-v1.json','1b51fdbbdf67d1a7017e3ef6ed6dce3c7ff9dcda50ccb739d3657f77687b9266'))
    f=next(x for x in json.loads(pinned(S/'PRIVATE-editorial-dec31-blind-manual-v1.json',m['body_freeze_sha256']))['frames'] if x['sha256']==m['source_sha256'])
    src=S/'private'/f['source_file'];pinned(src,m['source_sha256'])
    with Image.open(src) as im:
      assert im.size==(1024,576)
      rgb=im.convert('RGB').resize((640,360),Image.Resampling.BILINEAR)
      predictions=[[round(v*1.6) for v in z['body_xyxy']] for z in locate(rgb,16)]
    refs=[z for z in f['coarse_visible_body_refs'] if z['status']=='visible']
    matches=associations(predictions,[z['roi_xyxy'] for z in refs])
    bench=sorted([i for i,z in enumerate(refs) if z['region']=='bench'],key=lambda i: refs[i]['roi_xyxy'][0])
    oracle=m['foot_support_xy'];assert len(bench)==len(oracle)==7
    BQ=np.array([[[a,404],[b,404],[d,438],[c,438]] for a,b,c,d in m['bench_quad_xyxy_at_404_438']],float)
    manual=[refs[i]['roi_xyxy'] for i in bench]
    pred=[predictions[matches[i]] if i in matches else None for i in bench]
    matched=[i for i,q in enumerate(pred) if q is not None]
    arms={'approx_support_oracle':oracle,
          'manual_center':[point(b) for b in manual],
          'manual_bottom':[point(b,True) for b in manual],
          'machine_center':[point(b) if b is not None else None for b in pred],
          'machine_bottom':[point(b,True) if b is not None else None for b in pred]}
    result=dict(scope='same disclosed prelaunch editorial image; seven approximate support references, no anatomical contact or stationarity/ownership proof, shared prior hand-traced geometry; no accuracy generalization',candidate_count=len(predictions),all_visible_refs=len(refs),all_matched=len(matches),bench_approx_support_refs=7,bench_matched=len(matched),machine_actual_contact_marker=False,arms={},qualification=False,switch_default=False)
    for name,idx in [('all',list(range(7))),('conservative', [0,4])]:
      err=[i for i in matched if i in idx]
      result['arms'][name]={k:evaluate(v,oracle,BQ,idx,err) for k,v in arms.items()}
      result['arms'][name]['manual_only_full_reference_comparison']={k:evaluate(v,oracle,BQ,idx,idx) for k,v in arms.items() if k.startswith('manual')}
    return result
if __name__=='__main__': print(json.dumps(run(),indent=2,sort_keys=True))
