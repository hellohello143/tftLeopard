"""Aggregate-only real development scale ablation. Exact source and dependencies pinned."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from size_only import adjust
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';F=E/'fast-region-proposals'
sys.path[:0]=[str(F),str(E/'editorial-item-geometry')]
from item_shapes import item_shapes
from audit import count as match_count
def pin(p,h):
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError('digest mismatch')
    return raw
def pairs(boxes,refs):
    a=np.asarray(boxes,float).reshape(-1,4);b=np.asarray(refs,float).reshape(-1,4)
    if not len(a) or not len(b):return []
    d=np.linalg.norm((a[:,:2]+a[:,2:])[:,None]*.5-(b[:,:2]+b[:,2:])[None,:]*.5,axis=2)
    ok=d<=6;q=np.maximum(0.,1-d/6)
    i,j=linear_sum_assignment(ok*(min(ok.shape)+1+q),maximize=True)
    return [(int(x),int(y)) for x,y in zip(i,j) if ok[x,y]]
def run():
    pin(P/'PROTOCOL.md','bf44dc2b222aed82bef2ed03cb9b484a3af09b32be90de8ae32e26e6cd7c5185')
    pin(F/'item_shapes.py','bd3e68035d8008ee863839713b7e94e7dfb912f880de28874040ed2ac359f0e1')
    pin(F/'proposals.py','72f1f8b7ca9afeddb25158bde7d3eb0076fdd8b219a6d4c73b529e61ea0d1342')
    old=json.loads(pin(S/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010'))
    ref=json.loads(pin(E/'editorial-item-geometry/private/frozen-review-v1.json','9a8bb3a1f3cacbddc2617f2ec4ea83a3f868e34dcd65a278f9dc1015f5a809df'))
    v=json.loads(pin(E/'panel-item-route/private/frozen-input.json','726993b4264e9af3757d7466fa3d4e486f26a57b21bfc0e2bdecfbe0ce5d2a26'))
    panel={r['source_sha256']:r['panel_outer_xyxy'] for r in v['frames']}
    side=[]
    for f in old:
      pin(S/'private'/f['source_file'],f['source_sha256'])
      for z in f['item_icon_candidates']:
        if z['holder_relation_status']=='approximate_adjacency_candidate_not_verified':
          l,t,r,b=z['bbox_xyxy_half_open'];side.append(((r-l)+(b-t))/2/f['source_dimensions'][0])
    assert len(side)==116 and len(old)==18
    Q=np.quantile(side,[.1,.25,.5,.75,.9])
    out={k:dict(subsets={},proposals=0,side_errors=[],edge_errors=[],times_ms=[]) for k in ('unchanged','fixed_prior_median','native_directional')}
    for f in ref['frames']:
      assert f['sha256'] not in {x['source_sha256'] for x in old}
      path=S/'private'/f['source_file'];pin(path,f['sha256'])
      with Image.open(path) as im:
        assert im.size==(1024,576)
        rgb=im.convert('RGB');pix=np.asarray(rgb)
        W,H=rgb.size;sizes=[round(x*W) for x in Q];median=round(Q[2]*W)
        q0=[z['source_item_like_xyxy'] for z in item_shapes(rgb,64)]
        refs={k:[] for k in ('primary_visible','world_visible','panel_visible','partial_only')}
        for g in f['group_boxes']:
          refs['primary_visible']+=g['visible'];refs['panel_visible' if g.get('panel',False) else 'world_visible']+=g['visible'];refs['partial_only']+=g['partial']
        basepairs=pairs(q0,refs['world_visible']);partpairs=pairs(q0,refs['partial_only'])
        for name in out:
          a=out[name]
          if name=='unchanged':q=q0
          else:q=adjust(pix,q0,sizes,median,panel[f['sha256']],'median' if name=='fixed_prior_median' else 'directional')
          a['proposals']+=len(q);assert len(q)==len(q0) and pairs(q,refs['world_visible'])==basepairs and pairs(q,refs['partial_only'])==partpairs
          for key,r in refs.items():
            b=a['subsets'].setdefault(key,dict(references=0,iou_matches=0,center_matches=0));b['references']+=len(r);b['iou_matches']+=match_count(q,r);b['center_matches']+=match_count(q,r,True)
          for i,j in basepairs:
            x=np.array(q[i]);y=np.array(refs['world_visible'][j]);a['side_errors'].append(np.abs((x[2:]-x[:2])-(y[2:]-y[:2])).tolist());a['edge_errors'].append(np.abs(x-y).tolist())
          for _ in range(3):
            t=time.perf_counter()
            w=[z['source_item_like_xyxy'] for z in item_shapes(rgb,64)]
            z=w if name=='unchanged' else adjust(pix,w,sizes,median,panel[f['sha256']],'median' if name=='fixed_prior_median' else 'directional')
            a['times_ms'].append((time.perf_counter()-t)*1000);assert z==q
    for a in out.values():
      err=np.array(a.pop('side_errors'));ed=np.array(a.pop('edge_errors'));tm=a.pop('times_ms')
      a.update(fixed_center_matched_world_pairs=len(err),width_height_mae_px=np.round(err.mean(axis=0),3).tolist(),edge_ltrb_mae_px=np.round(ed.mean(axis=0),3).tolist(),warmed_calls=len(tm),median_ms=round(float(np.median(tm)),3),p95_ms=round(float(np.percentile(tm,95)),3),unmatched_iou_unknown=a['proposals']-a['subsets']['primary_visible']['iou_matches'],partial_full_extent_verified=0)
    return dict(scope='same disclosed prelaunch 4-frame developer family; fixed cap, centers, no rerank; selected approximate body-adjacency-candidate world refs; no real semantics or precision',prior_sources=18,prior_adjacency_candidate_refs=116,prior_normalized_side_quantiles=Q.tolist(),target_visible_world_refs=29,target_panel_refs=3,target_partial_refs=6,arms=out,qualified=False,default_changed=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
