"""Train two logistic candidate-correctness classifiers on generated packets;
tune selective thresholds on separate synthetic calibration episodes; evaluate a
fixed untouched synthetic test/OOD cohort. No game footage or real accuracy."""
from __future__ import annotations
import argparse, hashlib, json, math, os, random, time
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS","2")
os.environ.setdefault("OPENBLAS_NUM_THREADS","2")
os.environ.setdefault("MKL_NUM_THREADS","2")
import numpy as np
from sklearn.linear_model import LogisticRegression
import sklearn
from simulate import dataset, FIELDS, SEEDS, SIZES, VERSION as SIM_VERSION, digest
from temporal import FeatureStream, Observer, EventProposer, probability, BASE_FEATURES, TIME_FEATURES, VERSION as MODEL_VERSION
from collections import Counter

TARGET=.95
CAL_MIN=100
MARGINS=(.0,.02,.05,.10)
GRID=np.unique(np.r_[np.arange(.40,.991,.01), .995,.998,1.0001])
MODES=("independent","causal")
NAMES=("raw_top1","raw_frame","trained_frame","trained_causal","robust_frame","robust_causal")

def fit_models(splits,robust=False):
    X={m:[] for m in MODES};Y={m:[] for m in MODES};h=hashlib.sha256();count=0
    for e in (e for split in splits for e in dataset(split)):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        streams={m:FeatureStream(m) for m in MODES}
        for frame,g in zip(e["frames"],e["gold"]):
            for m,s in streams.items():
                feats,_=s.transform(frame)
                for f,rows in feats.items():
                    for r in rows:
                        X[m].append(r["x"]);Y[m].append(int(g[f]["eligible"] and r["candidate"]==g[f]["value"]))
        count+=1
    baseline={"mode":"independent","score_type":"raw","name":"raw_frame"}
    out={} if robust else {"raw_frame":baseline,"raw_top1":dict(baseline,name="raw_top1")}
    for mode,name in zip(MODES,("robust_frame","robust_causal") if robust else ("trained_frame","trained_causal")):
        x=np.asarray(X[mode]);y=np.asarray(Y[mode])
        clf=LogisticRegression(max_iter=300,solver="lbfgs",C=1.0,random_state=0).fit(x,y)
        out[name]={"mode":mode,"name":name,"score_type":"fitted_logistic","coef":clf.coef_[0].tolist(),"intercept":float(clf.intercept_[0]),
                   "features":list(BASE_FEATURES+(TIME_FEATURES if mode=="causal" else ())),
                   "training_rows":len(y),"positive_rows":int(sum(y)),"fit_iterations":int(clf.n_iter_[0])}
    return out,{"episodes":count,"splits":list(splits),"train_digest":h.hexdigest(),"software":{"numpy":np.__version__,"scikit_learn":sklearn.__version__}}

def scores(model,rows):
    ranked=sorted([(probability(model,r["x"]),r) for r in rows],key=lambda i:(-i[0],i[1]["rank"]))
    if not ranked:return (0.,0.,None)
    p,r=ranked[0];return p,p-(ranked[1][0] if len(ranked)>1 else 0.),r["candidate"]
def episode_features(e):
    streams={m:FeatureStream(m) for m in MODES}
    for frame,g in zip(e["frames"],e["gold"]):
        features={m:s.transform(frame) for m,s in streams.items()}
        yield frame,g,features

def collect_cal(models,split):
    rows={n:{f:[] for f in FIELDS} for n in models};h=hashlib.sha256()
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        for frame,g,features in episode_features(e):
            for name,m in models.items():
                feat,_=features[m["mode"]]
                for f in FIELDS:
                    if not g[f]["eligible"]:continue
                    p,margin,v=scores(m,feat[f]); rows[name][f].append((p,margin,float(v==g[f]["value"])))
    return rows,h.hexdigest()

