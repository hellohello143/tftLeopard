"""Expanded generated-sensor experiment with frozen new holdouts and prior
checkpoint regressions. No tuning on test results and no real game claims."""
from __future__ import annotations
import argparse,hashlib,json,os,time
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS","1");os.environ.setdefault("OPENBLAS_NUM_THREADS","1");os.environ.setdefault("MKL_NUM_THREADS","1");os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from collections import Counter
from gap_simulate import dataset,size,NEW,VERSION
from gap_model import stream_for,BASE_FEATURES,TIME_FEATURES,RICH_FEATURES,GAP_FEATURES
from temporal import probability,EventProposer,eligible
from simulate import FIELDS,digest
from train_benchmark import count_metrics,event_counts,event_metrics,bootstrap
ROOT=Path(__file__).resolve().parent;PLAN=json.loads((ROOT/"plan.json").read_text())
TRAIN=tuple(x[0] for x in PLAN["train"]);CAL=tuple(x[0] for x in PLAN["calibration"])
TEST=tuple(x[0] for x in PLAN["prior_frozen_replay"]+PLAN["new_holdout"])
MODES=("causal_rich","causal_gap_aware")
NAMES=("expanded_original","expanded_gap_aware")
MIN=PLAN["gate"]["minimum_accepted_per_field_per_domain"]

def batch_probability(model,x):
    """Exact portable JSON-tree scoring; batching does not share information
    across rows. Verify against per-row runtime and sklearn during fit."""
    if not len(x):return np.empty(0)
    x=np.asarray(x,dtype=np.float64)
    if model.get("score_type")!="hist_gbm":
        return np.array([probability(model,row.tolist()) for row in x])
    z=np.full(len(x),model["intercept"],dtype=np.float64);rowids=np.arange(len(x))
    for tree in model["trees"]:
        tree=np.asarray(tree,dtype=np.float64);leaf=tree[:,0].astype(bool);feature=tree[:,1].astype(int)
        left=tree[:,3].astype(int);right=tree[:,4].astype(int);idx=np.zeros(len(x),dtype=np.int32)
        while True:
            active=~leaf[idx]
            if not active.any():break
            ai=idx[active];thr=tree[ai,2];cols=feature[ai]
            idx[active]=np.where(x[rowids[active],cols]<=thr,left[ai],right[ai])
        z+=tree[idx,5]
    return 1/(1+np.exp(-np.clip(z,-700,700)))

def extract(e,modes):
    streams={m:stream_for(m) for m in modes};frames=[]
    for frame,gold in zip(e["frames"],e["gold"]):
        frames.append((frame,gold,{m:s.transform(frame) for m,s in streams.items()}))
    return frames

def fit():
    data={m:[] for m in MODES};truth={m:[] for m in MODES};digests={}
    for split in TRAIN:
        h=hashlib.sha256()
        for e in dataset(split):
            h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
            a={m:[] for m in MODES};y={m:[] for m in MODES}
            for _,gold,feats in extract(e,MODES):
                for m,(fs,_) in feats.items():
                    for f,rows in fs.items():
                        for r in rows:a[m].append(r["x"]);y[m].append(int(gold[f]["eligible"] and r["candidate"]==gold[f]["value"]))
            for m in MODES:data[m].append(np.asarray(a[m],dtype=np.float32));truth[m].append(np.asarray(y[m],dtype=np.uint8))
        digests[split]=h.hexdigest();print("collected",split,flush=True)
    models={}
    for mode,name in zip(MODES,NAMES):
        x=np.concatenate(data.pop(mode));y=np.concatenate(truth.pop(mode))
        gb=HistGradientBoostingClassifier(max_iter=85,max_leaf_nodes=24,learning_rate=.10,min_samples_leaf=70,l2_regularization=2.,
                                         early_stopping=False,random_state=0).fit(x,y)
        trees=[]
        for pred in gb._predictors:
            trees.append([[bool(v["is_leaf"]),int(v["feature_idx"]),float(v["num_threshold"]),int(v["left"]),int(v["right"]),float(v["value"])] for v in pred[0].nodes])
        features=BASE_FEATURES+TIME_FEATURES+RICH_FEATURES+(GAP_FEATURES if mode=="causal_gap_aware" else ())
        model=dict(name=name,mode=mode,score_type="hist_gbm",features=list(features),trees=trees,intercept=float(gb._baseline_prediction[0,0]),
                   training_rows=len(y),positive_rows=int(y.sum()),training_sklearn_version=sklearn.__version__)
        ids=np.random.default_rng(787).choice(len(x),2000,replace=False)
        lib=gb.predict_proba(x[ids])[:,1];bat=batch_probability(model,x[ids]);one=np.array([probability(model,r.tolist()) for r in x[ids]])
        error=float(max(abs(lib-bat).max(),abs(one-bat).max()));assert error<1e-9,error
        model["json_export_max_probability_error_2000_train_rows"]=error
        models[name]=model;print("fit",name,len(x),flush=True)
    return models,digests

