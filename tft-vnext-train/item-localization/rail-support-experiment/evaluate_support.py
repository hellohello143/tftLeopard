"""Freeze learned support model on generated train/calibration and score new holdout."""
import argparse, hashlib, io, json, os, sys, time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from sklearn.ensemble import ExtraTreesClassifier
from support import candidates,select,CFG,FEATURE_VERSION
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"tft-vnext-train"/"item-localization"/"slot_discovery.py").is_file())
BASE=ROOT/"tft-vnext-train"/"item-localization";PRIOR=BASE/"rail-lattice-experiment"
if not (PRIOR/"lattice.py").is_file():PRIOR=ROOT/"tft-progress"/"current-item-lattice-2027-01-01-1340"
PINS={BASE/"slot_discovery.py":"776b3b1d4aef86a450cd8071ea2270da54641d92",
      BASE/"item_synthetic.py":"ad57029ade3e2f5f381ef5da2e1b4d8c27ea5a56",
      BASE/"item_localize.py":"a9711f195e3626074a07966d92a920d6347354f0",
      PRIOR/"lattice.py":"22c57c0604d47dbf900ab5d4e7fb1ef02680ab67"}
for p,sha in PINS.items():
    b=p.read_bytes()
    if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=sha:raise ValueError(f"dependency changed: {p.name}")
sys.path[:0]=[str(PRIOR),str(BASE)]
from item_synthetic import draw_scene
from slot_discovery import discover,fixed_grid
from item_localize import iou
from lattice import discover_lattice
SPLITS={"fit":((1921000,36),(1922000,36),(1923000,60)),
         "cal":((1931000,12),(1932000,12),(1933000,40)),
         "test":((1941000,20),(1942000,20),(1943000,40)),
         "shift":((1944000,12),)}
THRESHOLDS=(.35,.45,.55,.65,.75,.85,.90)
MODEL=dict(n_estimators=64,max_depth=12,min_samples_leaf=5,class_weight="balanced",random_state=1927,n_jobs=1)

def degraded(rgb,seed,shift=False):
    rng=np.random.default_rng(seed+715991);H,W=rgb.shape[:2]
    im=Image.fromarray(rgb)
    im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.40,1.15))))
    scale=float(rng.uniform(.62,.92))
    im=im.resize((round(W*scale),round(H*scale)),Image.Resampling.BILINEAR).resize((W,H),Image.Resampling.BILINEAR)
    a=np.asarray(im,dtype=np.float32)
    a=128+(a-128)*float(rng.uniform(.58,.93))
    if shift:
        # Entirely separate family: directional blur plus nonlinear gamma.
        a=(np.pad(a,((0,0),(1,1),(0,0)),mode="edge")[:,:W]+2*a+np.pad(a,((0,0),(1,1),(0,0)),mode="edge")[:,2:])/4
        a=255*(np.clip(a/255,0,1)**1.25)
    im=Image.fromarray(np.clip(a,0,255).astype(np.uint8));b=io.BytesIO()
    im.save(b,format="JPEG",quality=int(rng.integers(30,64)));b.seek(0)
    return np.array(Image.open(b).convert("RGB"))

