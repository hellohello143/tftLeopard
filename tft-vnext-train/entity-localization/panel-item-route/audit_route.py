"""Actual disclosed geometry replay of fixed route; no private row export."""
from pathlib import Path
import json,hashlib,time,sys
from PIL import Image
import numpy as np
from panel_route import panel_proposals
P=Path(__file__).resolve().parent;E=P.parent;S=E.parent/'modern-global-acquisition';F=E/'fast-region-proposals';IL=E.parent/'item-localization'
sys.path.insert(0,str(F))
from item_shapes import item_shapes
sys.path.insert(0,str(E/'editorial-item-geometry'))
from audit import count as match_count
def pin(p,d):
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=d:raise ValueError('dependency mismatch')
    return raw
def time_summary(vals):
    return dict(calls=len(vals),median_ms=round(float(np.median(vals)),3),p95_ms=round(float(np.percentile(vals,95)),3))
def run():
    for loc,want in [(IL/'slot_discovery.py','0e02544d04ac514ba9f669e2156768233376666bf80e0c47755f7054884a5d7b'),(IL/'item_localize.py','bcbc494913547befa6dca0f05d1006c4e624805aae79ca1d7ad3e47ad874ef5f'),(F/'item_shapes.py','bd3e68035d8008ee863839713b7e94e7dfb912f880de28874040ed2ac359f0e1'),(F/'proposals.py','72f1f8b7ca9afeddb25158bde7d3eb0076fdd8b219a6d4c73b529e61ea0d1342')]:pin(loc,want)
    f=json.loads(pin(P/'private/frozen-input.json','726993b4264e9af3757d7466fa3d4e486f26a57b21bfc0e2bdecfbe0ce5d2a26'))
    prior=json.loads(pin(S/'private/luna-twitch-phoenixaa-items/PRIVATE-consensus-phoenixaa-review.json',f['prior_consensus_sha']))
    old=next(r for r in prior['rows'] if 'selected_panel' in r)
    pin(S/'private'/old['source_dir']/old['source_file'],old['source_sha256'])
    oldpanel=old['selected_panel'];L,T,R,B=oldpanel['panel_outer_xyxy'];x,y,X,Y=oldpanel['panel_item_squares_xyxy']
    assert round(((X-x)/oldpanel['panel_item_icon_count'])/(R-L),1)==.3
    assert .45<=(y-T)/(B-T)<=(Y-T)/(B-T)<=.75
    ref=json.loads(pin(E/'editorial-item-geometry/private/frozen-review-v1.json',f['prior_geometry_truth_sha']))
    by={z['sha256']:z for z in ref['frames']};assert len(by)==len(f['frames'])==4
    stats={k:dict(proposals=0,subsets={}) for k in ('world_unchanged','panel_route_only','world_plus_panel')}
    times={'world':[],'combined':[],'panel_positive_only':[],'combined_positive_only':[]}
    pos=neg=0
    for row in f['frames']:
      h=row['source_sha256'];assert h!=old['source_sha256'] and h in by
      r=by[h];assert row['source_file']==r['source_file']
      path=S/'private'/row['source_file'];pin(path,h)
      refs={k:[] for k in ('visible_all','world_visible','panel_visible','partial_only')}
      for g in r['group_boxes']:
        refs['partial_only']+=g['partial']; refs['visible_all']+=g['visible'];refs['panel_visible' if g.get('panel',False) else 'world_visible']+=g['visible']
      with Image.open(path) as im:
        assert im.size==tuple(row['size']);rgb=im.convert('RGB')
        world=item_shapes(rgb,64);panel=panel_proposals(rgb,row)
        positive=row['panel_state']=='reviewed_visible_outer_panel'
        if positive:
          pos+=1
          for _ in range(12):
            t=time.perf_counter();p=panel_proposals(rgb,row);times['panel_positive_only'].append((time.perf_counter()-t)*1000);assert p==panel
        else:
          neg+=1;assert panel==[]
        for i in range(3):
          for arm in (('world','combined') if i%2==0 else ('combined','world')):
            t=time.perf_counter();w=item_shapes(rgb,64)
            pp=panel_proposals(rgb,row) if arm=='combined' else []
            dur=(time.perf_counter()-t)*1000;times[arm].append(dur)
            assert w==world
            if arm=='combined':
              assert pp==panel
              if positive:times['combined_positive_only'].append(dur)
        for k,out in [('world_unchanged',world),('panel_route_only',panel),('world_plus_panel',world+panel)]:
          a=stats[k];a['proposals']+=len(out)
          assert all(z['identity'] is None and z['equipped'] is None and z['holder_id'] is None for z in out)
          pred=[z['source_item_like_xyxy'] for z in out]
          for n,boxes in refs.items():
            v=a['subsets'].setdefault(n,dict(references=0,iou_matches=0,center_matches=0))
            v['references']+=len(boxes);v['iou_matches']+=match_count(pred,boxes);v['center_matches']+=match_count(pred,boxes,True)
    for a in stats.values():
        v=a['subsets']['visible_all'];a['unmatched_iou_unknown']=a['proposals']-v['iou_matches']
    return dict(scope='one actual visible reviewed outer panel on four already-disclosed 1024x576 Set19 prelaunch development rasters; old distinct creator outer-panel size prior; no semantic or live qualification',positive_panel=pos,no_verified_panel=neg,world_cap=64,panel_cap=8,arms=stats,timing={k:time_summary(v) for k,v in times.items()},qualified=False,default_changed=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
