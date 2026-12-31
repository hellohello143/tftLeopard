"""Exact arbitrary-token CTC forward marginal and unconstrained diagnostic shortlist."""
from __future__ import annotations
import numpy as np
import math
NEG=-float('inf')

def normalize(p):
    p=np.asarray(p,dtype=np.float64)
    if p.ndim!=2 or not p.size or p.shape[1]<2 or not np.isfinite(p).all() or (p<0).any():raise ValueError('nonnegative finite timestep posteriors required')
    den=p.sum(axis=1,keepdims=True)
    if (den<=0).any():raise ValueError('posterior row has no mass')
    return p/den

def ln(p):
    p=np.asarray(p);r=np.full(p.shape,NEG,dtype=np.float64);np.log(p,out=r,where=p>0);return r

def collapse(ids):
    out=[];prev=None
    for i in ids:
        i=int(i)
        if i!=0 and i!=prev:out.append(i)
        prev=i
    return tuple(out)

def logp_exact(logp,target):
    """log(sum over every path collapsing to target), given normalized log posts."""
    y=tuple(map(int,target));T,C=logp.shape
    if any(i<=0 or i>=C for i in y):raise ValueError('target tokens must be nonblank valid IDs')
    if not y:return float(logp[:,0].sum())
    if len(y)+sum(a==b for a,b in zip(y,y[1:]))>T:return NEG
    ext=np.zeros(2*len(y)+1,dtype=np.int64);ext[1::2]=y
    alpha=np.full(len(ext),NEG);alpha[0]=logp[0,0];alpha[1]=logp[0,y[0]]
    skip=(ext[2:]!=0)&(ext[2:]!=ext[:-2])
    for n in range(1,T):
        prev=alpha.copy()
        alpha[1:]=np.logaddexp(prev[1:],prev[:-1])
        alpha[2:]=np.logaddexp(alpha[2:],np.where(skip,prev[:-2],NEG))
        alpha+=logp[n,ext]
    return float(np.logaddexp(alpha[-1],alpha[-2]))

def greedy(raw):
    a=raw.argmax(axis=1);probs=raw[np.arange(len(a)),a]
    keep=(a!=0)&np.r_[True,a[1:]!=a[:-1]]
    return collapse(a),float(probs[keep].mean()) if keep.any() else 0.,a

def shortlist(logp,width=4,top=5):
    """Unconstrained approximate candidate discovery. No promise of global MAP."""
    beam={(): (0.,NEG)}
    for row in logp:
        n=min(top,len(row)-1)
        idx=np.argpartition(-row[1:],n-1)[:n]+1
        # Stable tie-break in the already bounded selected set.
        ids=set(map(int,idx));ids.update(k[-1] for k in beam if k)
        new={}
        def add(k,blank,v):
            if v==NEG:return
            a,b=new.get(k,(NEG,NEG));new[k]=(float(np.logaddexp(a,v)),b) if blank else (a,float(np.logaddexp(b,v)))
        for k,(pb,pnb) in beam.items():
            total=float(np.logaddexp(pb,pnb));add(k,True,total+row[0])
            for i in sorted(ids):
                if k and i==k[-1]:
                    add(k,False,pnb+row[i]);add(k+(i,),False,pb+row[i])
                else:add(k+(i,),False,total+row[i])
        beam=dict(sorted(new.items(),key=lambda kv:(-float(np.logaddexp(*kv[1])),kv[0]))[:width])
    return list(beam)

def diagnostic(raw):
    p=normalize(raw);lp=ln(p);g,mean,idx=greedy(raw)
    beam=shortlist(lp);cand=set(beam)|{g,()};mass={t:logp_exact(lp,t) for t in cand}
    # Explicit finite disjoint event set; remainder includes unlisted legal,
    # illegal and unknown outputs. Never normalize onto candidates.
    s=math.fsum(math.exp(v) for v in mass.values())
    if s>1+1e-9:raise ArithmeticError('disjoint CTC mass exceeds one')
    alts=[v for t,v in mass.items() if t!=g];mx=max(alts,default=NEG)
    return {'greedy':g,'mean':mean,'greedy_log_mass':mass[g],'greedy_log_path':float(lp[np.arange(len(idx)),idx].sum()),'blank_log_mass':mass[()], 'residual':max(0.,1.-s),'best_other_log_mass':mx,'shortlist_disagreement':mx>mass[g]+1e-12,'candidate_count':len(cand)},lp
