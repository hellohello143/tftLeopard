"""Adaptive causal scheduling benchmark on frozen candidate/interval models.
No real media. Only dev gold selects scout threshold; test is locked."""
from __future__ import annotations
import argparse,hashlib,json,os,time
from collections import Counter
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS","1");os.environ.setdefault("OPENBLAS_NUM_THREADS","1");os.environ.setdefault("MKL_NUM_THREADS","1");os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
import numpy as np
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"temporal-chain-v3"));sys.path.insert(0,str(ROOT/"temporal-gap-v2"));sys.path.insert(0,str(ROOT/"temporal-filter"))
from dense_simulate import dataset,COHORTS,VERSION
from schedule import Fixed,Adaptive,run_schedule,sampled_episode,sensor_supported,SCOUT_COST
from chain_model import chain_episode,rank_chain,predict,ChainEventProposer
from train_chain import LOW,event_probability
from train_benchmark import count_metrics,event_counts,event_metrics,bootstrap,match_events
from temporal import eligible
from simulate import FIELDS,digest
HERE=Path(__file__).resolve().parent;PLAN=json.loads((HERE/"plan.json").read_text())

def tune():
    budgets=PLAN["adaptive"]["total_cost_budgets_units_per_second"];grid=PLAN["adaptive"]["scout_threshold_grid"]
    stats={(b,t):Counter() for b in budgets for t in grid};h=hashlib.sha256()
    for e in dataset("dev"):
        h.update(e["source_sha256"].encode());h.update(e["scout_digest"].encode());h.update(digest(e["events"]).encode())
        for (b,t),c in stats.items():
            r=run_schedule(e,Adaptive(b,t));supp,_=sensor_supported(e,r["indices"])
            c.update(supported=len(supp),gold=len(e["events"]),cost=r["cost_units"],seconds=r["source_seconds"],recognitions=r["recognitions"])
    choices={};detail={}
    for b in budgets:
        candidates=[]
        for t in grid:
            c=stats[(b,t)];actual=c["cost"]/c["seconds"]
            detail[f"{b}:{t}"]=dict(c,cost_units_per_second=actual,supported_fraction=c["supported"]/c["gold"] if c["gold"] else None)
            if actual<=b+.05:candidates.append((c["supported"],-actual,t))
        if not candidates:raise ValueError("no development policy within nominal budget")
        choices[str(b)]=max(candidates)[2]
    return {"design":PLAN["adaptive"],"dev_digest":h.hexdigest(),"selected_thresholds":choices,"development_grid":detail}

class SpacingGuard:
    """Event-only confirmation spacing: distinct accepted packets >=200ms
    apart, clear immediately on hidden/missing/hard reset. Not interpolation."""
    def __init__(self):self.last={}
    def apply(self,frame,o,reset):
        if reset:self.last.clear()
        out={}
        for f,a in o.items():
            raw=frame["fields"].get(f,{})
            if not eligible(frame) or raw.get("visibility")!="visible" or not raw.get("candidates"):
                self.last.pop(f,None);out[f]=a;continue
            if a["status"]!="candidate":out[f]=a;continue
            ref=a["current_evidence"];prev=self.last.get(f)
            if prev and (ref["signal_sha256"]==prev[1] or frame["pts"]-prev[0]<200):
                out[f]={"status":"abstain","reason":"event_confirmation_spacing","value":None,"score":None,"evidence":[]}
            else:
                self.last[f]=(frame["pts"],ref["signal_sha256"]);out[f]=a
        return out

def counts_field(o,g,frame):
    c=Counter()
    for f,a in o.items():
        ok=g[f]["eligible"];accepted=a["status"]=="candidate"
        c.update(eligible=int(ok),accepted=int(ok and accepted),correct=int(ok and accepted and a["value"]==g[f]["value"]),ineligible=int(not ok),
                 unsafe_accepted=int(accepted and not ok),unsafe_missing=int(accepted and not frame["fields"][f].get("candidates")))
    return c
def delay_summary(x):
    return {"n":len(x),"median_ms":float(np.median(x)) if x else None,"p95_ms":float(np.percentile(x,95)) if x else None}
