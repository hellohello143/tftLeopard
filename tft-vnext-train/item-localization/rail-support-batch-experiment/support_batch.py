"""Exact-batch candidate features for existing rail support classifier."""
import numpy as np
from support import _resize_context, RELAXED

def _batch(a,meta):
    """a: contiguous (N,36,36,3); meta: per-candidate scalar prefix values."""
    inner=a[:,6:30,6:30];core=a[:,10:26,10:26]
    gray=a.mean(3);sat=a.max(3)-a.min(3)
    magx=np.abs(np.diff(a,axis=2)).mean(3);magy=np.abs(np.diff(a,axis=1)).mean(3)
    core_mu=core.mean((1,2))
    f=[meta,gray.std((1,2))[:,None],sat.mean((1,2))[:,None],
       magx.mean((1,2))[:,None],magy.mean((1,2))[:,None],
       np.mean(np.abs(inner-core_mu[:,None,None,:]),axis=(1,2,3))[:,None]]
    sides=(a,a[:,::-1],a.transpose(0,2,1,3),a.transpose(0,2,1,3)[:,::-1])
    strength=[];outline=[]
    for v in sides:
        strip=v[:,:13,6:30]
        g=np.abs(np.diff(strip,axis=1)).mean(3)
        band=g[:,3:9];peak=band.max(1);near=band.mean(1)
        outer=strip[:,1:4].mean(1);border=strip[:,5:8].mean(1);inside=strip[:,9:12].mean(1)
        oi=np.abs(outer-inside).mean(2)
        rim=np.minimum(np.abs(outer-border).mean(2),np.abs(inside-border).mean(2))
        lum_outer=outer.mean(2);lum_border=border.mean(2);lum_inside=inside.mean(2)
        strength.append(peak.mean(1).astype(np.float64));outline.append(rim.mean(1).astype(np.float64))
        f.append(np.column_stack([peak.mean(1),peak.std(1),np.quantile(peak,.25,axis=1),
                                  near.mean(1),(peak>.03).mean(1),(peak>.06).mean(1),
                                  oi.mean(1),rim.mean(1),rim.std(1),
                                  (lum_border-np.maximum(lum_outer,lum_inside)).mean(1),
                                  (lum_border-np.minimum(lum_outer,lum_inside)).mean(1),
                                  (rim/(oi+.015)).mean(1)]))
    strength=np.column_stack(strength);outline=np.column_stack(outline)
    f.append(np.column_stack([strength.min(1),strength.max(1),strength.std(1),outline.min(1),outline.max(1),outline.mean(1)]))
    return np.concatenate(f,axis=1).astype(np.float32)

def candidates_batch(rgb,roi,size,discover,prior):
    groups=(prior(rgb,roi,size,cfg=RELAXED),discover(rgb,roi,size))
    entries=[];contexts=[];meta=[]
    w_roi=roi[2]-roi[0];h_roi=roi[3]-roi[1];vert=h_roi>w_roi
    for route,items in enumerate(groups):
        for it in items:
            box=it["hint_xyxy"];score=float(it["geometric_edge_score"]);a=_resize_context(rgb,box)
            if a is None:continue
            x,y,X,Y=box;w=X-x;h=Y-y
            meta.append([float(route),score,w/max(1,size),h/max(1,size),
                         ((x+X)/2-roi[0])/max(1,w_roi),((y+Y)/2-roi[1])/max(1,h_roi),
                         w_roi/max(1,size),h_roi/max(1,size),float(vert)])
            entries.append((it,route));contexts.append(a)
    if not entries:return [],np.empty((0,68),dtype=np.float32)
    out=_batch(np.stack(contexts),np.asarray(meta,dtype=np.float64))
    valid=np.isfinite(out).all(1)
    return [e for e,ok in zip(entries,valid) if ok],out[valid]
