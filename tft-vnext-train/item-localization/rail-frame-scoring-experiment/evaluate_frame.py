"""Fresh generated full hinted-frame scoring benchmark, unchanged model/cutoff."""
import argparse,hashlib,json,statistics,sys,time
from pathlib import Path
import numpy as np
from score_frame import predict_frame,predict_groupwise,ROW_CAP
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"tft-vnext-train"/"item-localization"/"slot_discovery.py").is_file())
PRIOR=ROOT/"tft-vnext-train"/"item-localization"/"rail-lattice-vector-experiment"
if not (PRIOR/"lattice_vector.py").is_file():PRIOR=ROOT/"tft-progress"/"current-item-rail-lattice-vector-2027-01-01-1450"
for p,sha in ((PRIOR/"lattice_vector.py","ab808bb690a7d3637ad5297d586f10bd6c4dc167"),
              (PRIOR/"evaluate_vector.py","1e7dbd96be9ce64ffe10ae0acdf536476deebfc9")):
 b=p.read_bytes()
 if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!=sha:raise ValueError(f"dependency drift: {p.name}")
sys.path.insert(0,str(PRIOR))
import evaluate_vector as v
from support_batch import candidates_batch
from support import select
from lattice_vector import discover_lattice as vector_lattice
FAMILIES={"normal":(1991000,12),"degraded":(1992000,12),"shift":(1993000,12),"controls":(1994000,24)}
STRESS_SEEDS=(1995000,1995001)
THRESHOLD=.55
REPEATS=3

def run(fn,model,rgb,groups):
    hints=[(roi,size) for roi,size,_ in groups]
    t=time.perf_counter_ns()
    rows,calls=fn(model,rgb,hints,candidates_batch,v.discover,vector_lattice,select,v.iou,THRESHOLD)
    return (time.perf_counter_ns()-t)/1e6,rows,calls

def compare(a,b):
    assert len(a)==len(b)
    for x,y in zip(a,b):
        assert x[0]==y[0]
        assert x[1].shape==y[1].shape and x[1].dtype==y[1].dtype and x[1].tobytes()==y[1].tobytes()
        assert x[2].dtype==y[2].dtype and x[2].tobytes()==y[2].tobytes()
        assert x[3]==y[3]

def frame_sets():
    v.FAMILIES=FAMILIES
    yield from v.frame_groups()
    # Separate throughput stress only. Duplicate the same legitimate caller
    # hint set to exceed the cap; do not count repeated boxes as new accuracy.
    from item_synthetic import draw_scene
    for seed in STRESS_SEEDS:
        rgb,hints=draw_scene(seed,"challenge")
        H,W=rgb.shape[:2];pools={}
        for h in hints:pools.setdefault(h["container_id"],[]).append(h)
        groups=[]
        for hs in pools.values():
            hb=[h["hint_xyxy"] for h in hs]
            roi=[max(0,min(b[0] for b in hb)-3),max(0,min(b[1] for b in hb)-3),min(W,max(b[2] for b in hb)+3),min(H,max(b[3] for b in hb)+3)]
            size=float(np.median([b[2]-b[0] for b in hb]))
            groups.append((roi,size,[]))
        yield "duplicated_hint_stress",seed,rgb,groups*10

def stats(x):return {"p50":float(np.quantile(x,.5)),"p95":float(np.quantile(x,.95))}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    model,training=v.fit();fns=(predict_groupwise,predict_frame);report={}
    for i,(family,seed,rgb,groups) in enumerate(frame_sets()):
        if not groups:continue
        warm=[run(f,model,rgb,groups) for f in fns];compare(warm[0][1],warm[1][1])
        z=report.setdefault(family,{"frames":0,"groups":0,"entries":0,"max_entries_per_frame":0,"empty_groups":0,"tp_fp_fn":[0,0,0],"model_calls":[0,0],"max_calls_per_frame":[0,0],"frame_ms":[[],[]],"ratios":[]})
        z["frames"]+=1;z["groups"]+=len(groups)
        n=sum(len(r[0]) for r in warm[0][1]);z["entries"]+=n;z["max_entries_per_frame"]=max(n,z["max_entries_per_frame"])
        for j in range(2):
            z["model_calls"][j]+=warm[j][2];z["max_calls_per_frame"][j]=max(z["max_calls_per_frame"][j],warm[j][2])
        for (_,_,gt),row in zip(groups,warm[0][1]):
            z["empty_groups"]+=not bool(row[3])
            if family!="duplicated_hint_stress":z["tp_fp_fn"]=(np.asarray(z["tp_fp_fn"])+v.match(row[3],gt)).astype(int).tolist()
        samples=[[],[]]
        for rep in range(REPEATS):
            pair=[None,None]
            for j in ((i+rep)%2,1-(i+rep)%2):pair[j]=run(fns[j],model,rgb,groups)
            compare(pair[0][1],pair[1][1])
            assert pair[0][2]==warm[0][2] and pair[1][2]==warm[1][2]
            for j in range(2):samples[j].append(pair[j][0])
            z["ratios"].append(pair[1][0]/pair[0][0])
        for j in range(2):z["frame_ms"][j].append(statistics.median(samples[j]))
    for family,z in report.items():
        if family=="duplicated_hint_stress":z.pop("tp_fp_fn")
        else:
            tp,fp,fn=z["tp_fp_fn"];z["precision"]=tp/max(1,tp+fp);z["recall"]=tp/max(1,tp+fn);z["f1"]=2*tp/max(1,2*tp+fp+fn)
        z["frame_ms"]={"groupwise":stats(z["frame_ms"][0]),"frame_batch":stats(z["frame_ms"][1])}
        z["ratios"]={"median":statistics.median(z["ratios"]),"frame_batch_wins":sum(x<1 for x in z["ratios"]),"pairs":len(z["ratios"])}
    payload={"scope":"Original generated hinted groups only; no new recognition route, thresholds or model. Exact feature/probability bits and selected per-group rows. Full hinted-frame timing includes prior vectorized lattice, batched feature extraction, concatenation, model calls and per-group NMS; not full-frame detector acquisition or upstream localization. Stress repeats identical hint workloads solely for throughput/cap, no accuracy denominator.","row_cap":ROW_CAP,"families":FAMILIES,"stress_seeds":STRESS_SEEDS,"warmup":1,"repeats":REPEATS,"training":training,"results":report}
    a.out.write_text(json.dumps(payload,indent=2)+"\n")
    print(json.dumps(payload,indent=2),flush=True)
if __name__=="__main__":main()