def hidden_crossings(pred,e):
    # Audit only on dense oracle, not used by scheduling/recognition. A raw
    # bracket doesn't claim continuous visibility in unsampled time.
    ts={f["pts"]:i for i,f in enumerate(e["frames"])};n=0
    for p in pred:
        lo=ts[p["lower_pts"]];hi=ts[p["upper_pts"]];field=p["field"]
        if any(not e["gold"][i][field]["eligible"] or e["frames"][i]["shot_id"]!=p["shot_id"] for i in range(lo,hi+1)):n+=1
    return n

def evaluate_schedule(sample,base,field_card,event_card):
    rows=chain_episode(sample,base);rank=rank_chain(rows,field_card["model"])
    states={n:Counter() for n in ("strict","high")};props={n:ChainEventProposer() for n in ("strict_spaced","permissive_unspaced","permissive_spaced")}
    guards={n:SpacingGuard() for n in ("strict_spaced","permissive_spaced")};pred={n:[] for n in props}
    for (fr,g,_,_,_,reset),r in zip(rows,rank):
        o=predict(fr,r,field_card["policies"]["strict"],True);hi=predict(fr,r,field_card["policies"]["high"],True)
        states["strict"].update(counts_field(o,g,fr));states["high"].update(counts_field(hi,g,fr))
        low=predict(fr,r,LOW,False)
        pred["strict_spaced"].extend(props["strict_spaced"].step(fr,guards["strict_spaced"].apply(fr,o,reset),reset))
        pred["permissive_unspaced"].extend(props["permissive_unspaced"].step(fr,low,reset))
        pred["permissive_spaced"].extend(props["permissive_spaced"].step(fr,guards["permissive_spaced"].apply(fr,low,reset),reset))
    pred["permissive_spaced_cue_only"]=[x for x in pred["permissive_spaced"] if x["action_hypothesis"]]
    model=event_card["event_models"]["robust"];threshold=event_card["event_policies"]["robust"]["threshold"]
    pred["verified_policy"]=[x for x in pred["permissive_spaced"] if event_probability(model,x)>=threshold]
    return states,pred

