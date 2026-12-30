"""Third variant: nonlinear selective classifier with explicit causal change,
visibility continuity, disagreement, quality and cue features. Independent
episode seeds for previously unseen normal, shifted and severe test cohorts."""
from __future__ import annotations
import argparse,hashlib,json,os,time
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS","2");os.environ.setdefault("OPENBLAS_NUM_THREADS","2");os.environ.setdefault("MKL_NUM_THREADS","2");os.environ.setdefault("LOKY_MAX_CPU_COUNT","2")
import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from collections import Counter
from simulate import FIELDS,SEEDS,SIZES,dataset,digest,VERSION
from temporal import FeatureStream,Observer,EventProposer,probability,BASE_FEATURES,TIME_FEATURES,RICH_FEATURES
from train_benchmark import count_metrics,event_counts,event_metrics,bootstrap,paired_delta
from train_robust import scores

TRAIN=("train","train_shift","rich_train")
CAL=("calibration","rich_cal","rich_shift_cal")
TEST=("rich_test","rich_shift_test","rich_novel_stress")
GNAMES=("rich_gbm_frame","rich_gbm_causal")
MODES=("independent","causal_rich")
MIN=100
def fit_rich():
    X={m:[] for m in MODES};Y={m:[] for m in MODES};h=hashlib.sha256()
    for s in TRAIN:
        for e in dataset(s):
            h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
            streams={m:FeatureStream(m) for m in MODES}
            bx={m:[] for m in MODES};by={m:[] for m in MODES}
            for frame,g in zip(e["frames"],e["gold"]):
                for m,st in streams.items():
                    feat,_=st.transform(frame)
                    for f,rows in feat.items():
                        for r in rows:
                            bx[m].append(r["x"]);by[m].append(int(r["candidate"]==g[f]["value"] and g[f]["eligible"]))
            for m in MODES:
                X[m].append(np.asarray(bx[m],dtype=np.float32));Y[m].append(np.asarray(by[m],dtype=np.uint8))
        print("collected",s,flush=True)
    fitted={}
    for m,n in zip(MODES,GNAMES):
        x=np.concatenate(X.pop(m));y=np.concatenate(Y.pop(m))
        gb=HistGradientBoostingClassifier(max_iter=85,max_leaf_nodes=24,learning_rate=.10,min_samples_leaf=70,
                                           l2_regularization=2.0,early_stopping=False,random_state=0).fit(x,y)
        trees=[]
        for predictors in gb._predictors:
            nodes=predictors[0].nodes
            trees.append([[bool(v["is_leaf"]),int(v["feature_idx"]),float(v["num_threshold"]),int(v["left"]),int(v["right"]),float(v["value"])] for v in nodes])
        model={"name":n,"mode":m,"score_type":"hist_gbm","intercept":float(gb._baseline_prediction[0,0]),"trees":trees,
               "features":list(BASE_FEATURES+(TIME_FEATURES+RICH_FEATURES if m=="causal_rich" else ())),
               "training_rows":len(y),"positive_rows":int(y.sum()),
               "training_sklearn_version":sklearn.__version__}
        # JSON-only exported scorer must numerically agree with sklearn; no pickle.
        ids=np.random.default_rng(91).choice(len(x),size=min(2000,len(x)),replace=False)
        lib=gb.predict_proba(x[ids])[:,1];own=np.array([probability(model,row.tolist()) for row in x[ids]])
        error=float(abs(lib-own).max());assert error<1e-9,error
        model["json_export_max_probability_error_2000_train_rows"]=error
        fitted[n]=model;print("fitted",n,len(y),flush=True)
    return fitted,h.hexdigest()
def collect_scores(models,split):
    out={n:{f:[] for f in FIELDS} for n in models};h=hashlib.sha256()
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        streams={m:FeatureStream(m) for m in MODES}
        for frame,g in zip(e["frames"],e["gold"]):
            feat={m:s.transform(frame)[0] for m,s in streams.items()}
            for n,model in models.items():
                for f in FIELDS:
                    if not g[f]["eligible"]:continue
                    p,margin,v=scores(model,feat[model["mode"]][f])
                    out[n][f].append((p,margin,int(v==g[f]["value"])))
    return out,h.hexdigest()
def select(domains,target):
    res={}
    for n in GNAMES:
        policy={}
        for f in FIELDS:
            arrays=[np.asarray(d[n][f]) for d in domains];best=None
            for margin in (0.,.025,.05,.10,.15):
                for threshold in np.r_[np.arange(.40,.991,.01),.995,.998]:
                    counts=[]
                    for a in arrays:
                        m=(a[:,0]>=threshold)&(a[:,1]>=margin);cnt=int(m.sum());k=int(a[m,2].sum());counts.append((cnt,k,len(a)))
                    if any(cnt<MIN or k/cnt<target for cnt,k,_ in counts):continue
                    order=(sum(c for c,k,l in counts),sum(k for c,k,l in counts),threshold,margin)
                    if best is None or order>best[0]:best=(order,float(threshold),float(margin),counts)
            if best:
                _,t,m,counts=best;status="calibration_target_met"
            else:t,m,counts,status=1.0001,0.,[(0,0,len(a)) for a in arrays],"unsupported_on_calibration"
            policy[f]={"threshold":t,"margin":m,"status":status,"calibration":{s:{"accepted":c,"correct":k,"eligible":l,"precision":k/c if c else None,"coverage":c/l} for s,(c,k,l) in zip(CAL,counts)}}
        res[n]=policy
    return res
