"""Paired fixed-vs-resolution-matched exact gallery search using generated canonical poses.
No actual gameplay crop, no trained changes, no identity promotion.
"""
from __future__ import annotations
import os
for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):os.environ[k]="1"
from pathlib import Path
import collections, hashlib, io, json, math, statistics, sys, time
import numpy as np
from PIL import Image, ImageEnhance
BASE=Path(__file__).resolve().parent.parent
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from board_3d_reference_eval import feature,unit_crop,SIZE
PLAN_SHA="d28bfa12c5ac34a9438bef0073b422e56fa74c11e813df1f3f48e19037866517"

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def fsha(p):return sha(Path(p).read_bytes())
def no_overwrite(path,obj):
    with Path(path).open("x") as f:json.dump(obj,f,indent=2,allow_nan=False);f.write("\n")
def plan():
    p=HERE/"PLAN.json";need(fsha(p)==PLAN_SHA,"protocol hash changed")
    q=json.loads(p.read_text())
    for path,h in q["dependency_pins"].items():
        if path=="render_manifest_list_sha256":continue
        need(fsha(BASE/path)==h,"dependency pin changed")
    return q
def safe_name(x):
    need(type(x) is str and 0<len(x)<256 and Path(x).name==x and not x.startswith("."),"unsafe source filename")
    return x
def load_crop(r):
    p=BASE/"private/3d-dense-renders"/safe_name(r["file"])
    raw=p.read_bytes();need(len(raw)==r["bytes"] and sha(raw)==r["sha256"],"render bytes changed")
    with Image.open(io.BytesIO(raw)) as im:
        need(im.format=="PNG" and list(im.size)==r["resolution"],"render dimensions/format changed")
        out=unit_crop(im.convert("RGBA"))
    return out

def select(p):
    """Read and validate available assets prior to any descriptors/predictions."""
    priv=BASE/"private";d=priv/"3d-dense-renders"
    manifests=sorted(d.glob("manifest-*.json"))
    need(sha("".join(m.name+":"+fsha(m)+"\n" for m in manifests).encode())==p["dependency_pins"]["render_manifest_list_sha256"],"render manifest collection changed")
    model=json.loads((priv/"3d-full-manifest.json").read_text());split=json.loads((BASE/"DENSE-PREDECLARED.json").read_text())
    groups={"known":set(split["source_ood_gallery_ids"]),"dev_oov":set(split["source_ood_calibration_ids"]),"test_oov":set(split["source_ood_heldout_ids"])}
    need(len(set.union(*groups.values()))==sum(map(len,groups.values()))==94,"class split overlap")
    required=[tuple(x) for x in p["selected_views"]["gallery"]]+[tuple(p["selected_views"]["dev"]),tuple(p["selected_views"]["test"])]
    byclass=collections.defaultdict(list)
    for m in model:byclass[m["canonical_id"]].append(m)
    selected=[];dropped=collections.Counter();cache={}
    for group,classes in groups.items():
        for cid in sorted(classes):
            chosen=None
            for m in sorted(byclass[cid],key=lambda z:z["key"]):
                key=safe_name(m["key"]);mp=d/("manifest-"+key+".json")
                if not mp.is_file():continue
                manifest=json.loads(mp.read_text());look={}
                for r in manifest:
                    need(r["canonical_id"]==cid and r["model_key"]==key,"render/asset identity mismatch")
                    v=(r["phase"],r["pose_request"],r["azimuth_deg"])
                    if v in required and not r.get("quality_extra"):
                        need(v not in look,"duplicate selected view");look[v]=r
                if set(look)!=set(required):continue
                rows=[look[v] for v in required]
                crops=[load_crop(r) for r in rows]
                if any(x is None for x in crops):continue
                glb=priv/"3d"/safe_name(m["file"])
                need(glb.is_file() and glb.stat().st_size==m["bytes"] and fsha(glb)==m["sha256"],"GLB asset pin changed")
                chosen={"canonical_id":cid,"group":group,"source_asset_sha256":m["sha256"],"render_manifest_sha256":fsha(mp),
                        "model_key":key,"render_records":rows}
                for r,c in zip(rows,crops):cache[r["sha256"]]=c
                selected.append(chosen);break
            if chosen is None:dropped[group]+=1
    need(sum(x["group"]=="known" for x in selected)>=2,"insufficient known gallery classes")
    for group in ("dev_oov","test_oov"):need(any(x["group"]==group for x in selected),"insufficient hard unknown classes")
    all_rows=[r["sha256"] for x in selected for r in x["render_records"]]
    need(len(set(all_rows))==len(all_rows),"same render bytes across selected class/pose views")
    return selected,dropped,cache

def rng_for(seed,ix):
    return np.random.default_rng(np.random.SeedSequence([seed,ix]))