def controls(seed,kind):
    rng=np.random.default_rng(seed+83809);w=int(rng.integers(110,176));h=int(rng.integers(26,39));s=int(rng.integers(15,21))
    bg=tuple(int(v) for v in rng.integers(12,85,3));im=Image.new("RGB",(w,h),bg);d=ImageDraw.Draw(im);gt=[]
    if kind=="clutter":
        for _ in range(18):
            x=int(rng.integers(0,w-8));y=int(rng.integers(0,h-8));color=tuple(int(v) for v in rng.integers(30,205,3))
            d.line((x,y,min(w-1,x+int(rng.integers(2,17))),min(h-1,y+int(rng.integers(2,12)))),fill=color,width=int(rng.integers(1,3)))
    if kind in ("single","incomplete"):
        n=max(3,min(7,(w-12)//(s+4)));pitch=(w-12-s)//(n-1)
        positions=[6+i*pitch for i in range(n)]
        active=[positions[n//2]] if kind=="single" else [positions[0],positions[-1]]
        for x in active:
            y=(h-s)//2
            shell=tuple(int(v) for v in rng.integers(90,230,3))
            inside=tuple(int(v) for v in rng.integers(12,70,3))
            d.rectangle((x,y,x+s-1,y+s-1),fill=inside,outline=shell,width=int(rng.integers(1,3)))
            if rng.random()<.7:d.polygon([(x+3,y+s-4),(x+s//2,y+3),(x+s-4,y+s-4)],fill=(177,104,42))
            gt.append([x,y,x+s,y+s])
        if kind=="incomplete":
            for x in positions[1:-1]:
                # Hidden/geometry-unknown regions can look like filled squares.
                y=(h-s)//2
                c=tuple(np.clip(np.array(bg)+rng.integers(-25,36,3),0,255).tolist())
                d.rectangle((x,y,x+s-1,y+s-1),fill=c)
    rgb=np.array(im)
    if seed%3==0 and kind!="flat":rgb=degraded(rgb,seed)
    if seed%2:
        rgb=np.ascontiguousarray(rgb.transpose(1,0,2));gt=[[b[1],b[0],b[3],b[2]] for b in gt]
    return rgb,[0,0,rgb.shape[1],rgb.shape[0]],float(s*rng.uniform(.86,1.14)),gt

def groups(split):
    pairs=SPLITS[split]
    for i,(start,n) in enumerate(pairs):
        for offset in range(n):
            seed=start+offset
            if i==2:
                kinds=("flat","clutter","single","incomplete");kind=kinds[offset//(n//4)]
                yield kind,*controls(seed,kind);continue
            typ=("normal","degraded")[i] if split!="shift" else "shift"
            rgb,hints=draw_scene(seed,"challenge" if split in ("test","shift") or typ!="normal" else "train")
            if typ!="normal":rgb=degraded(rgb,seed,typ=="shift")
            H,W=rgb.shape[:2];pools={}
            for h in hints:pools.setdefault(h["container_id"],[]).append(h)
            for hs in pools.values():
                hb=[h["hint_xyxy"] for h in hs]
                roi=[max(0,min(b[0] for b in hb)-3),max(0,min(b[1] for b in hb)-3),min(W,max(b[2] for b in hb)+3),min(H,max(b[3] for b in hb)+3)]
                size=float(np.median([b[2]-b[0] for b in hb]))
                gt=[h["truth_xyxy"] for h in hs if h["truth_state"]!="unknown"]
                yield typ,rgb,roi,size,gt

def match(pred,truth):
    seen=set();hits=0
    for p in pred:
        value,j=max(((iou(p["hint_xyxy"],q),i) for i,q in enumerate(truth) if i not in seen),default=(0,-1))
        if value>=.5:hits+=1;seen.add(j)
    return np.array((hits,len(pred)-hits,len(truth)-hits),dtype=np.int64)

def fit():
    feats=[];labels=[];counts={}
    for family,rgb,roi,size,gt in groups("fit"):
        entries,mat=candidates(rgb,roi,size,discover,discover_lattice)
        if not len(entries):continue
        y=np.asarray([max((iou(e[0]["hint_xyxy"],b) for b in gt),default=0)>=.5 for e in entries],dtype=np.uint8)
        feats.append(mat);labels.append(y)
        r=counts.setdefault(family,[0,0]);r[0]+=int(y.sum());r[1]+=int((1-y).sum())
    x=np.concatenate(feats);y=np.concatenate(labels)
    model=ExtraTreesClassifier(**MODEL).fit(x,y)
    return model,{"features":x.shape[1],"counts":[int(y.sum()),int((1-y).sum())],"by_family":counts}

def observe(split,model,thresholds):
    sums={};lat={};ng={};none={}
    for family,rgb,roi,size,gt in groups(split):
        ng[family]=ng.get(family,0)+1
        methods={"fixed":lambda:fixed_grid(roi,size),"edge":lambda:discover(rgb,roi,size),"prior":lambda:discover_lattice(rgb,roi,size,cfg=CFG)}
        preds={}
        for name,fn in methods.items():
            a=time.perf_counter();pred=fn();preds[name]=(pred,(time.perf_counter()-a)*1000)
        a=time.perf_counter();entries,x=candidates(rgb,roi,size,discover,discover_lattice)
        prob=model.predict_proba(x)[:,1] if len(entries) else []
        base=(time.perf_counter()-a)*1000
        for th in thresholds:
            a=time.perf_counter();pred=select(entries,prob,th,iou)
            preds[str(th)]=(pred,base+(time.perf_counter()-a)*1000)
        for key,(pred,ms) in preds.items():
            z=(family,key)
            sums.setdefault(z,np.zeros(3,dtype=np.int64))[:] += match(pred,gt)
            lat.setdefault(z,[]).append(ms);none[z]=none.get(z,0)+int(not pred)
    report={}
    for (family,key),counts in sums.items():
        tp,fp,fn=map(int,counts)
        report.setdefault(family,{})[key]={"tp":tp,"fp":fp,"fn":fn,"recall":tp/max(1,tp+fn),"precision":tp/max(1,tp+fp),
            "f1":2*tp/max(1,2*tp+fp+fn),"groups":ng[family],"no_proposal_groups":none[(family,key)],
            "p50_ms":float(np.quantile(lat[(family,key)],.5)),"p95_ms":float(np.quantile(lat[(family,key)],.95))}
    return report

def threshold(cal):
    def score(th):
        k=str(th)
        macro=np.mean([cal[g][k]["f1"] for g in ("normal","degraded","single","incomplete")])
        feasible=cal["degraded"][k]["recall"]>=cal["degraded"]["edge"]["recall"]-.05 and cal["incomplete"][k]["fp"]<cal["incomplete"]["prior"]["fp"]
        return (bool(feasible),float(macro),th)
    best=max(THRESHOLDS,key=score);return best,score(best)

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);ap.add_argument("--calibrate-only",action="store_true");a=ap.parse_args()
    model,train=fit();cal=observe("cal",model,THRESHOLDS);th,criterion=threshold(cal)
    payload={"scope":"Generated approximate broad group ROI+noisy size prior, visible geometry IoU>=.5, unknown slots not positives, raw candidate probabilities synthetic only; no live accuracy or identity or complete item state claims.","splits":SPLITS,"thresholds":THRESHOLDS,"feature_version":FEATURE_VERSION,"model":MODEL,"training":train,"calibration":cal,"selected_threshold":th,"calibration_criterion":criterion}
    if not a.calibrate_only:
        payload["test"]=observe("test",model,[th]);payload["directional_gamma_shift"]=observe("shift",model,[th])
    a.out.write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps({"training":train,"selected_threshold":th,"calibration_criterion":criterion},indent=2),flush=True)
if __name__=="__main__":main()