def choose_thresholds(normal_rows,shift_rows):
    """Standard models use clean calibration only; robust models must meet the
    same precision target and minimum support on EACH calibration domain, without
    a domain oracle at inference. No test data are used to select the policy."""
    configs={}
    for name,fields in normal_rows.items():
        policy={}
        for f,r in fields.items():
            groups=[np.asarray(r)]
            if name.startswith("robust_"):groups.append(np.asarray(shift_rows[name][f]))
            if name=="raw_top1":
                chosen=(0.,0.)
            else:
                best=None
                for margin in MARGINS:
                    for threshold in GRID:
                        counts=[]
                        for a in groups:
                            selected=(a[:,0]>=threshold)&(a[:,1]>=margin)
                            n=int(selected.sum());k=int(a[:,2][selected].sum())
                            counts.append((n,k))
                        if any(n<CAL_MIN or k/n<TARGET for n,k in counts):continue
                        key=(sum(n for n,k in counts),sum(k for n,k in counts),threshold,margin)
                        if best is None or key>best[0]:best=(key,threshold,margin)
                chosen=(best[1],best[2]) if best else (1.0001,0.)
            threshold,margin=chosen
            domains=[]
            for a in groups:
                selected=(a[:,0]>=threshold)&(a[:,1]>=margin);n=int(selected.sum());k=int(a[:,2][selected].sum())
                domains.append({"accepted":n,"correct":k,"eligible":len(a),"precision":k/n if n else None,"coverage":n/len(a)})
            policy[f]={"threshold":float(threshold),"margin":float(margin),"normal_calibration":domains[0],
                       "shift_calibration":domains[1] if len(domains)>1 else None,
                       "status":"unconditional_baseline" if name=="raw_top1" else "calibration_target_met" if threshold<=1 else "unsupported_on_calibration"}
        configs[name]=policy
    return configs

def match_events(pred,gold):
    """Maximum-cardinality one-to-one exact actor/field/delta/shot and bracket
    compatibility. The oracle timestamp is first visible changed frame."""
    graph=[]
    for p in pred:
        hits=[i for i,g in enumerate(gold) if p["field"]==g["field"] and p["shot_id"]==g["shot_id"] and p["subject"]==g["subject"] and p["old"]==g["old"] and p["new"]==g["new"] and p["lower_pts"]<g["pts"]<=p["upper_pts"]]
        graph.append(sorted(hits,key=lambda i:abs(pred[len(graph)]["upper_pts"]-gold[i]["pts"])))
    used={}
    def dfs(k,seen):
        for v in graph[k]:
            if v in seen:continue
            seen.add(v)
            if v not in used or dfs(used[v],seen):used[v]=k;return True
        return False
    for i in range(len(pred)):dfs(i,set())
    return {p:g for g,p in used.items()}

NAIVE={"stage":"phase_advance","gold":"buy","level":"xp","shop":"reroll","item":"equip"}
def event_counts(pred,gold):
    match=match_events(pred,gold)
    typed=correct_type=naive_correct=0; widths=[];latency=[];fields={f:Counter() for f in FIELDS}
    for g in gold:fields[g["field"]]["gold"]+=1
    for i,p in enumerate(pred):
        f=fields[p["field"]];f["predicted"]+=1
        if i in match:
            g=gold[match[i]];f["matched"]+=1
            widths.append(p["upper_pts"]-p["lower_pts"]);latency.append(p["available_pts"]-g["pts"])
            naive_correct+=int(NAIVE[p["field"]]==g["cause"])
            f["naive_correct_type"]+=int(NAIVE[p["field"]]==g["cause"])
        if p["action_hypothesis"] is not None:
            typed+=1;f["typed"]+=1
            if i in match and p["action_hypothesis"]==gold[match[i]]["cause"]:
                correct_type+=1;f["correct_type"]+=1
            else:f["unsupported_cause"]+=1
    return {"predicted":len(pred),"gold":len(gold),"matched":len(match),"typed":typed,
            "correct_type":correct_type,"unsupported_cause":typed-correct_type,
            "naive_typed":len(pred),"naive_correct_type":naive_correct,"naive_unsupported_cause":len(pred)-naive_correct,
            "widths":widths,"latency":latency,"fields":{k:dict(v) for k,v in fields.items()}}
