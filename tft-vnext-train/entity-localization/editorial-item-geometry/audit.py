"""Source-bound item-like geometry diagnostic, no semantic labels or inference."""
from pathlib import Path
import hashlib,json,sys,time
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';F=E/'fast-region-proposals'
sys.path.insert(0,str(F))
from item_shapes import item_shapes

def pin(p,h):
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError("frozen bytes changed")
    return raw

def count(pred,ref,center=False):
    a=np.asarray(pred,dtype=float).reshape(-1,4);b=np.asarray(ref,dtype=float).reshape(-1,4)
    if not len(a) or not len(b):return 0
    if center:
        d=np.linalg.norm((a[:,:2]+a[:,2:])[:,None]*.5-(b[:,:2]+b[:,2:])[None,:]*.5,axis=2)
        good=d<=6.;q=np.maximum(0.,1-d/6)
    else:
        inter=np.maximum(0.,np.minimum(a[:,None,2:],b[None,:,2:])-np.maximum(a[:,None,:2],b[None,:,:2])).prod(2)
        union=(a[:,2:]-a[:,:2]).prod(1)[:,None]+(b[:,2:]-b[:,:2]).prod(1)[None,:]-inter
        q=inter/np.maximum(union,1e-12);good=q>=.5
    i,j=linear_sum_assignment(good*(min(good.shape)+1+q),maximize=True)
    return int(good[i,j].sum())

def run():
    pin(F/'item_shapes.py','bd3e68035d8008ee863839713b7e94e7dfb912f880de28874040ed2ac359f0e1')
    pin(F/'proposals.py','72f1f8b7ca9afeddb25158bde7d3eb0076fdd8b219a6d4c73b529e61ea0d1342')
    legacy=json.loads(pin(S/'PRIVATE-body-item-sprint-firstreview-frozen.json','2e6a86c1ce4eda6eea1a35bc993cdf2aab2fd4bedec54ad36c273d3f9d0d1010'))
    assert len(legacy)==18; legacy_hashes={z['source_sha256'] for z in legacy}
    review=json.loads(pin(P/'private/frozen-review-v1.json','9a8bb3a1f3cacbddc2617f2ec4ea83a3f868e34dcd65a278f9dc1015f5a809df'))
    sources=json.loads(pin(S/'PRIVATE-editorial-dec31-manifest.json','081ecb0d13a776409b6fde0486f09b32e8f9556c73173ef015e222475cce7af8'))
    srcs={z['file']:z for z in sources['new_sources']}
    assert len(review['frames'])==len(srcs)==4
    totals={};caps=(16,32,64,128)
    for f in review['frames']:
      h=f['sha256'];assert h not in legacy_hashes and h==srcs[f['source_file']]['content_sha256']
      path=S/'private'/f['source_file'];pin(path,h)
      sets={k:[] for k in ('primary_visible_all','world_visible','panel_visible','partial_only','visible_plus_partial')}
      assert f['item_identity'] is None and f['holder'] is None and f['equipped'] is None
      for g in f['group_boxes']:
        panel=g.get('panel',False)
        for field in ('visible','partial'):
          for q in g[field]:
            l,t,r,b=q;assert 0<=l<r<=1024 and 0<=t<b<=576
            sets['visible_plus_partial'].append(q)
            if field=='partial':sets['partial_only'].append(q)
            else:
              sets['primary_visible_all'].append(q)
              sets['panel_visible' if panel else 'world_visible'].append(q)
      with Image.open(path) as im:
        assert im.size==(1024,576)
        rgb=im.convert('RGB')
        baseline=item_shapes(rgb,128)
        for cap in caps:
          a=totals.setdefault(str(cap),dict(proposals=0,subsets={},times_ms=[]))
          out=item_shapes(rgb,cap);assert out==baseline[:cap]
          assert all(z['identity'] is None and z['equipped'] is None and z['holder_id'] is None for z in out)
          pred=[z['source_item_like_xyxy'] for z in out]
          a['proposals']+=len(pred)
          for _ in range(3):
            t=time.perf_counter();out2=item_shapes(rgb,cap)
            a['times_ms'].append((time.perf_counter()-t)*1000);assert out2==out
          for k,ref in sets.items():
            v=a['subsets'].setdefault(k,dict(references=0,iou_matches=0,center_matches=0))
            v['references']+=len(ref); v['iou_matches']+=count(pred,ref);v['center_matches']+=count(pred,ref,True)
    for a in totals.values():
      v=a['subsets']['primary_visible_all'];a['iou_unmatched_proposals_unknown']=a['proposals']-v['iou_matches'];a['center_unmatched_proposals_unknown']=a['proposals']-v['center_matches']
      times=a.pop('times_ms');a.update(warmed_calls=len(times),median_ms=round(float(np.median(times)),3),p95_ms=round(float(np.percentile(times,95)),3))
    return dict(scope='4 disclosed publisher-resized 1024x576 Set19 prelaunch stills; same conservative creator/unknown session; new partial per-square item-like geometry manual approximate; not independent/current-live; no known item/holder/equipment identity',frames=4,old_item_audit_exact_source_overlap=0,verified_identity_refs=0,verified_holder_refs=0,verified_equipped_refs=0,qualification=False,changed_default=False,caps=totals)
if __name__=='__main__':print(json.dumps(run(),indent=2))