def evaluate(split,chosen,base,field_card,event_card):
    names=("fixed_2fps","fixed_5fps","fixed_10fps","adaptive_3.5units","adaptive_5units")
    enames=("strict_spaced","permissive_unspaced","permissive_spaced","permissive_spaced_cue_only","verified_policy")
    cs={n:Counter() for n in names};fields={n:{p:Counter() for p in ("strict","high")} for n in names};fgroup={n:{p:[] for p in ("strict","high")} for n in names}
    events={n:{k:Counter() for k in enames} for n in names};eg={n:{k:[] for k in enames} for n in names};widths={n:{k:[] for k in enames} for n in names};lat={n:{k:[] for k in enames} for n in names}
    attempts={n:[] for n in names};h=hashlib.sha256();all_gold=0;all_visible=0;all_frames=0;all_ineligible=0
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(e["scout_digest"].encode());h.update(digest(e["events"]).encode())
        dense_visible=sum(g[f]["eligible"] for g in e["gold"] for f in FIELDS);all_visible+=dense_visible;all_gold+=len(e["events"]);all_frames+=len(e["frames"]);all_ineligible+=len(e["frames"])*len(FIELDS)-dense_visible
        policies={"fixed_2fps":Fixed(2),"fixed_5fps":Fixed(5),"fixed_10fps":Fixed(10),"adaptive_3.5units":Adaptive(3.5,chosen["3.5"]),"adaptive_5units":Adaptive(5,chosen["5.0"])}
        for n,pol in policies.items():
            started=time.perf_counter();r=run_schedule(e,pol);indices=r["indices"];sensor,first=sensor_supported(e,indices);attempts[n]+=first
            sample=sampled_episode(e,indices);fres,pred=evaluate_schedule(sample,base,field_card,event_card)
            cs[n].update(recognitions=r["recognitions"],scout_samples=r["scout_samples"],source_seconds=r["source_seconds"],cost_units=r["cost_units"],dense_visible=dense_visible,
                         dense_events=len(e["events"]),sensor_supported=len(sensor),first_attempt=len(first),cpu_seconds=time.perf_counter()-started)
            for p,c in fres.items():
                fields[n][p].update(c);fgroup[n][p].append(dict(c))
            for k,pp in pred.items():
                c=event_counts(pp,e["events"]);hits=match_events(pp,e["events"])
                z={a:b for a,b in c.items() if isinstance(b,int)}
                z.update(sensor_supported_gold=len(sensor),sensor_supported_matched=sum(i in sensor for i in hits.values()),
                         hidden_crossings=hidden_crossings(pp,e),action_confirmed=sum(bool(x["action_confirmed"]) for x in pp))
                events[n][k].update(z);eg[n][k].append(z);widths[n][k]+=c["widths"];lat[n][k]+=c["latency"]
    result={}
    for n,c in cs.items():
        z=dict(c);seconds=c["source_seconds"]
        z.update(recognition_fps=c["recognitions"]/seconds,relative_cost_per_second=c["cost_units"]/seconds,
                 supported_fraction=c["sensor_supported"]/c["dense_events"] if c["dense_events"] else None,
                 first_attempt_fraction=c["first_attempt"]/c["dense_events"] if c["dense_events"] else None,
                 first_attempt_latency=delay_summary(attempts[n]),
                 cost_sensitivity={str(x):(c["recognitions"]+x*c["scout_samples"])/seconds for x in (.01,.05,.10)})
        fr={}
        for p,c0 in fields[n].items():
            ee=count_metrics(c0);ee["correct_per_dense_human_visible"]=c0["correct"]/c["dense_visible"]
            ee["correct_per_recognition_unit"]=c0["correct"]/c["cost_units"]
            fr[p]={"overall":ee,"precision_ci_episode_bootstrap":bootstrap(fgroup[n][p],("correct","accepted")),
                   "coverage_ci_episode_bootstrap":bootstrap(fgroup[n][p],("accepted","eligible"))}
        er={}
        for k,c0 in events[n].items():
            vv=event_metrics(dict(c0,widths=widths[n][k],latency=lat[n][k]));vv["sensor_supported_recall"]=c0["sensor_supported_matched"]/c0["sensor_supported_gold"] if c0["sensor_supported_gold"] else None
            vv["p95_matched_latency_ms"]=float(np.percentile(lat[n][k],95)) if lat[n][k] else None
            vv["matched_per_relative_cost_unit"]=c0["matched"]/c["cost_units"]
            vv["precision_ci_episode_bootstrap"]=bootstrap(eg[n][k],("matched","predicted"));er[k]=vv
        result[n]={"schedule":z,"field_models":fr,"events":er}
    return {"episodes":COHORTS[split][0],"dense_frames":all_frames,"dense_human_visible_fields":all_visible,"dense_ineligible_fields":all_ineligible,
            "dense_gold_events":all_gold,"digest":h.hexdigest(),"policies":result}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for n in ("base","field-model","event-model","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();t=time.perf_counter()
    b=json.loads(a.base.read_text());fc=json.loads(a.field_model.read_text());ec=json.loads(a.event_model.read_text())
    if fc["base_model_sha256"]!=sha(a.base) or ec["field_model_sha256"]!=sha(a.field_model):raise ValueError("checkpoint mismatch")
    base=b["models"][fc["base_model_name"]];chosen=tune();a.out.mkdir(parents=True,exist_ok=True)
    chosen.update(plan_sha256=sha(HERE/"plan.json"),generator=VERSION,base_model_sha256=sha(a.base),field_model_sha256=sha(a.field_model),event_model_sha256=sha(a.event_model),
                  status="generated_schedule_policy_only")
    (a.out/"scheduling-policy.json").write_text(json.dumps(chosen,indent=2)+"\n")
    print("dev thresholds frozen",chosen["selected_thresholds"],round(time.perf_counter()-t,1),flush=True)
    report={"status":"synthetic_dense_sensor_only","policy_sha256":sha(a.out/"scheduling-policy.json"),"holdouts":{}}
    for s in ("mixed","novel_shift"):
        r=evaluate(s,chosen["selected_thresholds"],base,fc,ec);report["holdouts"][s]=r
        for n,v in r["policies"].items():
            z=v["schedule"];f=v["field_models"]["strict"]["overall"];ev=v["events"]["permissive_spaced"]
            print(s,n,"cost",round(z["relative_cost_per_second"],3),"fps",round(z["recognition_fps"],3),"support",z["sensor_supported"],z["dense_events"],
                  "field",round(f["precision"] or 0.,4),round(f["correct_per_dense_human_visible"],4),"event",ev["matched"],ev["predicted"],
                  "median_delay",ev["median_matched_latency_ms"],flush=True)
    report["seconds_total"]=round(time.perf_counter()-t,3);(a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
