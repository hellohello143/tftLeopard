"""Separate learned rejection scoring over frozen V1 candidates. No semantic promotion."""
from pathlib import Path
import sys,numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from item_localize import STATES,features,heuristic_state,clip,iou,roi
from slot_discovery import discover,fixed_grid
def base_batch(rgb,hints,model,cutoff):
    H,W=rgb.shape[:2];raw=[features(rgb,h) for h in hints];idx=[i for i,f in enumerate(raw) if f is not None]
    if idx:
        mat=np.stack([raw[j] for j in idx]);ps=model['classifier'].predict_proba(mat);offsets=model['regressor'].predict(mat);val={j:(p,o) for j,p,o in zip(idx,ps,offsets)}
    else:val={}
    out=[]
    for j,h in enumerate(hints):
        b=h['hint_xyxy'];a=raw[j]
        if a is None:out.append({'hint_id':h['hint_id'],'proposed_state':'unknown','candidate_bbox_xyxy':clip(b,W,H),'scores_synthetic_only':None,'slot_state':'unknown','review_status':'unreviewed_candidate','catalog_id':None,'holder_unit_id':None,'occupancy_complete':False});continue
        p,o=val[j];i=int(np.argmax(p));state=STATES[i] if p[i]>=cutoff else 'unknown';x0,y0,x1,y1=b;w=x1-x0;hh=y1-y0
        box=clip([x0+o[0]*w,y0+o[1]*hh,x0+o[2]*w,y0+o[3]*hh],W,H) if state!='unknown' else clip(b,W,H)
        out.append({'hint_id':h['hint_id'],'proposed_state':state,'candidate_bbox_xyxy':box,'scores_synthetic_only':{k:float(v) for k,v in zip(STATES,p)},'slot_state':'unknown','review_status':'unreviewed_candidate','catalog_id':None,'holder_unit_id':None,'occupancy_complete':False})
    return raw,out

def reject_features(rgb,hint,raw,result,mode):
    if raw is None or result['scores_synthetic_only'] is None:return None
    p=result['scores_synthetic_only'];b=result['candidate_bbox_xyxy'];old=hint['hint_xyxy']
    patch=roi(rgb,b)
    if patch is None:return None
    # Closed-frame edge support, perimeter vs center, texture heterogeneity and regression geometry.
    dx=np.abs(np.diff(patch,axis=1)).mean(2);dy=np.abs(np.diff(patch,axis=0)).mean(2)
    # Search boundary bands: a real slot tends to have coherent sides; not just brightness.
    sides=[dy[:4].mean(),dy[-4:].mean(),dx[:,:4].mean(),dx[:,-4:].mean()]
    center=patch[5:19,5:19];rim=np.concatenate([patch[:4].reshape(-1,3),patch[-4:].reshape(-1,3),patch[4:20,:4].reshape(-1,3),patch[4:20,-4:].reshape(-1,3)])
    area=lambda x:max(0,x[2]-x[0])*max(0,x[3]-x[1])
    g=[*sides,min(sides),max(sides)-min(sides),float(dx[4:-4,4:-4].mean()),float(dy[4:-4,4:-4].mean()),
       float(center.std()),float(rim.std()),float(abs(center.mean()-rim.mean())),float((center.max(2)-center.min(2)).mean()),float((rim.max(1)-rim.min(1)).mean()),
       iou(b,old),area(b)/max(1,area(old)),float(hint.get('geometric_edge_score',0.)),
       float(mode=='edge'),float(mode=='fixed'),float(mode=='hint'),float(mode=='fake')]
    r=[p['empty'],p['occupied'],p['unknown'],float(result['proposed_state']=='empty'),float(result['proposed_state']=='occupied')]
    return np.asarray([*raw,*r,*g],dtype=np.float32)
def candidate_set(rgb,hints,fakes):
    H,W=rgb.shape[:2];groups={}
    truth={h['hint_id']:h for h in hints}
    for h in hints:groups.setdefault(h['container_id'],[]).append(h)
    rows=[(h,'hint',h) for h in hints]+[(h,'fake',None) for h in fakes]
    for gid,hs in groups.items():
        bs=[x['hint_xyxy'] for x in hs]
        sz=float(np.median([x[2]-x[0] for x in bs]));margin=sz*.6
        region=[max(0,min(x[0] for x in bs)-margin),max(0,min(x[1] for x in bs)-margin),min(W,max(x[2] for x in bs)+margin),min(H,max(x[3] for x in bs)+margin)]
        for mode,arr in [('edge',discover(rgb,region,sz,max_candidates=10)),('fixed',fixed_grid(region,sz,max_candidates=10))]:
            for i,h in enumerate(arr):
                h=dict(h,hint_id=f'{gid}:{mode}:{i}',container_id=gid)
                rows.append((h,mode,hs))
    return rows
def target_for(row,result):
    h,mode,truth=row
    if mode=='hint':target=truth
    elif mode=='fake':target=None
    else:
        # Use best actual actual refined proposal match in its supplied container, not expected count.
        target=max(truth,key=lambda t:iou(result['candidate_bbox_xyxy'],t['truth_xyxy']),default=None)
        if target is not None and iou(result['candidate_bbox_xyxy'],target['truth_xyxy'])<.50:target=None
    p=result['proposed_state']
    good=bool(target is not None and target['truth_state'] in ('occupied','empty') and p==target['truth_state'] and iou(result['candidate_bbox_xyxy'],target['truth_xyxy'])>=.50)
    truthstate=target['truth_state'] if target else 'non_slot'
    return int(good),truthstate,target
