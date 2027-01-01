"""Frozen fresh synthetic parity and full hinted-frame timing for batched features."""
import argparse, json, sys,time,hashlib,statistics
from pathlib import Path
import numpy as np
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"tft-vnext-train"/"item-localization"/"slot_discovery.py").is_file())
BASE=ROOT/"tft-vnext-train"/"item-localization"/"rail-support-experiment"
if not (BASE/"support.py").is_file():BASE=ROOT/"tft-progress"/"current-item-rail-support-2027-01-01-1426"
for path,ref in ((BASE/"support.py","b6010da8d2462e0926a806de40c9ca9c55bbbd77"),(BASE/"evaluate_support.py","3e8ebefbdaeb97adfa6e5f001e998c8e03c614ff")):
 b=path.read_bytes()
 if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=ref:raise ValueError(f"dependency drift {path.name}")
sys.path.insert(0,str(BASE))
from support import candidates,select
from evaluate_support import fit,degraded,controls,draw_scene,discover,discover_lattice,iou,match
BATCH_BASE=ROOT/"tft-vnext-train"/"item-localization"/"rail-support-batch-experiment"
if not (BATCH_BASE/"support_batch.py").is_file():BATCH_BASE=ROOT/"tft-progress"/"current-item-rail-batch-2027-01-01-1443"
b=(BATCH_BASE/"support_batch.py").read_bytes()
if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!="b3ef3544b93b99b61dad3b4560b16cd81dda5102":raise ValueError("batch dependency drift")
sys.path.insert(0,str(BATCH_BASE))
from support_batch import candidates_batch
from lattice_vector import discover_lattice as vector_lattice
THRESHOLD=.55
FAMILIES={"normal":(1981000,8),"degraded":(1982000,8),"shift":(1983000,8),"controls":(1984000,24)}
REPEATS=3

