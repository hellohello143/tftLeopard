"""Generated-only learned slot-geometry support classifier; experimental.

Use only after caller supplies approximate item-containing region and noisy size.
No item ID, occupancy, slot completeness, or owner labels. Scores are not
calibrated game-state probabilities. Zero threshold prior lattice is
proposal generation, not a claim that geometry is verified.
"""
import numpy as np
from PIL import Image

CFG=(.15,.08,.045)
RELAXED=(.15,.08,0.)
MAX_CANDIDATES=12
FEATURE_VERSION="rail-support-1"

def _resize_context(rgb,box):
    H,W=rgb.shape[:2];x,y,X,Y=map(float,box);w=X-x;h=Y-y
    x0=max(0,round(x-w*.25));y0=max(0,round(y-h*.25))
    x1=min(W,round(X+w*.25));y1=min(H,round(Y+h*.25))
    if x1<=x0 or y1<=y0:return None
    # Pad out-of-frame with edge pixels rather than implicitly moving
    # the square inside the normalized ROI.
    want=(round(x-w*.25),round(y-h*.25),round(X+w*.25),round(Y+h*.25))
    a=rgb[y0:y1,x0:x1]
    pad=((y0-want[1],want[3]-y1),(x0-want[0],want[2]-x1),(0,0))
    if any(v for pair in pad for v in pair):a=np.pad(a,pad,mode="edge")
    return np.asarray(Image.fromarray(a).resize((36,36),Image.Resampling.BILINEAR),dtype=np.float32)/255

def features(rgb,box,roi,size,score,route):
    a=_resize_context(rgb,box)
    if a is None:return None
    x,y,X,Y=box;w=X-x;h=Y-y
    inner=a[6:30,6:30];core=a[10:26,10:26]
    gray=a.mean(2);sat=a.max(2)-a.min(2)
    magx=np.abs(np.diff(a,axis=1)).mean(2);magy=np.abs(np.diff(a,axis=0)).mean(2)
    w_roi=roi[2]-roi[0];h_roi=roi[3]-roi[1];vert=h_roi>w_roi
    f=[float(route),score,w/max(1,size),h/max(1,size),
       ((x+X)/2-roi[0])/max(1,w_roi),((y+Y)/2-roi[1])/max(1,h_roi),
       w_roi/max(1,size),h_roi/max(1,size),float(vert),float(gray.std()),float(sat.mean()),
       float(magx.mean()),float(magy.mean()),float(np.mean(np.abs(inner-core.mean((0,1)))))]
    sides=(a,a[::-1],a.transpose(1,0,2),a.transpose(1,0,2)[::-1])
    strength=[];outline=[]
    for v in sides:
        strip=v[:13,6:30]
        # Sample actual visible edge support independently of predicted rail spacing.
        g=np.abs(np.diff(strip,axis=0)).mean(2)
        band=g[3:9];peak=band.max(0);near=band.mean(0)
        outer=strip[1:4].mean(0);border=strip[5:8].mean(0);inside=strip[9:12].mean(0)
        oi=np.abs(outer-inside).mean(1)
        # Paired outer-to-border and border-to-inner transition; a flat
        # rectangle or occluder often has one transition but lacks a rim.
        rim=np.minimum(np.abs(outer-border).mean(1),np.abs(inside-border).mean(1))
        lum_outer=outer.mean(1);lum_border=border.mean(1);lum_inside=inside.mean(1)
        strength.append(float(peak.mean()));outline.append(float(rim.mean()))
        f.extend([float(peak.mean()),float(peak.std()),float(np.quantile(peak,.25)),
                  float(near.mean()),float((peak>.03).mean()),float((peak>.06).mean()),
                  float(oi.mean()),float(rim.mean()),float(rim.std()),
                  float((lum_border-np.maximum(lum_outer,lum_inside)).mean()),
                  float((lum_border-np.minimum(lum_outer,lum_inside)).mean()),
                  float((rim/(oi+.015)).mean())])
    f.extend([min(strength),max(strength),float(np.std(strength)),min(outline),max(outline),
              float(np.mean(outline))])
    return np.asarray(f,dtype=np.float32)

def candidates(rgb,roi,size,discover,prior):
    groups=(prior(rgb,roi,size,cfg=RELAXED),discover(rgb,roi,size))
    entries=[];vectors=[]
    for route,items in enumerate(groups):
        for it in items:
            box=it["hint_xyxy"];score=float(it["geometric_edge_score"])
            f=features(rgb,box,roi,size,score,route)
            if f is not None and np.isfinite(f).all():
                entries.append((it,route));vectors.append(f)
    return entries,np.stack(vectors) if vectors else np.empty((0,68),dtype=np.float32)

def select(entries,probabilities,threshold,iou):
    """Independent supported-edge classifier threshold then deterministic NMS."""
    out=[]
    for k in sorted(range(len(entries)),key=lambda i:(-float(probabilities[i]),i)):
        if probabilities[k]<threshold:break
        item,route=entries[k];box=item["hint_xyxy"]
        if any(iou(box,o["hint_xyxy"])>.4 for o in out):continue
        out.append(dict(item,supported_geometry_score=float(probabilities[k]),
                        hint_id=f"supported-rail:{len(out):02d}",support_route="relaxed_lattice" if route==0 else "edge",
                        geometry_verified=False,slot_kind="unknown",owner_candidate_ids=[],owner_relation_evidenced=False))
        if len(out)>=MAX_CANDIDATES:break
    return out
