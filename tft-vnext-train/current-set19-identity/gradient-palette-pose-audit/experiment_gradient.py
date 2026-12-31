"""Exploratory generated canonical pose-role holdout of fixed palette+gradient."""
from __future__ import annotations
import os
for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):os.environ[k]="1"
from pathlib import Path
import collections,json,sys,time
import numpy as np
from PIL import Image
BASE=Path(__file__).resolve().parent.parent;HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/"resolution-matched-reference-audit"))
from experiment import Bank,counts,calibrate,flips,warm_summary,target,select,scene,native,rng_for,fsha,need,no_overwrite,feature,SIZE
PLAN_SHA="b5dacc605813ddbc82afaa27ac7c8d94b761b583614d8ab2eec00df226c228e1"

def plan():
    p=HERE/"PLAN.json";need(fsha(p)==PLAN_SHA,"protocol changed");q=json.loads(p.read_text())
    for path,h in q["dependency_pins"].items():
        if path!="render_manifest_list_sha256":need(fsha(BASE/path)==h,"dependency pin changed")
    return q

def spatial_gradient(rgb):
    a=np.asarray(rgb,dtype=np.float32)/255
    need(a.shape==(SIZE,SIZE,3),"expected identical 40px palette raster")
    border=np.r_[a[:3].reshape(-1,3),a[-3:].reshape(-1,3),a[:,:3].reshape(-1,3),a[:,-3:].reshape(-1,3)]
    back=np.median(border,axis=0);diff=np.linalg.norm(a-back,axis=2)
    y,x=np.mgrid[:SIZE,:SIZE];sp=np.exp(-((x-SIZE/2)**2+(y-SIZE/2)**2)/(2*(SIZE*.31)**2))
    mask=np.clip((diff-.065)/.22,0,1)*sp
    gray=a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
    dy,dx=np.gradient(gray);mag=np.hypot(dx,dy)*mask
    orientation=np.arctan2(dy,dx)%np.pi
    bins=np.floor(orientation*8/np.pi).astype(int).clip(0,7)
    h=[]
    for yy in range(0,SIZE,10):
        for xx in range(0,SIZE,10):
            b=bins[yy:yy+10,xx:xx+10];w=mag[yy:yy+10,xx:xx+10]
            h.extend(np.bincount(b.ravel(),w.ravel(),minlength=8))
    z=np.asarray(h,dtype=np.float32);return z/max(float(np.linalg.norm(z)),1e-9)

def descriptor(im,gradient=False):
    rgb=np.asarray(im.resize((SIZE,SIZE),Image.Resampling.BILINEAR))
    p=np.asarray(feature(rgb,None),dtype=np.float32)
    if not gradient:return p
    g=spatial_gradient(rgb);z=np.concatenate((.8*p,.6*g)).astype("float32")
    return z/max(float(np.linalg.norm(z)),1e-9)

def main():
    p=plan();sel,drop,crops=select(p)
    priv=HERE/"private";priv.mkdir(exist_ok=True)
    no_overwrite(priv/"selection.json",{"plan_sha256":PLAN_SHA,"selected":sel,"dropped":dict(drop)})
    ids=collections.Counter(x["group"] for x in sel);labels=[];reference=[]
    for j,x in enumerate(q for q in sel if q["group"]=="known"):
        for k,r in enumerate(x["render_records"][:2]):
            reference.append(native(scene(crops[r["sha256"]],rng_for(p["seeds"]["gallery"],j*2+k)),40))
            labels.append(x["canonical_id"])
    banks={nm:Bank([descriptor(im,nm=="palette_gradient") for im in reference],labels) for nm in ("palette","palette_gradient")}
    need(banks["palette"].labels.tolist()==banks["palette_gradient"].labels.tolist(),"gallery exemplar mismatch")
    def cases(phase):
        out=[];seed=p["seeds"][phase];group=phase+"_oov";k=2 if phase=="dev" else 3
        for j,x in enumerate(q for q in sel if q["group"] in ("known",group)):
            r=x["render_records"][k]
            for si,s in enumerate(p["sizes"]):
                im=native(scene(crops[r["sha256"]],rng_for(seed,j*8+si),True),s)
                out.append((x["canonical_id"] if x["group"]=="known" else None,s,im))
        return out
    def infer(cases):
        return {nm:[(lab,b.rank(descriptor(im,nm=="palette_gradient"))) for lab,_,im in cases] for nm,b in banks.items()}
    dev=cases("dev");pred=infer(dev);th={k:calibrate(v,p) for k,v in pred.items()}
    report_dev={k:counts(v,th[k])for k,v in pred.items()}
    no_overwrite(priv/"threshold-freeze.json",{"selection_sha256":fsha(priv/"selection.json"),"plan_sha256":PLAN_SHA,"thresholds":th,"dev_counts":report_dev})
    test=cases("test");pred=infer(test);report_test={k:counts(v,th[k])for k,v in pred.items()}
    per_size={}
    for s in p["sizes"]:
        ii=[i for i,t in enumerate(test) if t[1]==s]
        per_size[str(s)]={k:counts([v[i] for i in ii],th[k]) for k,v in pred.items()}
    times={k:[] for k in banks}
    for nm,b in banks.items():b.rank(descriptor(test[0][2],nm=="palette_gradient"))
    for repeat in range(2):
        for i,(_,_,im) in enumerate(test):
            order=tuple(banks) if (repeat+i)%2==0 else tuple(reversed(banks))
            for nm in order:
                t=time.perf_counter_ns();q=banks[nm].rank(descriptor(im,nm=="palette_gradient"));times[nm].append((time.perf_counter_ns()-t)/1e6)
                need(q==pred[nm][i][1],"paired timed prediction drift")
    out={"scope":p["scope"],"plan_sha256":PLAN_SHA,"source_selection_sha256":fsha(priv/"selection.json"),"threshold_freeze_sha256":fsha(priv/"threshold-freeze.json"),
         "source_asset_manifest_sha256":p["dependency_pins"]["private/3d-full-manifest.json"],"render_manifest_collection_sha256":p["dependency_pins"]["render_manifest_list_sha256"],
         "selected_canonical_class_counts":dict(ids),"excluded_before_scores":dict(drop),"gallery_ref_count_per_arm":len(labels),
         "feature_dimensions":{k:b.feats.shape[1] for k,b in banks.items()},"feature_matrix_bytes":{k:b.feats.nbytes for k,b in banks.items()},
         "dev":report_dev,"thresholds":th,"dev_95_5_target":{k:target(v) for k,v in report_dev.items()},"locked_test":report_test,
         "locked_test_95_5_pilot_target":{k:target(v)for k,v in report_test.items()},"test_per_native_crop_side":per_size,
         "paired_flips":flips([t[0] for t in test],[x[1] for x in pred["palette"]],[x[1] for x in pred["palette_gradient"]],th["palette"],th["palette_gradient"]),
         "warm_decoded_crop_feature_plus_exact_lookup_ms":{k:warm_summary(v)for k,v in times.items()},"real_gameplay_crops":0,"trusted_visual_identities":0,
         "real_identity_accuracy_measured":False,"qualification_claimed":False,"default_changed":False}
    no_overwrite(HERE/"PUBLIC-AGGREGATE.json",out);print(json.dumps(out,indent=2))
if __name__=="__main__":main()