def frame_groups():
    for family,(start,n) in FAMILIES.items():
        for j in range(n):
            seed=start+j
            if family=="controls":
                f=("flat","clutter","single","incomplete")[j//6]
                rgb,roi,size,gt=controls(seed,f)
                yield f,seed,rgb,[(roi,size,gt)]
                continue
            rgb,hints=draw_scene(seed,"challenge")
            if family!="normal":rgb=degraded(rgb,seed,family=="shift")
            H,W=rgb.shape[:2];pools={}
            for h in hints:pools.setdefault(h["container_id"],[]).append(h)
            groups=[]
            for hs in pools.values():
                hb=[h["hint_xyxy"] for h in hs]
                roi=[max(0,min(b[0] for b in hb)-3),max(0,min(b[1] for b in hb)-3),min(W,max(b[2] for b in hb)+3),min(H,max(b[3] for b in hb)+3)]
                size=float(np.median([b[2]-b[0] for b in hb]))
                gt=[h["truth_xyxy"] for h in hs if h["truth_state"]!="unknown"]
                groups.append((roi,size,gt))
            yield family,seed,rgb,groups

def run_frame(model,fn,rgb,groups):
    ts=[];stages=[];rows=[];t=time.perf_counter_ns()
    for roi,size,gt in groups:
        s=time.perf_counter_ns()
        prior_rows=[];prior_ms=[]
        def timed_prior(*args,**kwargs):
            start=time.perf_counter_ns();out=fn(*args,**kwargs)
            prior_ms.append((time.perf_counter_ns()-start)/1e6)
            prior_rows.extend(out)
            return out
        entries,x=candidates_batch(rgb,roi,size,discover,timed_prior)
        before_model=time.perf_counter_ns()
        p=model.predict_proba(x)[:,1] if len(entries) else np.empty(0,dtype=np.float64)
        pred=select(entries,p,THRESHOLD,iou)
        end=time.perf_counter_ns()
        ts.append((end-s)/1e6);stages.append(((before_model-s)/1e6,(end-before_model)/1e6,prior_ms[0]))
        rows.append((entries,x,p,pred,prior_rows))
    return (time.perf_counter_ns()-t)/1e6,ts,stages,rows

def compare(old,new):
    assert len(old)==len(new)
    for x,y in zip(old,new):
        assert x[0]==y[0],"candidate order or fields changed"
        assert x[1].shape==y[1].shape and x[1].dtype==y[1].dtype and x[1].tobytes()==y[1].tobytes(),"feature bits changed"
        assert x[2].dtype==y[2].dtype and x[2].tobytes()==y[2].tobytes(),"score bits changed"
        assert x[3]==y[3],"accepted output changed"
        assert x[4]==y[4],"exact prior lattice records changed"

def stats(v):
    return {"p50":float(np.quantile(v,.5)),"p95":float(np.quantile(v,.95))}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    model,train=fit();report={}
    for i,(family,seed,rgb,groups) in enumerate(frame_groups()):
        fns=(discover_lattice,vector_lattice)
        # Warm once and independently check outputs before timing; no threshold changes.
        warm=[run_frame(model,fn,rgb,groups) for fn in fns];compare(warm[0][3],warm[1][3])
        if not groups:continue
        old=warm[0][3];z=report.setdefault(family,{"groups":0,"frames":0,"entries":0,"max_entries":0,"tp_fp_fn":[0,0,0],"empty_groups":0,
            "frame_ms":[[],[]],"group_ms":[[],[]],"candidate_stage_ms":[[],[]],"model_nms_ms":[[],[]],"lattice_ms":[[],[]],"frame_pair_ratio":[]})
        z["frames"]+=1;z["groups"]+=len(groups)
        for (_,_,gt),r in zip(groups,old):
            n=len(r[0]);z["entries"]+=n;z["max_entries"]=max(z["max_entries"],n)
            z["tp_fp_fn"]=(np.array(z["tp_fp_fn"])+match(r[3],gt)).astype(int).tolist()
            z["empty_groups"]+=not bool(r[3])
        sample=[[],[]];sample_group=[[],[]];sample_stages=[[],[]]
        for rep in range(REPEATS):
            pair=[None,None]
            for j in ((i+rep)%2,1-(i+rep)%2):pair[j]=run_frame(model,fns[j],rgb,groups)
            compare(pair[0][3],pair[1][3])
            z["frame_pair_ratio"].append(pair[1][0]/pair[0][0])
            for j in range(2):
                sample[j].append(pair[j][0]);sample_group[j].append(pair[j][1]);sample_stages[j].append(pair[j][2])
        for j in range(2):
            z["frame_ms"][j].append(statistics.median(sample[j]))
            z["group_ms"][j].extend(np.median(sample_group[j],axis=0).tolist())
            m=np.median(sample_stages[j],axis=0)
            z["candidate_stage_ms"][j].extend(m[:,0].tolist());z["model_nms_ms"][j].extend(m[:,1].tolist());z["lattice_ms"][j].extend(m[:,2].tolist())
    for z in report.values():
        tp,fp,fn=z["tp_fp_fn"];z["precision"]=tp/max(1,tp+fp);z["recall"]=tp/max(1,tp+fn);z["f1"]=2*tp/max(1,2*tp+fp+fn)
        for k in ("frame_ms","group_ms","candidate_stage_ms","model_nms_ms","lattice_ms"):
            z[k]={"baseline":stats(z[k][0]),"batch":stats(z[k][1])}
        z["frame_pair_ratio"]={"median":statistics.median(z["frame_pair_ratio"]),"batch_wins":sum(v<1 for v in z["frame_pair_ratio"]),"pairs":len(z["frame_pair_ratio"])}
        z["max_context_bytes"]=z["max_entries"]*36*36*3*4
    payload={"scope":"Original generated heldout approximate container ROI and noisy size hints; new seeds, no external pixels. Exact same trained synthetic model/cutoff .55, same hypothesis scoring and selection; prior lattice vectorization. Exact prior candidate record equality and bitwise feature and probability equality, identical returned candidates checked on warm and all repeats. Per-group and hinted-frame times include extraction, model/NMS, exclude model fit/image synthesis and upstream ROI localization; not full-frame gameplay inference or real accuracy.","families":FAMILIES,"warmup":1,"repeats":REPEATS,"training":train,"results":report}
    a.out.write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload,indent=2),flush=True)
if __name__=="__main__":main()
