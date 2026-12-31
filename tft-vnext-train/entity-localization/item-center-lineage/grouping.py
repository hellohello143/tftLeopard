"""Exact source-local score-lattice center groups with fixed size alternatives."""
import sys,re
from pathlib import Path
from collections import defaultdict
import numpy as np
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'item-nms-ablation'))
from ablation import pool
from proposals import ious

def center_key(box,size):
    sw,sh=size;w=704;h=round(w*sh/sw);l,t,r,b=box
    if l+r!=2*((l+r)//2) or t+b!=2*((t+b)//2):raise ValueError('expected integer lattice anchor')
    x=(l+r)//2;y=(t+b)//2
    return (x,y,round(x*sw/w),round(y*sh/h))
def project(b,size):
    sw,sh=size;w=704;h=round(w*sh/sw)
    return [int(round(k*s)) for k,s in zip(b,(sw/w,sh/h,sw/w,sh/h))]
def row(c,size):
    score,b=c
    return dict(source_item_like_xyxy=project(b,size),ranking_score=score,identity=None,equipped=None,holder_id=None,status='unreviewed_candidate')
def kept(cand,cap=None):
    out=[];boxes=[]
    for x in cand:
        b=x[1]
        if boxes and np.any(ious(b,np.asarray(boxes))>.20):continue
        boxes.append(b);out.append(x)
        if cap is not None and len(out)>=cap:break
    return out
def group_candidates(cand,size,source_sha,group_cap):
    if not isinstance(source_sha,str) or not re.fullmatch('[a-f0-9]{64}',source_sha):raise ValueError('exact source digest required')
    if type(group_cap) is not int or not 1<=group_cap<=64:raise ValueError('group cap outside 1..64')
    bykey=defaultdict(list)
    for c in cand:bykey[center_key(c[1],size)].append(c)
    groups=[];seen=set();prev=[]
    # Preserve all actual suppression decisions, even a non-leading retained box at already seen center.
    for c in cand:
        b=c[1]
        if prev and np.any(ious(b,np.asarray(prev))>.20):continue
        prev.append(b);key=center_key(b,size)
        if key in seen:continue
        seen.add(key);primary=row(c,size);alternatives=[primary]
        for a in bykey[key]:
            q=row(a,size)
            if q['source_item_like_xyxy']!=primary['source_item_like_xyxy']:
                alternatives.append(q);break
        groups.append(dict(source_sha256=source_sha,normalized_anchor=list(key[:2]),native_anchor=list(key[2:]),alternatives=alternatives,status='unreviewed_alternative_size_group',identity=None,equipped=None,holder_id=None))
        if len(groups)>=group_cap:break
    return groups
def run(im,source_sha,group_cap=64):return group_candidates(pool(im),im.size,source_sha,group_cap)
