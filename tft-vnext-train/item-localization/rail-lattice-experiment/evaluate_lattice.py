"""Reproducible generated broad-container geometry comparison, separate splits."""
import argparse,collections,io,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from lattice import discover_lattice
BASE=next(p/"tft-vnext-train"/"item-localization" for p in Path(__file__).resolve().parents if (p/"tft-vnext-train"/"item-localization"/"slot_discovery.py").is_file())
sys.path.insert(0,str(BASE))
from item_synthetic import draw_scene
from slot_discovery import discover,fixed_grid
from item_localize import iou
# All seeds/configuration declared before locked evaluation. Dev only for selection.
SPLITS={"dev":(1827100,12,"train"),"challenge":(1828100,20,"challenge"),"perturbed":(1838100,20,"challenge"),"negative":(1848100,40,"generated_nonrail_or_incomplete")}
CONFIGS=((.06,.04,.025),(.10,.04,.035),(.15,.08,.045))
def groups(split):
    start,n,profile=SPLITS[split]
    if split=="negative":
        # Predeclared separate controls: flat, clutter-only, one real square
        # in an otherwise empty broad region, and two visible among five
        # partially hidden intended positions. Missing/unknown positions
        # are not ground truth. No test family used for parameter fitting.
        for offset in range(n):
            seed=start+offset;rng=np.random.default_rng(seed);kind=offset//10
            w,h=144,32;size=18;im=Image.new("RGB",(w,h),tuple(int(v) for v in rng.integers(10,85,3)))
            d=ImageDraw.Draw(im);gt=[]
            if kind==1:
                for _ in range(14):
                    x=int(rng.integers(2,w-8));y=int(rng.integers(2,h-8))
                    d.line((x,y,min(w-1,x+int(rng.integers(2,18))),min(h-1,y+int(rng.integers(2,10)))),fill=tuple(int(v) for v in rng.integers(90,225,3)),width=1)
            if kind in (2,3):
                for x in ([65] if kind==2 else [17,107]):
                    y=6;d.rectangle((x,y,x+size-1,y+size-1),fill=(25,38,54),outline=(154,175,194),width=2)
                    d.polygon([(x+4,y+13),(x+9,y+4),(x+14,y+13)],fill=(198,122,51))
                    gt.append([x,y,x+size,y+size])
                if kind==3:
                    for x in [39,62,84]:
                        d.rectangle((x,6,x+size-1,6+size-1),fill=(35,42,49))
            rgb=np.array(im)
            if seed%2:
                rgb=rgb.transpose(1,0,2);gt=[[q[1],q[0],q[3],q[2]] for q in gt]
            yield rgb,[0,0,rgb.shape[1],rgb.shape[0]],size,gt
        return
    for seed in range(start,start+n):
        rgb,hints=draw_scene(seed,profile);H,W=rgb.shape[:2]
        pools=collections.defaultdict(list)
        for h in hints:pools[h["container_id"]].append(h)
        if split=="perturbed":
            im=Image.fromarray(rgb);rng=np.random.default_rng(seed+90000000);d=ImageDraw.Draw(im)
            # Distractors outside admitted rail boxes; never change existing labels.
            for _ in range(45):
                x=int(rng.integers(0,W-12));y=int(rng.integers(0,H-12));s=int(rng.integers(5,13));box=(x,y,x+s,y+s)
                if any(iou(box,h["truth_xyxy"])>0 for h in hints):continue
                d.rectangle(box,outline=tuple(int(z) for z in rng.integers(24,230,3)),width=1)
            im=im.filter(ImageFilter.GaussianBlur(.65))
            im=im.resize((max(30,round(W*.8)),max(30,round(H*.8))),Image.Resampling.BILINEAR).resize((W,H),Image.Resampling.BILINEAR)
            b=io.BytesIO();im.save(b,format="JPEG",quality=42);b.seek(0);rgb=np.array(Image.open(b).convert("RGB"))
        for hs in pools.values():
            hb=[h["hint_xyxy"] for h in hs]
            roi=[max(0,min(b[0] for b in hb)-3),max(0,min(b[1] for b in hb)-3),min(W,max(b[2] for b in hb)+3),min(H,max(b[3] for b in hb)+3)]
            # Same broad region and aggregate noisy prior as prior published comparator; no candidate count.
            size=float(np.median([b[2]-b[0] for b in hb]))
            gt=[h["truth_xyxy"] for h in hs if h["truth_state"]!="unknown"]
            yield rgb,roi,size,gt
def match(boxes,truth):
    seen=set();hits=0
    # Use same one-to-one greedy metric as existing benchmark.
    for x in boxes:
        v,j=max(((iou(x,y),k) for k,y in enumerate(truth) if k not in seen),default=(0,-1))
        if v>=.5:seen.add(j);hits+=1
    return hits,len(boxes)-hits,len(truth)-hits
def stats(t,lat):
    tp,fp,fn=map(int,t)
    return {"tp":tp,"fp":fp,"fn":fn,"precision":tp/max(1,tp+fp),"recall":tp/max(1,tp+fn),
            "f1":2*tp/max(1,2*tp+fp+fn),"p50_ms":float(np.quantile(lat,.5)),"p95_ms":float(np.quantile(lat,.95))}
def evaluate(split,configs):
    methods={"fixed_grid":lambda im,roi,s:fixed_grid(roi,s),"edge":discover}
    methods.update({str(c):lambda im,roi,s,c=c:discover_lattice(im,roi,s,cfg=c) for c in configs})
    sums={k:np.zeros(3,dtype=int) for k in methods};time_ms={k:[] for k in methods};abstain={k:0 for k in methods};n=0
    for rgb,roi,s,gt in groups(split):
        for k,f in methods.items():
            start=time.perf_counter();pred=f(rgb,roi,s);dt=(time.perf_counter()-start)*1000
            sums[k]+=match([p["hint_xyxy"] for p in pred],gt);time_ms[k].append(dt);abstain[k]+=not bool(pred)
        n+=1
    out={k:dict(stats(sums[k],time_ms[k]),no_proposal_groups=abstain[k],groups=n) for k in methods}
    return out
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--dev-only",action="store_true");ap.add_argument("--out",type=Path)
    a=ap.parse_args();dev=evaluate("dev",CONFIGS);choice=max(CONFIGS,key=lambda c:dev[str(c)]["f1"])
    result={"scope":"Generated approximate item rail ROI+noisy size prior only, no real/native accuracy or full-frame latency. Unknown slots excluded from true positives and unmatched proposals count as false positives. No ID or occupancy claim.","splits":SPLITS,"dev":dev,"selected_config":choice}
    if not a.dev_only:
        result["challenge"]=evaluate("challenge",[choice]);result["perturbed"]=evaluate("perturbed",[choice]);result["negative"]=evaluate("negative",[choice])
    payload=json.dumps(result,indent=2)+"\n"
    if a.out:a.out.write_text(payload)
    print(payload)
if __name__=="__main__":main()