def ratio(a,b):return a/b if b else None
def count_metrics(c):
    c=dict(c); a=c.get("accepted",0); k=c.get("correct",0); n=c.get("eligible",0)
    c.update(precision=ratio(k,a),coverage=ratio(a,n),correct_eligible_rate=ratio(k,n),risk=ratio(a-k,a),wrong_accepted=a-k,abstained=n-a)
    return c
def event_metrics(c):
    c=dict(c);wn=c.pop("widths",[]);ln=c.pop("latency",[])
    a=c.get("predicted",0);k=c.get("matched",0);g=c.get("gold",0);typed=c.get("typed",0)
    c.setdefault("unsupported_cause",typed-c.get("correct_type",0));c.setdefault("naive_unsupported_cause",a-c.get("naive_correct_type",0))
    c.update(precision=ratio(k,a),recall=ratio(k,g),f1=ratio(2*k,a+g),
             typed_hypothesis_precision=ratio(c.get("correct_type",0),typed),typed_hypothesis_coverage=ratio(c.get("correct_type",0),g),
             unsupported_cause_rate=ratio(c.get("unsupported_cause",0),typed),naive_unsupported_cause_rate=ratio(c.get("naive_unsupported_cause",0),a),
             median_matched_bracket_ms=float(np.median(wn)) if wn else None,p95_matched_bracket_ms=float(np.percentile(wn,95)) if wn else None,
             median_matched_latency_ms=float(np.median(ln)) if ln else None)
    return c

def bootstrap(groups,keys,n=1000):
    rng=np.random.default_rng(776);a=np.array([[g.get(i,0) for i in keys] for g in groups],dtype=float); inds=rng.integers(len(a),size=(n,len(a)))
    s=a[inds].sum(axis=1);valid=s[:,1]>0
    if not valid.any():return None
    v=s[valid,0]/s[valid,1]
    return list(map(float,np.percentile(v,[2.5,97.5])))
def paired_delta(groups_a,groups_b,n=1000):
    rng=np.random.default_rng(986); a=np.array([[g.get("correct",0),g.get("eligible",0)] for g in groups_a],dtype=float); b=np.array([[g.get("correct",0),g.get("eligible",0)] for g in groups_b],dtype=float)
    ids=rng.integers(len(a),size=(n,len(a)));s=a[ids].sum(axis=1);t=b[ids].sum(axis=1)
    return list(map(float,np.percentile(s[:,0]/s[:,1]-t[:,0]/t[:,1],[2.5,97.5])))
