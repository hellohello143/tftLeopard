"""Opt-in exact component lineage dedup for two already-valid adaptive pairs."""
from pathlib import Path
import time
import numpy as np
from scipy.ndimage import label,find_objects
import lowres_gold_adaptive_candidate as old
F=old.F
def threshold_fields(a):
    g=a.mean(2);q5,q90=np.quantile(g,[.12,.92])
    if q90-q5<18:return []
    th=sorted(set([max(77,float(q5+.44*(q90-q5))),max(95,float(q5+.60*(q90-q5))),105]))
    out=[]
    for t in th:
        ids,n=label(g>=t,structure=np.ones((3,3),np.uint8));out.append((t,ids,find_objects(ids)))
    return out
def one_lineage(fields,boxes,offset,chroma=None,pixels=None):
    """Match exact frozen source boxes to monotone connected-component masks.
    The complete lower-threshold component must have exactly one upper
    threshold child, including fragments rejected by candidate shape gates.
    """
    matches=[]
    for index,q in enumerate(boxes):
        m=[]
        for thresh,ids,sl in fields:
            for j,s in enumerate(sl,1):
                if s is None:continue
                yy,xx=s
                if (xx.start+offset[0],yy.start+offset[1],xx.stop+offset[0],yy.stop+offset[1])==tuple(q):
                    if chroma is not None:
                        if pixels is None:raise ValueError('component evidence requires original pixels')
                        rgb=pixels[ids==j]
                        measured=[float((rgb[:,0]-rgb[:,2]).mean()),float((rgb[:,1]-rgb[:,2]).mean())]
                        if measured!=chroma[index]:continue
                    m.append((thresh,ids,j))
        matches.append(m)
    if len(matches)!=2 or any(not m for m in matches):return False
    # The previous candidate did not retain which threshold selected its
    # component. Do not choose a convenient matching threshold witness:
    # every bbox+chroma-compatible witness pair must prove the same lineage.
    for a in matches[0]:
        for b in matches[1]:
            lo,hi=sorted((a,b),key=lambda x:x[0])
            if lo[0]>=hi[0]:return False
            low=lo[1]==lo[2];high=hi[1]==hi[2]
            if not (0<int(high.sum())<int(low.sum()) and not np.any(high&~low)):return False
            children=set(map(int,np.unique(hi[1][low])))-{0}
            if children!={hi[2]}:return False
    return True
def eligible(im,pan,q):
    if im.mode!='RGB' or im.size!=(640,360) or len(q)!=2:return False
    a,b=q
    if a['roi']!=b['roi'] or a['guard_roi']!=b['guard_roi']:return False
    ox,oy=pan;left=max(0,ox+193);right=min(640,ox+250);top=max(0,oy-14);bottom=min(360,oy+14)
    if not(0<=left<right<=640 and 0<=top<bottom<=360):return False
    pix=np.asarray(im.crop((left,top,right,bottom)),dtype=np.int16)
    return one_lineage(threshold_fields(pix),[a['coin_roi'],b['coin_roi']],(left,top),[a['source_coin_chroma'],b['source_coin_chroma']],pix) if 'source_coin_chroma' in a and 'source_coin_chroma' in b else False
def predict(im):
    t=time.perf_counter_ns();z=old.predict(im);audit={'lineage_attempted':False,'lineage_verified':False,'numeric_views':0}
    if z['status']!='research_candidate_only' or not z.get('panel_eligible') or z['fields'][F]['value'] is not None:return z,audit
    pan=z['panel_geometry_source_origin_xy'];q=old.adaptive_coin_pairs(im,{'panel_origin_xy':pan})
    if len(q)!=2:return z,audit
    audit['lineage_attempted']=True
    if not eligible(im,pan,q):return z,audit
    audit['lineage_verified']=True;f=z['fields'][F]
    prior={a.get('readback',{}).get('value') for a in f['attempts'] if a.get('readback',{}).get('value') is not None}
    r=old.v2.local_views(im,q[0]['roi'],F,q[0]['guard_roi']);audit['numeric_views']=r['pp_inferences']
    value=r['value']
    if prior and prior!={value}:r['value']=None
    record=q[0]|{'source':'same_nested_coin_component_identical_token','readback':r,'eligible':True,'attempted':True,'component_lineage_coin_boxes':[p['coin_roi'] for p in q]}
    f['attempts'].append(record)
    if r['value'] is not None:f.update(value=r['value'],roi=q[0]['roi'],reason='same_nested_coin_component_identical_token')
    z['elapsed_ms']=(time.perf_counter_ns()-t)/1e6
    return z,audit
