"""Optional learned post-filter for synthetic interval candidates.
It estimates generated state-difference correctness; never confirms a cause."""
from __future__ import annotations
import argparse, hashlib, json, math, os,time
from pathlib import Path
os.environ.setdefault("OPENBLAS_NUM_THREADS","2")
os.environ.setdefault("OMP_NUM_THREADS","2")
import numpy as np
from sklearn.linear_model import LogisticRegression
from simulate import dataset,digest,FIELDS,SEEDS,SIZES
from temporal import Observer,EventProposer,sigmoid
from train_benchmark import match_events,event_counts,event_metrics,bootstrap
from collections import Counter

FEATURES=("minimum_boundary_score","mean_boundary_score","old_min","new_min","minimum_margin",
          "mean_margin","bracket_seconds","confirmation_delay_seconds","explicit_cue","max_cue_score",
          "number_cues","distinct_cues","field_stage","field_gold","field_level","field_shop","field_item")
EVENT_TARGET=.90;MIN_ACCEPTED=35
def features(e):
    s=e["boundary_scores"];m=e["boundary_margins"];cues=e["observed_cue_candidates"]
    assert len(s)==len(m)==4
    x=[min(s),sum(s)/4,min(s[:2]),min(s[2:]),min(m),sum(m)/4,
       (e["upper_pts"]-e["lower_pts"])/1000,(e["available_pts"]-e["upper_pts"])/1000,
       float(bool(e["action_hypothesis"])),max((c["score"] for c in cues),default=0.),
       float(len(cues)),float(len({c["action"] for c in cues}))]
    x.extend(float(e["field"]==f) for f in FIELDS)
    return x
def score(model,e):return sigmoid(model["intercept"]+sum(a*b for a,b in zip(model["coef"],features(e))))
def collect(card,split,base_name="trained_causal"):
    groups=[];h=hashlib.sha256()
    policy=card["policies"][base_name];model=card["models"][base_name]
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["events"]).encode())
        ob=Observer(model,{k:policy[k]["threshold"] for k in FIELDS},{k:policy[k]["margin"] for k in FIELDS})
        prop=EventProposer();pred=[]
        for f in e["frames"]:
            o,r=ob.step(f);pred.extend(prop.step(f,o,r))
        hits=match_events(pred,e["events"])
        groups.append({"pred":pred,"gold":e["events"],"y":[int(i in hits) for i in range(len(pred))]})
    return groups,h.hexdigest()
def fit(groups):
    x=[];y=[]
    for g in groups:
        x.extend(features(e) for e in g["pred"]);y.extend(g["y"])
    clf=LogisticRegression(max_iter=300,solver="lbfgs",random_state=0).fit(np.asarray(x),np.asarray(y))
    return {"coef":clf.coef_[0].tolist(),"intercept":float(clf.intercept_[0]),"fit_rows":len(y),"fit_positives":sum(y),
            "features":list(FEATURES),"fit_iterations":int(clf.n_iter_[0])}
def select(groups,model):
    arrays=[[(e,score(model,e),y) for g in group for e,y in zip(g["pred"],g["y"])] for group in groups]
    # Exact TP on all unfiltered proposals; threshold selection is conservative
    # because re-matching a retained candidate cannot make a prior TP worse
    # than maximum matching with removed false positives except duplicates.
    best=None
    for t in np.r_[np.arange(.0,1.0,.01),.995,.998]:
        counts=[(sum(p>=t for _,p,_ in a),sum(y for _,p,y in a if p>=t)) for a in arrays]
        if any(n<MIN_ACCEPTED or k/n<EVENT_TARGET for n,k in counts):continue
        key=(sum(n for n,k in counts),sum(k for n,k in counts),t)
        if best is None or key>best[0]:best=(key,float(t),counts)
    return {"threshold":best[1],"counts": [{"accepted":int(n),"correct":int(k)} for n,k in best[2]],"status":"calibration_target_met"} if best else {"threshold":1.0001,"counts":[],"status":"unsupported_on_calibration"}
def evaluate(groups,models,policies):
    results={}
    selectors={"unfiltered":lambda e:True,"explicit_cue_only":lambda e:bool(e["action_hypothesis"])}
    for n,m in models.items():
        selectors[n]=lambda e,m=m,n=n:score(m,e)>=policies[n]["threshold"]
    for n,keep in selectors.items():
        overall=Counter();widths=[];lat=[];per_group=[]
        for g in groups:
            retained=[e for e in g["pred"] if keep(e)]
            c=event_counts(retained,g["gold"])
            values={k:v for k,v in c.items() if isinstance(v,int)};overall.update(values);per_group.append(values)
            widths.extend(c["widths"]);lat.extend(c["latency"])
        result=event_metrics(dict(overall,widths=widths,latency=lat))
        result["precision_ci_match_bootstrap"]=bootstrap(per_group,("matched","predicted"))
        result["recall_ci_match_bootstrap"]=bootstrap(per_group,("matched","gold"))
        results[n]=result
    return results
def verify_proposal(e,card,model_name):
    """Convenience: attaches optional generated score; cannot change event truth."""
    m=card["models"][model_name];p=score(m,e); threshold=card["policies"][model_name]["threshold"]
    return dict(e,verifier_score=round(p,8),verifier_retained=p>=threshold,
                verifier_scope="synthetic_interval_candidate_only",action_confirmed=False)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--base",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);ap.add_argument("--base-model-name",default="trained_causal");ap.add_argument("--fresh-rich-cohort",action="store_true");a=ap.parse_args()
    t=time.perf_counter();card=json.loads(a.base.read_text());sets={};hashes={}
    for split in ("event_train","event_shift_train","event_cal","event_shift_cal"):
        sets[split],hashes[split]=collect(card,split,a.base_model_name)
        print(split,len(sets[split]),sum(len(g["pred"]) for g in sets[split]),flush=True)
    models={"normal_event_verifier":fit(sets["event_train"]),"robust_event_verifier":fit(sets["event_train"]+sets["event_shift_train"])}
    policies={"normal_event_verifier":select([sets["event_cal"]],models["normal_event_verifier"]),
              "robust_event_verifier":select([sets["event_cal"],sets["event_shift_cal"]],models["robust_event_verifier"])}
    artifact={"status":"synthetic_interval_candidate_only","base_model_sha256":hashlib.sha256(a.base.read_bytes()).hexdigest(),
              "base_model_name":a.base_model_name,"target_precision":EVENT_TARGET,"min_accepted_per_domain":MIN_ACCEPTED,"models":models,"policies":policies,
              "train_cal_digests":hashes,"split_sizes":{s:SIZES[s] for s in hashes},"split_seeds":{s:SEEDS[s] for s in SEEDS if s.startswith("event_")}}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"event-model.json").write_text(json.dumps(artifact,indent=2)+"\n")
    report={"status":"synthetic_only_not_TFT_performance","event_model_sha256":hashlib.sha256((a.out/"event-model.json").read_bytes()).hexdigest(),"holdouts":{}}
    for split in (("rich_event_test","rich_event_shift_test","rich_event_novel_stress") if a.fresh_rich_cohort else ("event_test","event_shift_test","event_stress_test")):
        groups,h=collect(card,split,a.base_model_name);report["holdouts"][split]={"digest":h,"episodes":len(groups),"metrics":evaluate(groups,models,policies)}
        print(split,[(n,m["predicted"],m["matched"],m["precision"],m["recall"]) for n,m in report["holdouts"][split]["metrics"].items()],flush=True)
    report["elapsed_seconds"]=round(time.perf_counter()-t,3);(a.out/"event-benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
