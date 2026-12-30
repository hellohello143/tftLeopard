"""Fresh reserve/backoff comparison; model weights/thresholds fixed."""
from __future__ import annotations
import argparse,itertools,hashlib,json,os,time
from pathlib import Path
from collections import Counter
os.environ.setdefault("OMP_NUM_THREADS","1");os.environ.setdefault("OPENBLAS_NUM_THREADS","1");os.environ.setdefault("MKL_NUM_THREADS","1");os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
import numpy as np
from reserve_sim import dataset,COHORTS,VERSION
from reserve_policy import Reserve,run
from schedule import Fixed,Adaptive,sampled_episode,sensor_supported
from benchmark_sampling import evaluate_schedule,hidden_crossings,delay_summary
from train_benchmark import count_metrics,event_counts,event_metrics,bootstrap,match_events
from simulate import FIELDS,digest
HERE=Path(__file__).resolve().parent;PLAN=json.loads((HERE/"plan.json").read_text())
def tune():
    grid=PLAN["policy_grid"]
    keys=list(itertools.product(grid["scout_threshold"],grid["missing_fraction_backoff"],grid["idle_credit"]))
    stats={k:Counter() for k in keys};fixed=Counter();hashes={}
    for s in ("dev_mixed","dev_outage"):
        h=hashlib.sha256()
        for e in dataset(s):
            h.update(e["source_sha256"].encode());h.update(e["scout_digest"].encode());h.update(digest(e["events"]).encode())
            base=run(e,Fixed(5));support,_=sensor_supported(e,base["indices"])
            fixed.update(cost=base["cost_units"],seconds=base["source_seconds"],supported=len(support),gold=len(e["events"]),recognitions=base["recognitions"])
            for k,c in stats.items():
                r=run(e,Reserve(*k));supp,_=sensor_supported(e,r["indices"])
                c.update(cost=r["cost_units"],seconds=r["source_seconds"],supported=len(supp),gold=len(e["events"]),
                         recognitions=r["recognitions"],backoff_blocks=r["backoff_blocks"],reserved_base=r["reserved_base"],reserved_extra=r["reserved_extra"])
        hashes[s]=h.hexdigest()
    cap=fixed["cost"]/fixed["seconds"]+.03;rank=[];detail={}
    for k,c in stats.items():
        v=c["cost"]/c["seconds"];detail[":".join(map(str,k))]=dict(c,cost_per_second=v,supported_fraction=c["supported"]/c["gold"])
        if v<=cap:rank.append((c["supported"],-v,k[0],-k[1],k[2],k))
    if not rank:raise ValueError("no reserve policy within fixed5 dev cost")
    chosen=max(rank)[-1]
    return {"status":"generated_schedule_only","dev_digests":hashes,"fixed5_development":dict(fixed,cost_per_second=fixed["cost"]/fixed["seconds"]),
            "grid":detail,"selected":{"scout_threshold":chosen[0],"missing_fraction_backoff":chosen[1],"idle_credit":chosen[2]}}