def fill_scores(features,models):
    """Each model scored against just its current feature rows. Return rows
    indexed by frame/field, rank only within each present candidate list."""
    scores={}
    for name,model in models.items():
        allrows=[];groups=[]
        for _,_,fs in features:
            per={}
            for f,rows in fs[model["mode"]][0].items():
                i=len(allrows);allrows.extend(rows);per[f]=(i,len(rows))
            groups.append(per)
        vals=batch_probability(model,[r["x"] for r in allrows]);ranked=[]
        for per in groups:
            ranked.append({f:sorted(((float(vals[j]),allrows[j]) for j in range(i,i+l)),key=lambda z:(-z[0],z[1]["rank"])) for f,(i,l) in per.items()})
        scores[name]=ranked
    return scores

def collect_cal(models,split):
    h=hashlib.sha256();out={n:{f:[] for f in FIELDS} for n in models}
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        fs=extract(e,MODES);pred=fill_scores(fs,models)
        for i,(_,gold,_) in enumerate(fs):
            for n in models:
                for f in FIELDS:
                    if not gold[f]["eligible"]:continue
                    a=pred[n][i][f]
                    if a:
                        s,r=a[0];margin=s-(a[1][0] if len(a)>1 else 0.)
                        out[n][f].append((s,margin,int(r["candidate"]==gold[f]["value"])))
                    else:out[n][f].append((-1.,-1.,0))
    return out,h.hexdigest()

def choose(domains,target):
    result={}
    for n in NAMES:
        policy={}
        for f in FIELDS:
            arrays=[np.array(d[n][f]) for d in domains];best=None
            for margin in (0.,.025,.05,.10,.15):
                for threshold in np.r_[np.arange(.40,.991,.01),.995,.998]:
                    cs=[]
                    for a in arrays:
                        ix=(a[:,0]>=threshold)&(a[:,1]>=margin);cnt=int(ix.sum());k=int(a[ix,2].sum());cs.append((cnt,k,len(a)))
                    if any(c<MIN or k/c<target for c,k,_ in cs):continue
                    order=(sum(c for c,k,l in cs),sum(k for c,k,l in cs),threshold,margin)
                    if best is None or order>best[0]:best=(order,float(threshold),float(margin),cs)
            if best:_,t,m,cs=best;status="calibration_target_met"
            else:t,m,cs,status=1.0001,0.,[(0,0,len(a)) for a in arrays],"unsupported_on_calibration"
            policy[f]={"threshold":t,"margin":m,"status":status,"calibration":{
                split:{"accepted":c,"correct":k,"eligible":l,"precision":k/c if c else None,"coverage":c/l} for split,(c,k,l) in zip(CAL,cs)}}
        result[n]=policy
    return result

def predict(frame,ranked,policy):
    """Identical candidate selection and output contract as Observer; no
    evidence is added by batch scoring and only the current candidates rank."""
    out={}
    for f,rows in ranked.items():
        if not rows:
            out[f]={"status":"abstain","reason":"ineligible_view_or_missing","value":None,"score":None,"evidence":[]};continue
        score,r=rows[0];margin=score-(rows[1][0] if len(rows)>1 else 0.)
        accepted=score>=policy[f]["threshold"] and margin>=policy[f]["margin"]
        out[f]={"status":"candidate" if accepted else "abstain","reason":None if accepted else "confidence_or_margin",
                "value":r["candidate"] if accepted else None,"score":round(score,8),"current_evidence":r["ref"] if accepted else None,
                "evidence":r["parents"] if accepted else [],"auxiliary_cue_evidence":r.get("auxiliary_cue_evidence",[]) if accepted else [],
                "context_ref":r.get("context_ref") if accepted else None,"availability_pts":frame["pts"] if accepted else None,
                "scope":"causal_synthetic_candidate","runner_margin":round(margin,8)}
    return out

