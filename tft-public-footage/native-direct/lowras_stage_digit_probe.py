"""Experimental complete source triplet segmentation + independently trained tiny digits.
Old development and staged data only; never opens scored new holdouts.
"""
from pathlib import Path
import numpy as np,re,collections,json
from PIL import Image,ImageOps
from scipy.ndimage import label,find_objects
import lowres_source_v32_exact as v32
from eval_stage_crosscheck import datasets
from eval_lowres_dev import down,truth,status
from lowras_digit_synthetic import Reader
import predictor_v2 as pp
import predictor as fast
F=v32.FIELDS[0]
def split(crop):
    a=np.asarray(crop.convert('L'),np.float32)/255;h,w=a.shape
    if not(8<=w<=25 and 5<=h<=13):return []
    lo,hi=np.quantile(a,[.1,.95]);contrast=hi-lo
    if contrast<.20:return []
    allsets=[]
    for frac in (.46,.58):
        m=a>=lo+frac*contrast;z,n=label(m,structure=np.ones((3,3),np.uint8));ds=[]
        for sl in find_objects(z):
            if sl is None:continue
            yy,xx=sl;ww=xx.stop-xx.start;hh=yy.stop-yy.start;cx=(xx.start+xx.stop)/2;cy=(yy.start+yy.stop)/2
            if 1<=ww<=4 and 1<=hh<=2 and .27*w<=cx<=.73*w and .25*h<=cy<=.8*h:
                left=m[:,:xx.start];right=m[:,xx.stop:];ly,lx=np.where(left);ry,rx=np.where(right)
                if len(lx)<4 or len(rx)<4 or ly.max()-ly.min()+1<3 or ry.max()-ry.min()+1<3:continue
                if lx.max()>=xx.start-1 and rx.min()==0:continue
                l=[max(0,int(lx.min())-1),max(0,int(ly.min())-1),min(xx.start,int(lx.max())+2),min(h,int(ly.max())+2)]
                r=[max(xx.stop,int(rx.min())+xx.stop-1),max(0,int(ry.min())-1),min(w,int(rx.max())+xx.stop+2),min(h,int(ry.max())+2)]
                ds.append((l,r,cx))
        # Four-connected separator can remain visible even when touching a
        # digit diagonally. Alternative projection gate retains source shape.
        if not ds:
            for j in range(max(2,round(w*.3)),min(w-2,round(w*.7)+1)):
                yy=np.flatnonzero(m[:,j])
                if not len(yy) or yy[-1]-yy[0]+1>2 or not .25*h<=yy.mean()<=.8*h:continue
                if m[:,j-1].any() and m[:,j+1].any():continue
                ly,lx=np.where(m[:,:j]);ry,rx=np.where(m[:,j+1:]);
                if len(lx)<4 or len(rx)<4 or ly.max()-ly.min()+1<3 or ry.max()-ry.min()+1<3:continue
                l=[max(0,int(lx.min())-1),max(0,int(ly.min())-1),min(j,int(lx.max())+2),min(h,int(ly.max())+2)]
                r=[max(j+1,int(rx.min())+j),max(0,int(ry.min())-1),min(w,int(rx.max())+j+3),min(h,int(ry.max())+2)]
                ds.append((l,r,j+.5))
        allsets.append(ds)
    out=[]
    for l,r,c in allsets[0]:
        for L,R,C in allsets[1]:
            if abs(c-C)>1:continue
            if (l,r,L,R) not in out:out.append((l,r,L,R))
    return out[:4]
def digits(crop,reader):
    out=[]
    for l,r,L,R in split(crop):
        a,b=reader.read(crop.crop(l)),reader.read(crop.crop(r));A,B=reader.read(crop.crop(L)),reader.read(crop.crop(R));ok=a[0] is not None and b[0] is not None and a[0]==A[0] and b[0]==B[0] and min(a[1],b[1],A[1],B[1])>=.95
        out.append((str(a[0])+'-'+str(b[0]) if ok else None,[a,b,A,B]))
    return out
def pp_pair(crop):
    vals=[]
    for q in (crop.convert('L'),ImageOps.autocontrast(crop.convert('L'),cutoff=5)):
        s,p=pp.pp_reader().read(q.resize((q.width*3,q.height*3),Image.Resampling.BICUBIC));m=re.fullmatch(r'([1-9])[-.]?([1-9])',s.strip());vals.append((m.group(1)+'-'+m.group(2) if m else None,p))
    return vals

def main():
    model=Reader(Path(__file__).resolve().parent/'private/lowras-digit-synthetic-only.npz');v32.configure();refs=truth();p,_=v32.shared.load();stats=collections.defaultdict(collections.Counter)
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            for arm in ('down','jpeg'):
                lo=down(im,arm=='jpeg');z=v32.predict(lo)['fields'][F];vs=[];diag=[]
                if z['value'] is None:
                    for b in v32.stage_proposals(lo,lo.resize((1280,720),Image.Resampling.BILINEAR),p):
                        if b[1]==0:continue
                        c=lo.crop(b);d=digits(c,model);values={v for v,_ in d if v};diag.append((b,d))
                        if len(values)!=1:continue
                        v=next(iter(values));ppv=pp_pair(c);known={x for x,s in ppv if x is not None and s>=.80};ft=[fast.read_stage(c.resize((c.width*2,c.height*2),mode)).get('value') for mode in (Image.Resampling.BILINEAR,Image.Resampling.NEAREST)];fvs={x for x in ft if x is not None}
                        if known=={v} and (not fvs or fvs=={v}) and any(x==v and s>=.90 for x,s in ppv):vs.append(v)
                new=z['value'] if z['value'] is not None else vs[0] if vs and len(set(vs))==1 else None
                stats[group,arm,'base'][status(z['value'],refs[group,i][F])]+=1;stats[group,arm,'fallback'][status(new,refs[group,i][F])]+=1
    print(json.dumps({'scope':'Prior development and staged downsampled 640 sources only. No new heldouts, no real source values emitted. Prototype not promoted.','counts':{'/'.join(k):dict(v) for k,v in stats.items()}},indent=2))
if __name__=='__main__':main()