def evaluate(split,chosen,base,fc,ec,prev_threshold):
    names=("fixed5","prior_adaptive5","reserve_backoff","reserve_uniform_no_scout","fixed10_reference")
    enames=("strict_spaced","permissive_unspaced","permissive_spaced","permissive_spaced_cue_only","verified_policy")
    sc={n:Counter() for n in names};fields={n:{p:Counter() for p in ("strict","high")} for n in names};fg={n:{p:[] for p in ("strict","high")} for n in names}
    events={n:{k:Counter() for k in enames} for n in names};eg={n:{k:[] for k in enames} for n in names};widths={n:{k:[] for k in enames} for n in names};lat={n:{k:[] for k in enames} for n in names}
    first={n:[] for n in names};paired_support={n:[] for n in names};paired_cor={n:[] for n in names};h=hashlib.sha256();dense_vis=0;dense_events=0;dense_frames=0
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(e["scout_digest"].encode());h.update(digest(e["events"]).encode())
        nvis=sum(g[f]["eligible"] for g in e["gold"] for f in FIELDS);dense_vis+=nvis;dense_events+=len(e["events"]);dense_frames+=len(e["frames"])
        policies={"fixed5":Fixed(5),"prior_adaptive5":Adaptive(5,prev_threshold),"reserve_backoff":Reserve(chosen["scout_threshold"],chosen["missing_fraction_backoff"],chosen["idle_credit"]),
                  "reserve_uniform_no_scout":Reserve(use_scout=False,use_feedback=False,idle=1.2),"fixed10_reference":Fixed(10)}
        for n,p in policies.items():
            t0=time.perf_counter();r=run(e,p);support,delay=sensor_supported(e,r["indices"]);first[n]+=delay
            sub=sampled_episode(e,r["indices"]);fres,pred=evaluate_schedule(sub,base,fc,ec)
            c=Counter(recognitions=r["recognitions"],scout_samples=r["scout_samples"],cost_units=r["cost_units"],source_seconds=r["source_seconds"],dense_visible=nvis,dense_events=len(e["events"]),
                      sensor_supported=len(support),cpu_seconds=time.perf_counter()-t0,first_attempt=len(delay))
            for key in ("reserved_base","reserved_extra","backoff_blocks","credit_blocks","base_credit_blocks","midpoints"):c[key]=r.get(key,0)
            sc[n].update(c);paired_support[n].append((len(support),len(e["events"])));paired_cor[n].append((fres["strict"]["correct"],nvis))
            for k,z in fres.items():fields[n][k].update(z);fg[n][k].append(dict(z))
            for k,pp in pred.items():
                c=event_counts(pp,e["events"]);hits=match_events(pp,e["events"])
                z={a:b for a,b in c.items() if isinstance(b,int)};z.update(sensor_supported_gold=len(support),sensor_supported_matched=sum(i in support for i in hits.values()),hidden_crossings=hidden_crossings(pp,e),action_confirmed=sum(bool(p0["action_confirmed"]) for p0 in pp))
                events[n][k].update(z);eg[n][k].append(z);widths[n][k]+=c["widths"];lat[n][k]+=c["latency"]
    results={}
    for n,c in sc.items():
        sec=c["source_seconds"];z=dict(c,relative_cost_per_second=c["cost_units"]/sec,recognition_fps=c["recognitions"]/sec,
                                     supported_fraction=c["sensor_supported"]/c["dense_events"],first_attempt_fraction=c["first_attempt"]/c["dense_events"],
                                     first_attempt_latency=delay_summary(first[n]),cost_sensitivity={str(x):(c["recognitions"]+x*c["scout_samples"])/sec for x in (.01,.05,.10)})
        fr={}
        for k,c0 in fields[n].items():
            m=count_metrics(c0);m["correct_per_dense_human_visible"]=c0["correct"]/dense_vis;m["correct_per_relative_cost_unit"]=c0["correct"]/c["cost_units"]
            fr[k]={"overall":m,"precision_ci":bootstrap(fg[n][k],("correct","accepted")),"coverage_ci":bootstrap(fg[n][k],("accepted","eligible"))}
        ev={}
        for k,c0 in events[n].items():
            m=event_metrics(dict(c0,widths=widths[n][k],latency=lat[n][k]));m["sensor_supported_recall"]=c0["sensor_supported_matched"]/c0["sensor_supported_gold"] if c0["sensor_supported_gold"] else None
            m["p95_matched_latency_ms"]=float(np.percentile(lat[n][k],95)) if lat[n][k] else None
            m["precision_ci"]=bootstrap(eg[n][k],("matched","predicted"));ev[k]=m
        results[n]={"schedule":z,"fields":fr,"events":ev}
    diffs={}
    rng=np.random.default_rng(220);n=len(paired_support["fixed5"]);ids=rng.integers(n,size=(1000,n))
    for name,pairs in (("support_fraction",paired_support),("correct_dense_fraction",paired_cor)):
        a=np.asarray(pairs["reserve_backoff"],float)[ids].sum(axis=1);b=np.asarray(pairs["fixed5"],float)[ids].sum(axis=1)
        diffs[name]=[float(x) for x in np.percentile(a[:,0]/a[:,1]-b[:,0]/b[:,1],[2.5,97.5])]
    return {"episodes":COHORTS[split][0],"dense_frames":dense_frames,"dense_visible":dense_vis,"dense_gold_events":dense_events,"digest":h.hexdigest(),"policies":results,"reserve_minus_fixed5_paired_episode_ci":diffs}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for n in ("base","field-model","event-model","prior-policy","out"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();t=time.perf_counter();bc=json.loads(a.base.read_text());fc=json.loads(a.field_model.read_text());ec=json.loads(a.event_model.read_text())
    if fc["base_model_sha256"]!=sha(a.base) or ec["field_model_sha256"]!=sha(a.field_model):raise ValueError("checkpoint mismatch")
    base=bc["models"][fc["base_model_name"]];prev=json.loads(a.prior_policy.read_text())["selected_thresholds"]["5.0"]
    chosen=tune();chosen.update(plan_sha256=sha(HERE/"plan.json"),base_model_sha256=sha(a.base),field_model_sha256=sha(a.field_model),event_model_sha256=sha(a.event_model),
                               previous_policy_sha256=sha(a.prior_policy),previous_threshold=prev,generator=VERSION)
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"policy.json").write_text(json.dumps(chosen,indent=2)+"\n")
    print("reserve dev selection frozen",chosen["selected"],round(time.perf_counter()-t,1),flush=True)
    report={"status":"generated_dense_scheduling_only","policy_sha256":sha(a.out/"policy.json"),"holdouts":{}}
    for s in ("reserve_mixed","reserve_novel_outage"):
        r=evaluate(s,chosen["selected"],base,fc,ec,prev);report["holdouts"][s]=r
        for n,v in r["policies"].items():
            z=v["schedule"];f=v["fields"]["strict"]["overall"];ev=v["events"]["permissive_spaced"]
            print(s,n,"cost",round(z["relative_cost_per_second"],3),"support",z["sensor_supported"],z["dense_events"],"field",round(f["precision"] or 0.,4),round(f["correct_per_dense_human_visible"],4),"event",ev["matched"],ev["predicted"],ev["median_matched_latency_ms"],flush=True)
    report["seconds_total"]=round(time.perf_counter()-t,3);(a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
