"""Prior development-only study of explicit physical low-res stage separators."""
import re,collections,json
import numpy as np
from PIL import Image,ImageOps,ImageEnhance
import lowres_source_v32_exact as v32
from eval_stage_crosscheck import datasets
from eval_lowres_dev import down,status,truth
import predictor as fast
import predictor_v2 as pp
F=v32.FIELDS[0]
def dash(crop):
    a=np.asarray(crop.convert('L'),np.float32)/255;h,w=a.shape
    if not(8<=w<=25 and 5<=h<=13):return False
    lo,hi=np.quantile(a,[.1,.95]);
    if hi-lo<.20:return False
    centers=[]
    for frac in (.48,.60):
        m=a>=lo+frac*(hi-lo);spans=[]
        for x in range(w):
            yy=np.flatnonzero(m[:,x]);spans.append((len(yy),int(yy[-1]-yy[0]+1) if len(yy) else 0,float(yy.mean()) if len(yy) else 0))
        zz=[]
        for x in range(max(2,round(w*.33)),min(w-2,round(w*.67)+1)):
            n,hh,cy=spans[x]
            if not(1<=hh<=2 and .26*h<=cy<=.78*h):continue
            l=m[:,:x];r=m[:,x+1:];ly=np.flatnonzero(l.any(1));ry=np.flatnonzero(r.any(1));
            if not(len(ly)>=3 and len(ry)>=3 and l.sum()>=4 and r.sum()>=4):continue
            # A dash must have horizontal gap on at least one side and be
            # separate from taller digit bodies on both sides in its row.
            if spans[x-1][1]!=0 and spans[x+1][1]!=0:continue
            if max(z[1] for z in spans[:x])<3 or max(z[1] for z in spans[x+1:])<3:continue
            zz.append(x)
        centers.append(zz)
    return bool(centers[0] and centers[1] and any(abs(x-y)<=1 for x in centers[0] for y in centers[1]))
def read(c):
    if not dash(c):return None,{}
    ft=[];pv=[]
    for mode in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST):
        q=c.resize((c.width*2,c.height*2),mode);a=fast.read_stage(q);ft.append(a.get('value'))
    for x in (c.convert('L'),ImageOps.autocontrast(c.convert('L'),cutoff=5)):
        q=x.resize((x.width*3,x.height*3),Image.Resampling.BICUBIC);s,p=pp.pp_reader().read(q);m=re.fullmatch(r'([1-9])[-.]?([1-9])',s.strip());pv.append((m.group(1)+'-'+m.group(2) if m else None,p))
    # Two independently implemented fast sequence readers already agree in
    # each accepted fast result. Require both crop renderings and no conflict
    # from PP, plus at least one sufficiently reliable complete OCR pair.
    fs={x for x in ft if x};ps={v for v,p in pv if v is not None and p>=.80};v=next(iter(fs)) if len(fs)==1 and all(ft) and ps==fs and any(p>=.90 and x in fs for x,p in pv) else None
    return v,{'fast':ft,'pp':pv}
def main():
    v32.configure();refs=truth();counts=collections.defaultdict(collections.Counter);p,_=v32.shared.load()
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            for arm in ('down','jpeg'):
                lo=down(im,arm=='jpeg');old=v32.predict(lo)['fields'][F];vals=[];attempts=[]
                if old['value'] is None:
                    for q in v32.stage_proposals(lo,lo.resize((1280,720),Image.Resampling.BILINEAR),p):
                        v,e=read(lo.crop(q));attempts.append((q,v,e));
                        if v:vals.append(v)
                new=old['value'] if old['value'] is not None else vals[0] if vals and len(set(vals))==1 else None
                counts[group,arm,'old'][status(old['value'],refs[group,i][F])]+=1;counts[group,arm,'new'][status(new,refs[group,i][F])]+=1
    print(json.dumps({'scope':'Prior development and staged downsampled 640 sources only. No new heldouts, no real source values emitted. Prototype not promoted.','counts':{'/'.join(k):dict(v) for k,v in counts.items()}},indent=2))
if __name__=='__main__':main()
