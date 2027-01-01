"""Opt-in procedural-test lattice proposal for approximate item-container ROIs.

One straight row/column of equal squares with a shared pitch; no catalog ID,
occupancy, holder linkage or completeness claim. Produces geometric hints
only. This is not a full-frame detector.
"""
from __future__ import annotations
import numpy as np

def sat(a):
    return np.pad(np.cumsum(np.cumsum(a,axis=0),axis=1),((1,0),(1,0)))

def rs(I,x,y,X,Y):
    return I[Y,X]-I[y,X]-I[Y,x]+I[y,x]

def discover_lattice(rgb,region,size_hint,max_candidates=12,cfg=(.10,.04,.035)):
    H,W=rgb.shape[:2];x0,y0,x1,y1=[int(np.clip(q,0,c)) for q,c in zip(region,(W,H,W,H))]
    if x1<=x0 or y1<=y0 or size_hint<6:return []
    a=rgb[y0:y1,x0:x1].astype(np.float32)/255
    vertical=a.shape[0]>a.shape[1]
    if vertical:a=a.transpose(1,0,2)
    h,w=a.shape[:2]
    if min(h,w)<7:return []
    gx=np.abs(np.diff(a,axis=1,prepend=a[:,:1])).mean(2);gy=np.abs(np.diff(a,axis=0,prepend=a[:1])).mean(2)
    ix,iy=map(sat,(gx,gy));ig=sat((gx+gy)/2)
    sizes=range(max(6,round(size_hint*.65)),min(h,round(size_hint*1.35))+1)
    best=None
    # Priors selected on new generated development scenes only.
    scale_penalty, margin_penalty, min_slot=cfg
    for s in sizes:
        xx=np.arange(w-s+1)[None,:];yy=np.arange(h-s+1)[:,None]
        X=xx+s;Y=yy+s;strip=max(1,round(s*.085))
        # Both inside and outside of the predicted square edge. Use small
        # strips to tolerate JPEG/resize blur; none outside the admitted ROI.
        left=rs(ix,np.maximum(0,xx-1),yy,np.minimum(w,xx+strip),Y)/(s*(np.minimum(w,xx+strip)-np.maximum(0,xx-1)))
        right=rs(ix,np.maximum(0,X-strip),yy,np.minimum(w,X+1),Y)/(s*(np.minimum(w,X+1)-np.maximum(0,X-strip)))
        top=rs(iy,xx,np.maximum(0,yy-1),X,np.minimum(h,yy+strip))/(s*(np.minimum(h,yy+strip)-np.maximum(0,yy-1)))
        bottom=rs(iy,xx,np.maximum(0,Y-strip),X,np.minimum(h,Y+1))/(s*(np.minimum(h,Y+1)-np.maximum(0,Y-strip)))
        inside=rs(ig,xx+strip,yy+strip,X-strip,Y-strip)/((s-2*strip)**2)
        edge=(left+right+top+bottom)/4+.30*np.minimum.reduce([left,right,top,bottom])-.16*inside
        margin=max(2,round(.65*s))
        by_count={}
        order=0
        for pitch in range(s,s+max(2,round(.5*s))+1):
            nmin=max(2,int(np.ceil((w-2*margin-s)/pitch))+1)
            nmax=min(max_candidates,(w-s)//pitch+1)
            for n in range(nmin,nmax+1):
                extent=s+(n-1)*pitch;remaining=w-extent
                starts=np.arange(max(0,remaining-margin),min(margin,remaining)+1)
                if not starts.size:continue
                pos=starts[:,None]+pitch*np.arange(n)
                by_count.setdefault(n,[]).append((order,pos,margin_penalty*remaining/max(1,w)))
                order+=1
        scale=scale_penalty*abs(s/size_hint-1)
        center=.02*np.abs(np.arange(h-s+1)[:,None]+s/2-h/2)/max(1,s)
        best_size=None
        for n,specs in by_count.items():
            # Combine hypotheses with the same reduction length. Bound arrays
            # to ~0.5M elements per batch (a single oversized hypothesis
            # remains no larger than the baseline's own array).
            limit=max(1,524288//max(1,(h-s+1)*n))
            start=0
            while start<len(specs):
                end=start+1;total=len(specs[start][1])
                while end<len(specs) and total+len(specs[end][1])<=limit:
                    total+=len(specs[end][1]);end+=1
                chunk=specs[start:end]
                if len(chunk)==1:
                    idx,pos,penalty=chunk[0]
                    values=edge[:,pos]
                    fit=values.mean(axis=2)-scale-penalty
                    fit-=center
                    iy0,ix0=np.unravel_index(np.argmax(fit),fit.shape);q=float(fit[iy0,ix0])
                    if best_size is None or q>best_size[0] or (q==best_size[0] and idx<best_size[1]):
                        best_size=(q,idx,int(iy0),pos[ix0].copy(),values[iy0,ix0].copy())
                    start=end
                    continue
                lengths=np.array([len(pos) for _,pos,_ in chunk])
                ends=np.cumsum(lengths)
                positions=np.concatenate([pos for _,pos,_ in chunk],axis=0)
                penalty=np.repeat([p for _,_,p in chunk],lengths)
                values=edge[:,positions]
                fit=values.mean(axis=2)-scale-penalty
                fit-=center
                # Earliest original pitch/count hypothesis wins ties before
                # that hypothesis's original row-major (y,start) argmax.
                colbest=fit.max(0);q=float(colbest.max())
                col=int(np.argmax(colbest))
                spec=int(np.searchsorted(ends,col,side="right"))
                first=0 if spec==0 else int(ends[spec-1])
                last=int(ends[spec])
                local=fit[:,first:last]
                iy0,ix0=np.unravel_index(np.argmax(local),local.shape)
                idx=chunk[spec][0];j=first+int(ix0)
                if best_size is None or q>best_size[0] or (q==best_size[0] and idx<best_size[1]):
                    best_size=(q,idx,int(iy0),positions[j].copy(),values[iy0,j].copy())
                start=end
        if best_size is not None and (best is None or best_size[0]>best[0]):
            q,_,y,pos,scores=best_size
            best=(q,s,y,pos,scores)
    if best is None:return []
    q,s,y,positions,scores=best
    # May return no boxes or only a subset. Never imply a complete rail.
    if float(scores.mean())<min_slot:return []
    result=[]
    for x,score in zip(positions,scores):
        if score<min_slot:continue
        x=int(x);box=[y+x0,x+y0,y+s+x0,x+s+y0] if vertical else [x+x0,y+y0,x+s+x0,y+s+y0]
        result.append({"hint_id":f"lattice-candidate:{len(result):02d}","hint_xyxy":box,
                       "geometric_edge_score":float(score),"slot_kind":"unknown","geometry_verified":False,
                       "owner_candidate_ids":[],"owner_relation_evidenced":False})
    return result
