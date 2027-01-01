"""Synthetic-only low-chroma item state adaptation experiment; no game assets."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
import sklearn

PIN = {
    "item_localize.py": "9b7b984e664256ce64cc3d392807723385accec625220da485687d2a0e806154",
    "weights.py": "9900313c08510b37c2adeb86f7fd39b5da3f9cd72ec393039d48710f576a3344",
    "item_synthetic.py": "932b92dddbf690260475d0a388e4a16c18622162a2fb0aba77b56ac87a813053",
    "items_weights.npz": "690ed099a54469cd1183cf06f4db86a0bbce4822d3a68d5bd74681001f5f5e5c",
}
STATES = ('empty','occupied','unknown')
PARAM = dict(n_estimators=64,max_depth=14,min_samples_leaf=3,n_jobs=2,
             random_state=32831,class_weight='balanced')

def chroma(rgb, s):
    if s == 1: return rgb
    a=rgb.astype(np.float32)
    gray=(.2126*a[...,0]+.7152*a[...,1]+.0722*a[...,2])[...,None]
    return np.clip(np.rint(gray+s*(a-gray)),0,255).astype(np.uint8)

def fixture(seed):
    """Independent card-like procedural symbols and layout; labels from drawing."""
    rng=np.random.default_rng(seed)
    w,h=384,224
    base=rng.integers(21,96,3)
    grad=np.linspace(-12,16,w)[None,:,None]
    pixels=np.clip(base[None,None,:]+grad+rng.normal(0,2.5,(h,w,1)),0,255).astype(np.uint8)
    img=Image.fromarray(pixels); d=ImageDraw.Draw(img)
    hints=[]
    for row in range(2):
        sz=int(rng.integers(11,24)); gap=int(rng.integers(2,8))
        gx=int(rng.integers(25,60)); gy=38+row*106+int(rng.integers(-7,8))
        d.rounded_rectangle((gx-5,gy-6,gx+6*(sz+gap)-gap+5,gy+sz+5),
                            radius=4,fill=(12,18,24),outline=(34,42,54),width=1)
        labels=rng.permutation(np.repeat(STATES,2))
        for i, state in enumerate(labels):
            x=gx+i*(sz+gap); y=gy; b=[x,y,x+sz,y+sz]
            back=tuple(int(k) for k in rng.integers(14,47,3))
            edge=tuple(int(k) for k in rng.integers(42,100,3))
            d.rounded_rectangle((x,y,x+sz-1,y+sz-1),radius=2,fill=back,outline=edge,width=1)
            if state != 'empty':
                # Thin ornamental strokes, not the old filled shape assets.
                fg=tuple(int(k) for k in rng.integers(100,248,3))
                f2=tuple(int(k) for k in rng.integers(85,248,3))
                m=max(2,sz//5); c=x+sz//2
                d.arc((x+m,y+m,x+sz-m-1,y+sz-m-1),0,310,fill=fg,width=max(1,sz//7))
                d.line((x+m,y+sz-m-1,c,y+m,x+sz-m-1,y+sz-m-1),fill=f2,width=max(1,sz//10))
                d.point((c,y+sz//2),fill=(245,240,247))
            elif i%2:
                d.point((x+sz//2,y+sz//2),fill=(58,62,64))
            if state == 'unknown':
                # Explicit covering badge, >=70% of the slot; no truth of underlying occupancy.
                cover=max(2,int(.84*sz))
                cl=tuple(int(k) for k in rng.integers(30,116,3))
                d.rectangle((x,y,x+cover-1,y+sz-1),fill=cl)
                d.line((x,y+2,x+cover-1,y+sz-2),fill=tuple(min(255,k+35) for k in cl),width=1)
            dx,dy=[int(k) for k in rng.integers(-2,3,2)]
            hs=sz*float(rng.uniform(.92,1.16)); cx=x+sz/2+dx; cy=y+sz/2+dy
            hints.append(dict(hint_id=f"{row}:{i}",hint_xyxy=[cx-hs/2,cy-hs/2,cx+hs/2,cy+hs/2],
                              geometry_verified=True,slot_kind='unknown',
                              truth_state=str(state),truth_xyxy=b))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(.35))),hints

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--item-source',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args()
    if a.out.exists():raise ValueError('refuse existing output')
    for name,sha in PIN.items():
        if hashlib.sha256((a.item_source/name).read_bytes()).hexdigest()!=sha:raise ValueError('source pin mismatch '+name)
    sys.path.insert(0,str(a.item_source.resolve()))
    from item_synthetic import draw_scene
    from item_localize import features,predict_many,iou
    from weights import load,encode,FrozenForest
    baseline,cut=load(a.item_source/'items_weights.npz')
    x0=[]; x1=[]; y=[]
    for i in range(360):
        im,hs=draw_scene(1000000+i)
        transformed=chroma(im,(0,.25,1,1)[i%4])
        for hint in hs:
            f=features(im,hint,cache_channels=True)
            g=features(transformed,hint,cache_channels=True)
            if f is None or g is None: continue
            x0.append(f);x1.append(g);y.append(STATES.index(hint['truth_state']))
        if (i+1)%90==0: print('training features',i+1,len(y),flush=True)
    models={'frozen':baseline}
    for name,feat in [('matched',x0),('augmented',x1)]:
        clf=ExtraTreesClassifier(**PARAM).fit(np.stack(feat),y)
        models[name]={'classifier':FrozenForest(encode(clf,'clf'),'clf'),'regressor':baseline['regressor']}
    result={'scope':'original generated diagnostics only, no real TFT accuracy or canonical identity',
            'pin':PIN,'train':{'scenes':360,'slots':len(y),'counts':dict(zip(STATES,np.bincount(y,minlength=3).tolist())),
                               'features':len(x0[0]),'hyperparams':PARAM,'cutoff_unmodified':cut,
                               'classifier_only_retrained':True,'numpy':np.__version__,'sklearn':sklearn.__version__},
            'conditions':{}}
    plan=[('independent_normal',9930100,40,1,'independent'),
          ('independent_low_chroma',9930100,40,.25,'independent'),
          ('independent_grayscale',9930100,40,0,'independent'),
          ('legacy_fresh_color',9940200,24,1,'train'),
          ('legacy_fresh_shift_color',9940300,24,1,'challenge')]
    for group,start,n,s,kind in plan:
        cm={name:np.zeros((3,3),dtype=int) for name in models}
        joint={name:0 for name in models}; times={name:[] for name in models}
        for i in range(n):
            im,hs=fixture(start+i) if kind=='independent' else draw_scene(start+i,kind)
            im=chroma(im,s)
            # strip truth from model-side hints
            hints=[{k:v for k,v in h.items() if not k.startswith('truth_')} for h in hs]
            names=list(models); names=names[i%3:]+names[:i%3]
            for name in names:
                begin=time.perf_counter_ns(); pred=predict_many(im,hints,models[name],cut,cache_channels=True)
                times[name].append((time.perf_counter_ns()-begin)/1e6)
                for h,p in zip(hs,pred):
                    y0=STATES.index(h['truth_state']);p0=STATES.index(p['proposed_state'])
                    cm[name][y0,p0]+=1
                    joint[name]+=int(y0<2 and y0==p0 and iou(h['truth_xyxy'],p['candidate_bbox_xyxy'])>=.5)
        stats={}
        for name,m in cm.items():
            vis=int(m[:2,:].sum()); unk=int(m[2,:].sum()); f=2*m.diagonal()/np.maximum(1,m.sum(0)+m.sum(1))
            stats[name]={'confusion_rows_truth_cols_pred_empty_occ_unk':m.tolist(),'count':int(m.sum()),
                         'macro_f1':float(f.mean()),'accuracy':float(m.trace()/m.sum()),
                         'visible_correct':float((m[0,0]+m[1,1])/vis),
                         'unknown_to_empty':int(m[2,0]),'unknown_to_occupied':int(m[2,1]),
                         'unknown_total':unk,'visible_state_box_joint_count':joint[name],'visible_total':vis,
                         'prediction_ms_p50_p95':[float(v) for v in np.percentile(times[name],[50,95])]}
        result['conditions'][group]={'scene_seed_start':start,'scenes':n,'paired_views':kind=='independent','results':stats}
        print(group,{k:(round(v['macro_f1'],4),v['unknown_to_empty'],v['unknown_to_occupied']) for k,v in stats.items()},flush=True)
    with a.out.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')

if __name__=='__main__':main()