def evaluate(models,policy,split,aliases):
    names=tuple(aliases);counts={n:Counter() for n in names};groups={n:[] for n in names}
    by_field={n:{f:Counter() for f in FIELDS} for n in names}
    evcounts={n:Counter() for n in names};evgroups={n:[] for n in names};widths={n:[] for n in names};lat={n:[] for n in names}
    h=hashlib.sha256();started=time.perf_counter();steps=0
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode());cache={m:FeatureStream(m) for m in ("independent","causal","causal_rich")}
        obs={n:Observer(models[aliases[n]],{f:policy[n][f]["threshold"] for f in FIELDS},{f:policy[n][f]["margin"] for f in FIELDS}) for n in names}
        props={n:EventProposer() for n in names};pred={n:[] for n in names};group={n:Counter() for n in names}
        for frame,g in zip(e["frames"],e["gold"]):
            steps+=1;features={m:s.transform(frame) for m,s in cache.items()}
            # Compute probabilities once for shared model applied under two gates.
            # predict_features recalculates cheaply except GBM. Inference measured here
            # includes both policies, all baselines and synthetic data generation.
            for n,o in obs.items():
                f,r=features[o.model["mode"]];out,_=o.predict_features(frame,f,r)
                for field,a in out.items():
                    accepted=a["status"]=="candidate";eligible=g[field]["eligible"]
                    c=Counter(eligible=int(eligible),accepted=int(eligible and accepted),correct=int(eligible and accepted and a["value"]==g[field]["value"]),
                              ineligible=int(not eligible),unsafe_accepted=int(accepted and not eligible))
                    counts[n].update(c);group[n].update(c);by_field[n][field].update(c)
                pred[n].extend(props[n].step(frame,out,r))
        for n in names:
            groups[n].append(dict(group[n]));c=event_counts(pred[n],e["events"]);vals={k:v for k,v in c.items() if isinstance(v,int)}
            evcounts[n].update(vals);evgroups[n].append(vals);widths[n]+=c["widths"];lat[n]+=c["latency"]
    results={}
    for n in names:
        results[n]={"overall":count_metrics(counts[n]),"precision_ci_match_bootstrap":bootstrap(groups[n],("correct","accepted")),
                    "coverage_ci_match_bootstrap":bootstrap(groups[n],("accepted","eligible")),
                    "fields":{f:count_metrics(c) for f,c in by_field[n].items()},
                    "events":event_metrics(dict(evcounts[n],widths=widths[n],latency=lat[n])),
                    "event_precision_ci_match_bootstrap":bootstrap(evgroups[n],("matched","predicted"))}
    return {"episodes":SIZES[split],"frames":steps,"digest":h.hexdigest(),"seconds_generate_all_inference_score":round(time.perf_counter()-started,3),"models":results}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--base",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    started=time.perf_counter();base=json.loads(a.base.read_text())
    gb,train_digest=fit_rich();cal=[];hashes={}
    for s in CAL:
        rows,hashes[s]=collect_scores(gb,s);cal.append(rows);print("calibrated scores",s,flush=True)
    strict=select(cal,.95);balanced=select(cal,.90)
    models={n:base["models"][n] for n in ("raw_top1","trained_frame","trained_causal","robust_frame","robust_causal")};models.update(gb)
    aliases={n:n for n in ("raw_top1","trained_frame","trained_causal","robust_frame","robust_causal")}
    policy={n:base["policies"][n] for n in aliases}
    for n in GNAMES:
        aliases[n+"_strict"]=n;policy[n+"_strict"]=strict[n]
        aliases[n+"_balanced"]=n;policy[n+"_balanced"]=balanced[n]
    # Model aliases with duplicate policy are exported as separate model entries,
    # so the standalone inference CLI can target either frozen gate.
    export_models={n:models[m] for n,m in aliases.items()}
    card={"status":"generated_sensor_only_not_TFT_accuracy","schema":"rich-v1","base_model_sha256":hashlib.sha256(a.base.read_bytes()).hexdigest(),
          "generator_version":VERSION,"train_cohorts":list(TRAIN),"train_digest":train_digest,"cal_cohorts":list(CAL),"cal_digests":hashes,
          "strict_target":.95,"balanced_target":.90,"minimum_per_field_per_domain":MIN,"split_seeds":SEEDS,"models":export_models,"policies":policy}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"model.json").write_text(json.dumps(card,separators=(",",":"))+"\n")
    print("frozen model + thresholds",round(time.perf_counter()-started,1),flush=True)
    report={"status":"generated_sensor_only_not_TFT_accuracy","model_sha256":hashlib.sha256((a.out/"model.json").read_bytes()).hexdigest(),"holdouts":{}}
    for s in TEST:
        report["holdouts"][s]=evaluate(models,policy,s,aliases)
        print(s,[(n,round(r["overall"]["precision"] or 0.,4),round(r["overall"]["coverage"] or 0.,4),r["events"]["matched"],r["events"]["predicted"]) for n,r in report["holdouts"][s]["models"].items()],flush=True)
    report["seconds_total"]=round(time.perf_counter()-started,3)
    (a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