def evaluate(models,aliases,policies,split):
    modes=tuple(set(m["mode"] for m in models.values()));names=tuple(aliases)
    allc={n:Counter() for n in names};groups={n:[] for n in names}
    slice_keys=("candidate_available","visible_ocr_missing","after_visible_ocr_miss","after_cut_or_view_reset","overlay","ineligible")
    slices={n:{s:Counter() for s in slice_keys} for n in names};fields={n:{f:Counter() for f in FIELDS} for n in names}
    ec={n:Counter() for n in names};eg={n:[] for n in names};widths={n:[] for n in names};lat={n:[] for n in names};h=hashlib.sha256();started=time.perf_counter();frames_count=0
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode());group={n:Counter() for n in names}
        fs=extract(e,modes);scores=fill_scores(fs,models);events={n:EventProposer() for n in names};pred={n:[] for n in names}
        missed={f:False for f in FIELDS};postmiss={f:0 for f in FIELDS};postreset=0
        for i,(frame,gold,factors) in enumerate(fs):
            frames_count+=1;raw=frame["fields"]
            reset=factors[MODES[0]][1]
            if reset:
                postreset=2;missed={f:False for f in FIELDS};postmiss={f:0 for f in FIELDS}
            tags={}
            for f in FIELDS:
                v=raw.get(f,{});vis=v.get("visibility")=="visible" and eligible(frame)
                available=vis and bool(v.get("candidates"))
                if not vis:missed[f]=False;postmiss[f]=0
                elif not available:missed[f]=True;postmiss[f]=0
                elif missed[f]:postmiss[f]=2;missed[f]=False
                tags[f]=["candidate_available"] if available else ["visible_ocr_missing"] if vis else ["ineligible"]
                if postmiss[f]>0 and available:tags[f].append("after_visible_ocr_miss");postmiss[f]-=1
                if postreset>0:tags[f].append("after_cut_or_view_reset")
                if frame["quality"]=="overlay":tags[f].append("overlay")
            postreset=max(0,postreset-1)
            for name,model_name in aliases.items():
                mode=models[model_name]["mode"]
                obs=predict(frame,scores[model_name][i],policies[name])
                for f,a in obs.items():
                    ok=gold[f]["eligible"];accepted=a["status"]=="candidate"
                    c=Counter(eligible=int(ok),accepted=int(ok and accepted),correct=int(ok and accepted and a["value"]==gold[f]["value"]),
                              ineligible=int(not ok),unsafe_accepted=int(accepted and not ok),
                              unsafe_missing=int(accepted and not raw.get(f,{}).get("candidates")))
                    allc[name].update(c);group[name].update(c);fields[name][f].update(c)
                    for s in tags[f]:slices[name][s].update(c)
                pred[name].extend(events[name].step(frame,obs,factors[mode][1]))
        for name in names:
            groups[name].append(dict(group[name]));res=event_counts(pred[name],e["events"])
            vals={k:v for k,v in res.items() if isinstance(v,int)}
            vals["confirmed_causes"]=sum(int(p["action_confirmed"]) for p in pred[name])
            ec[name].update(vals);eg[name].append(vals);widths[name]+=res["widths"];lat[name]+=res["latency"]
    out={}
    for n in names:
        out[n]={"overall":count_metrics(allc[n]),"precision_ci_episode_bootstrap":bootstrap(groups[n],("correct","accepted")),
                "coverage_ci_episode_bootstrap":bootstrap(groups[n],("accepted","eligible")),"fields":{f:count_metrics(c) for f,c in fields[n].items()},
                "slices":{s:count_metrics(c) for s,c in slices[n].items()},"events":event_metrics(dict(ec[n],widths=widths[n],latency=lat[n]))}
    return {"episodes":size(split),"frames":frames_count,"digest":h.hexdigest(),"seconds_generate_infer_score":round(time.perf_counter()-started,3),"models":out}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--previous",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    start=time.perf_counter();prev=json.loads(a.previous.read_text());new,train_digests=fit();cal=[];cal_digests={}
    for split in CAL:
        r,h=collect_cal(new,split);cal.append(r);cal_digests[split]=h;print("cal scores",split,flush=True)
    strict=choose(cal,.95);high=choose(cal,.975)
    models={"previous_rich":prev["models"]["rich_gbm_causal_strict"],**new};aliases={
        "previous_rich_strict":"previous_rich","previous_rich_balanced":"previous_rich",
        "expanded_original_rich_strict":"expanded_original","expanded_gap_aware_strict":"expanded_gap_aware","expanded_gap_aware_high":"expanded_gap_aware"}
    policies={"previous_rich_strict":prev["policies"]["rich_gbm_causal_strict"],"previous_rich_balanced":prev["policies"]["rich_gbm_causal_balanced"],
              "expanded_original_rich_strict":strict["expanded_original"],"expanded_gap_aware_strict":strict["expanded_gap_aware"],
              "expanded_gap_aware_high":high["expanded_gap_aware"]}
    card={"status":"synthetic_generated_sensor_only","generator":VERSION,"plan_sha256":hashlib.sha256((ROOT/"plan.json").read_bytes()).hexdigest(),
          "previous_model_sha256":hashlib.sha256(a.previous.read_bytes()).hexdigest(),"train_digests":train_digests,"cal_digests":cal_digests,
          "new_family_definitions":NEW,"models":{n:models[m] for n,m in aliases.items()},"policies":policies,"scope":"causal_generated_candidate_only"}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"model.json").write_text(json.dumps(card,separators=(",",":"))+"\n")
    print("weights/gates frozen",round(time.perf_counter()-start,1),flush=True)
    report={"status":"synthetic_generated_sensor_only","model_sha256":hashlib.sha256((a.out/"model.json").read_bytes()).hexdigest(),
            "prior_frozen_replay":{},"new_holdout":{}}
    for s in TEST:
        b="prior_frozen_replay" if s.startswith("rich_") else "new_holdout";r=evaluate(models,aliases,policies,s);report[b][s]=r
        print(s,[(n,round(m["overall"]["precision"] or 0,4),round(m["overall"]["coverage"] or 0,4),m["overall"]["unsafe_accepted"],m["overall"]["unsafe_missing"],m["events"]["matched"],m["events"]["predicted"]) for n,m in r["models"].items()],flush=True)
    report["seconds_total"]=round(time.perf_counter()-start,3);(a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