def scene(obj,rng,query=False):
    # Same 80px base raster per reference for both arms; no oracle mask sent to feature extractor.
    side=80;scale=side*(float(rng.uniform(.70,.92)) if query else .86)/max(obj.size)
    sh=tuple(max(1,round(v*scale)) for v in obj.size)
    obj=obj.resize(sh,Image.Resampling.LANCZOS)
    if query:obj=ImageEnhance.Brightness(obj).enhance(float(rng.uniform(.82,1.18)))
    bg=np.array(rng.integers(45,190,size=3),float)[None,None,:]+rng.normal(0,3,(side,side,1))
    a=np.clip(bg,0,255).astype("uint8")
    canvas=Image.fromarray(a,"RGB").convert("RGBA")
    jitter=(int(rng.integers(-2,3)),int(rng.integers(-2,3))) if query else (0,0)
    x=max(0,min(side-sh[0],(side-sh[0])//2+jitter[0]));y=max(0,min(side-sh[1],(side-sh[1])//2+jitter[1]))
    canvas.alpha_composite(obj,(x,y));return canvas.convert("RGB")
def native(im,side):
    return im.resize((side,side),Image.Resampling.LANCZOS)
def desc(im):
    return np.asarray(feature(np.asarray(im.resize((SIZE,SIZE),Image.Resampling.BILINEAR)),None),dtype="float32")

class Bank:
    def __init__(self,feats,labels):
        self.feats=np.ascontiguousarray(feats,dtype="float32");self.labels=np.asarray(labels)
        self.ids=sorted(set(labels));need(len(self.ids)>=2,"two classes required")
        need(self.feats.ndim==2 and len(self.feats)==len(labels) and np.isfinite(self.feats).all() and (np.linalg.norm(self.feats,axis=1)>0).all(),"invalid gallery")
        self.group=np.array([self.ids.index(x) for x in labels],dtype="int32")
    def rank(self,z):
        if z.shape!=(self.feats.shape[1],) or not np.isfinite(z).all() or np.linalg.norm(z)<=0:return None
        sims=self.feats@z
        if not np.isfinite(sims).all():return None
        scores=np.full(len(self.ids),-np.inf,dtype="float32");np.maximum.at(scores,self.group,sims)
        if not np.isfinite(scores).all():return None
        ix=np.argsort(-scores,kind="stable")[:3]
        return ([self.ids[int(i)] for i in ix],float(scores[ix[0]]),float(scores[ix[0]]-scores[ix[1]]))
def accept(rank,threshold):
    return rank is not None and threshold is not None and rank[1]>=threshold[0] and rank[2]>=threshold[1]
def classify(label,rank,threshold):
    if label is None:return "unknown_false_accept" if accept(rank,threshold) else "unknown_withheld"
    if not accept(rank,threshold):return "known_withheld"
    return "correct_accepted" if rank[0][0]==label else "wrong_known_accepted"
def counts(rows,threshold):
    c=collections.Counter()
    for label,rank in rows:
        c["known" if label is not None else "unknown"]+=1
        c["invalid_support"]+=rank is None
        c[classify(label,rank,threshold)]+=1
        if label is not None and rank:
            c["top1_correct"]+=rank[0][0]==label;c["top3_correct"]+=label in rank[0]
    for k in ("known","unknown","invalid_support","correct_accepted","wrong_known_accepted","known_withheld","unknown_false_accept","unknown_withheld","top1_correct","top3_correct"):c[k]+=0
    need(c["known"]==c["correct_accepted"]+c["wrong_known_accepted"]+c["known_withheld"] and c["unknown"]==c["unknown_false_accept"]+c["unknown_withheld"],"denominator mismatch")
    return dict(c)|{"known_correct_accept_fraction":c["correct_accepted"]/c["known"] if c["known"] else None,
                    "hard_unknown_false_accept_fraction":c["unknown_false_accept"]/c["unknown"] if c["unknown"] else None}
def calibrate(rows,p):
    options=[]
    for sc in p["dev_score_grid"]:
        for gap in p["dev_gap_grid"]:
            q=counts(rows,(sc,gap))
            if q["unknown"] and q["hard_unknown_false_accept_fraction"]<=.05:
                options.append(((q["correct_accepted"],-q["wrong_known_accepted"],-q["unknown_false_accept"],sc,gap),(sc,gap)))
    return max(options)[1] if options else None
def target(c):
    return c["known_correct_accept_fraction"] is not None and c["known_correct_accept_fraction"]>=.95 and c["hard_unknown_false_accept_fraction"] is not None and c["hard_unknown_false_accept_fraction"]<=.05
def warm_summary(a):
    return {"calls":len(a),"p50_ms":statistics.median(a),"p95_ms":sorted(a)[math.ceil(len(a)*.95)-1]}

def flips(labels,rank0,rank1,t0,t1):
    c=collections.Counter()
    for label,r0,r1 in zip(labels,rank0,rank1):
        a=classify(label,r0,t0);b=classify(label,r1,t1)
        c[a+"->"+b]+=1
        if label is not None:
            x=r0 is not None and r0[0][0]==label;y=r1 is not None and r1[0][0]==label
            c["top1_"+str(int(x))+"->"+str(int(y))]+=1
    return dict(c)
def run():
    p=plan();sel,drop,crops=select(p)
    priv=HERE/"private";priv.mkdir(exist_ok=True)
    no_overwrite(priv/"selection.json",{"plan_sha256":PLAN_SHA,"selected":sel,"dropped":dict(drop)})
    ids=collections.Counter(x["group"] for x in sel);labels=[];reference=[]
    for j,x in enumerate(q for q in sel if q["group"]=="known"):
        for k,r in enumerate(x["render_records"][:2]):
            reference.append(scene(crops[r["sha256"]],rng_for(p["seeds"]["gallery"],j*2+k)))
            labels.append(x["canonical_id"])
    uniform=Bank([desc(native(im,40)) for im in reference],labels)
    bysize={s:Bank([desc(native(im,s)) for im in reference],labels) for s in p["sizes"]}
    need(all(b.ids==uniform.ids and b.labels.tolist()==uniform.labels.tolist() for b in bysize.values()),"different reference exemplars")
    def cases(phase):
        out=[];seed=p["seeds"][phase];group=phase+"_oov";k=2 if phase=="dev" else 3
        for j,x in enumerate(q for q in sel if q["group"] in ("known",group)):
            r=x["render_records"][k]
            for si,s in enumerate(p["sizes"]):
                im=native(scene(crops[r["sha256"]],rng_for(seed,j*8+si),True),s)
                out.append((x["canonical_id"] if x["group"]=="known" else None,s,im))
        return out
    def infer(cases):
        a=[];b=[]
        for label,s,im in cases:
            z=desc(im);a.append((label,uniform.rank(z)));b.append((label,bysize[s].rank(z)))
        return a,b
    dev=cases("dev");a,b=infer(dev);ta=calibrate(a,p);tb=calibrate(b,p)
    devstats={"uniform":counts(a,ta),"matched":counts(b,tb)}
    no_overwrite(priv/"threshold-freeze.json",{"selection_sha256":fsha(priv/"selection.json"),"plan_sha256":PLAN_SHA,"uniform_threshold":ta,"matched_threshold":tb,"dev_counts":devstats})
    # Only after thresholds are frozen do we construct/score the locked test pose.
    test=cases("test");a,b=infer(test)
    stats={"uniform":counts(a,ta),"matched":counts(b,tb)}
    per_size={}
    for s in p["sizes"]:
        ii=[i for i,t in enumerate(test) if t[1]==s]
        per_size[str(s)]={"uniform":counts([a[i] for i in ii],ta),"matched":counts([b[i] for i in ii],tb)}
    times={"uniform":[],"matched":[]}
    for nm in times:
        _,s,im=test[0];(uniform if nm=="uniform" else bysize[s]).rank(desc(im))
    for repeat in range(2):
        for i,(_,s,im) in enumerate(test):
            order=("uniform","matched") if (repeat+i)%2==0 else ("matched","uniform")
            for nm in order:
                t=time.perf_counter_ns();q=(uniform if nm=="uniform" else bysize[s]).rank(desc(im));times[nm].append((time.perf_counter_ns()-t)/1e6)
                need(q==(a[i][1] if nm=="uniform" else b[i][1]),"timed prediction drift")
    out={"scope":p["scope"],"plan_sha256":PLAN_SHA,"source_selection_sha256":fsha(priv/"selection.json"),
         "threshold_freeze_sha256":fsha(priv/"threshold-freeze.json"),"source_asset_manifest_sha256":p["dependency_pins"]["private/3d-full-manifest.json"],
         "render_manifest_collection_sha256":p["dependency_pins"]["render_manifest_list_sha256"],"descriptor_source_sha256":p["dependency_pins"]["board_3d_reference_eval.py"],
         "selected_canonical_class_counts":dict(ids),"excluded_before_scores":dict(drop),"gallery_ref_count_per_bank":len(labels),
         "matched_bank_count":len(bysize),"gallery_memory_uniform_feature_bytes":uniform.feats.nbytes,"gallery_memory_matched_feature_bytes":sum(b.feats.nbytes for b in bysize.values()),
         "dev":devstats,"thresholds":{"uniform":ta,"matched":tb},"dev_95_5_target":{"uniform":target(devstats["uniform"]),"matched":target(devstats["matched"])},
         "locked_test":stats,"locked_test_95_5_pilot_target":{"uniform":target(stats["uniform"]),"matched":target(stats["matched"])},
         "test_per_native_crop_side":per_size,"paired_flips":flips([t[0] for t in test],[x[1] for x in a],[x[1] for x in b],ta,tb),
         "warm_decoded_crop_feature_plus_exact_lookup_ms":{k:warm_summary(v) for k,v in times.items()},
         "real_gameplay_crops":0,"trusted_visual_identities":0,"real_identity_accuracy_measured":False,"qualification_claimed":False,"default_changed":False}
    no_overwrite(HERE/"PUBLIC-AGGREGATE.json",out);print(json.dumps(out,indent=2))
if __name__=="__main__":run()