def evaluate(models,policies,split):
    aggregates={name:Counter() for name in NAMES}
    group_counts={name:[] for name in NAMES}
    strata={name:{f:Counter() for f in FIELDS} for name in NAMES}
    quality={name:{q:Counter() for q in ("clear","blur","overlay")} for name in NAMES}
    evagg={n:Counter() for n in NAMES};evfields={n:{f:Counter() for f in FIELDS} for n in NAMES}
    evgroups={n:[] for n in NAMES};windows={n:[] for n in NAMES};latencies={n:[] for n in NAMES}
    h=hashlib.sha256();nsteps=0; started=time.perf_counter()
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode());group={n:Counter() for n in NAMES}
        observers={n:Observer(models[n],{f:policies[n][f]["threshold"] for f in FIELDS},{f:policies[n][f]["margin"] for f in FIELDS}) for n in NAMES}
        events={n:EventProposer() for n in NAMES};pred={n:[] for n in NAMES}
        for frame,g,features in episode_features(e):
            nsteps+=1
            for n,ob in observers.items():
                feat,reset=features[ob.model["mode"]];out,_=ob.predict_features(frame,feat,reset)
                for f,answer in out.items():
                    eligible=g[f]["eligible"]; accepted=answer["status"]=="candidate"; correct=accepted and eligible and answer["value"]==g[f]["value"]
                    c=Counter(eligible=int(eligible),accepted=int(accepted and eligible),correct=int(correct),ineligible=int(not eligible),unsafe_accepted=int(accepted and not eligible))
                    if correct:assert answer["evidence"] and all(r["pts"]<=frame["pts"] for r in answer["evidence"])
                    aggregates[n].update(c);group[n].update(c);strata[n][f].update(c);quality[n][frame["quality"]].update(c)
                pred[n].extend(events[n].step(frame,out,reset))
        for n in NAMES:
            group_counts[n].append(dict(group[n]));e_counts=event_counts(pred[n],e["events"])
            evgroups[n].append({k:v for k,v in e_counts.items() if isinstance(v,int)})
            for k,v in evgroups[n][-1].items():evagg[n][k]+=v
            windows[n]+=e_counts["widths"];latencies[n]+=e_counts["latency"]
            for f,cs in e_counts["fields"].items():evfields[n][f].update(cs)
    results={}
    for n in NAMES:
        events=event_metrics(dict(evagg[n],widths=windows[n],latency=latencies[n]))
        events["precision_ci_match_bootstrap"]=bootstrap(evgroups[n],("matched","predicted"))
        results[n]={"overall":count_metrics(aggregates[n]),"precision_ci_match_bootstrap":bootstrap(group_counts[n],("correct","accepted")),
                    "coverage_ci_match_bootstrap":bootstrap(group_counts[n],("accepted","eligible")),
                    "fields":{f:count_metrics(c) for f,c in strata[n].items()},"quality":{q:count_metrics(c) for q,c in quality[n].items()},
                    "events":events,"event_fields":{f:event_metrics(c) for f,c in evfields[n].items()}}
    return {"digest":h.hexdigest(),"episodes":SIZES[split],"frames":nsteps,"seconds_end_to_end_generate_infer_score":round(time.perf_counter()-started,3),
            "models":results,"paired_causal_minus_frame_correct_eligible_ci":paired_delta(group_counts["trained_causal"],group_counts["trained_frame"]),
            "paired_robust_causal_minus_robust_frame_correct_eligible_ci":paired_delta(group_counts["robust_causal"],group_counts["robust_frame"])}

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    started=time.perf_counter()
    models,info=fit_models(("train",));robust,robust_info=fit_models(("train","train_shift"),robust=True);models.update(robust)
    print("fit complete",round(time.perf_counter()-started,1),flush=True)
    cal,cal_digest=collect_cal(models,"calibration")
    shiftcal,shiftcal_digest=collect_cal({n:m for n,m in models.items() if n.startswith("robust_")},"cal_shift")
    configs=choose_thresholds(cal,shiftcal);print("calibration complete",round(time.perf_counter()-started,1),flush=True)
    card={"schema":MODEL_VERSION,"simulator":SIM_VERSION,"status":"generated_sensor_only_not_TFT_accuracy","seeds":SEEDS,"cohort_sizes":SIZES,
          "training":info,"robust_training":robust_info,"normal_calibration_digest":cal_digest,"shift_calibration_digest":shiftcal_digest,
          "calibration_target_precision":TARGET,"calibration_min_accepted_per_field_per_domain":CAL_MIN,
          "models":models,"policies":configs}
    (a.out/"model.json").write_text(json.dumps(card,indent=2)+"\n")
    report={"schema":MODEL_VERSION,"status":"generated_sensor_only_not_TFT_accuracy","model_sha256":hashlib.sha256((a.out/"model.json").read_bytes()).hexdigest(),
            "fresh_test":evaluate(models,configs,"fresh_test"),"fresh_ood":evaluate(models,configs,"fresh_ood"),"fresh_stress":evaluate(models,configs,"fresh_stress")}
    report["seconds_total"]=round(time.perf_counter()-started,3)
    (a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
    for split in ("fresh_test","fresh_ood","fresh_stress"):
        for n,m in report[split]["models"].items():
            print(split,n,m["overall"],{k:m["events"][k] for k in ("predicted","gold","matched","unsupported_cause","typed","naive_unsupported_cause")})
    print("total seconds",report["seconds_total"])
if __name__=="__main__":main()
