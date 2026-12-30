"""Causal candidate chain and interval-verifier experiment on new generated
stale/cache/rank/cue families. Every model/gate frozen before heldout tests."""
from __future__ import annotations
import argparse,hashlib,json,os,time,math
from pathlib import Path
os.environ.setdefault("OMP_NUM_THREADS","1");os.environ.setdefault("OPENBLAS_NUM_THREADS","1");os.environ.setdefault("MKL_NUM_THREADS","1");os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
import sklearn
from collections import Counter
from chain_simulate import COHORTS,dataset,VERSION
from chain_model import chain_episode,rank_chain,predict,ChainEventProposer,CHAIN_FEATURES,batch_probability
from gap_model import BASE_FEATURES,TIME_FEATURES,RICH_FEATURES,GAP_FEATURES
from temporal import probability,EventProposer,sigmoid,eligible
from train_gap import predict as old_predict
from train_benchmark import count_metrics,event_counts,event_metrics,bootstrap,match_events
from simulate import FIELDS,digest
HERE=Path(__file__).resolve().parent;PLAN=json.loads((HERE/"plan.json").read_text())
TRAIN=[x[0] for x in PLAN["field_train"]];CAL=[x[0] for x in PLAN["field_cal"]]
ETRAIN=[x[0] for x in PLAN["event_train"]];ECAL=[x[0] for x in PLAN["event_cal"]];TEST=[x[0] for x in PLAN["new_test"]]
MIN=PLAN["field_gate"]["min_accepted_per_field_per_calibration_domain"];EMIN=PLAN["event_gate"]["min_event_accepted_per_calibration_domain"]
LOW={f:{"threshold":PLAN["event_gate"]["proposal_threshold"],"margin":PLAN["event_gate"]["proposal_margin"]} for f in FIELDS}
EVENT_FEATURES=("min_score","mean_score","old_min_score","new_min_score","min_margin","mean_margin","min_chain_support","mean_chain_support",
                "independent_boundary_hash_count","bracket_seconds","confirmation_delay_seconds","explicit_cue","max_cue_score","cue_count","cue_conflict",
                "field_stage","field_gold","field_level","field_shop","field_item")
def event_features(e):
    s=e["boundary_scores"];m=e["boundary_margins"];c=e["observed_cue_candidates"];support=e["boundary_chain_support"]
    x=[min(s),sum(s)/4,min(s[:2]),min(s[2:]),min(m),sum(m)/4,min(support),sum(support)/4,
       len({r["signal_sha256"] for r in e["boundary_evidence"]}),(e["upper_pts"]-e["lower_pts"])/1000,(e["available_pts"]-e["upper_pts"])/1000,
       bool(e["action_hypothesis"]),max((z["score"] for z in c),default=0.),len(c),len({z["action"] for z in c})]
    return [float(z) for z in x]+[float(f==e["field"]) for f in FIELDS]
def event_probability(model,e):
    if model.get("status")=="insufficient_training":return 0.
    return sigmoid(model["intercept"]+sum(a*b for a,b in zip(model["coef"],event_features(e))))
def field_fit(base):
    data=[];truth=[];digests={}
    for split in TRAIN:
        h=hashlib.sha256()
        for e in dataset(split):
            h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
            rows=chain_episode(e,base);x=[];y=[]
            for _,g,_,_,fs,_ in rows:
                for f,rr in fs.items():
                    for r in rr:x.append(r["x"]);y.append(int(g[f]["eligible"] and r["candidate"]==g[f]["value"]))
            data.append(np.asarray(x,dtype=np.float32));truth.append(np.asarray(y,dtype=np.uint8))
        digests[split]=h.hexdigest();print("field train",split,flush=True)
    x=np.concatenate(data);y=np.concatenate(truth)
    clf=HistGradientBoostingClassifier(max_iter=70,max_leaf_nodes=20,learning_rate=.10,min_samples_leaf=70,l2_regularization=2.,
                                      early_stopping=False,random_state=0).fit(x,y)
    trees=[[[bool(v["is_leaf"]),int(v["feature_idx"]),float(v["num_threshold"]),int(v["left"]),int(v["right"]),float(v["value"])] for v in p[0].nodes] for p in clf._predictors]
    model={"name":"chain_verifier","mode":"causal_chain_v3","score_type":"hist_gbm","features":list(BASE_FEATURES+TIME_FEATURES+RICH_FEATURES+GAP_FEATURES+CHAIN_FEATURES),
           "intercept":float(clf._baseline_prediction[0,0]),"trees":trees,"training_rows":len(y),"positive_rows":int(y.sum()),"sklearn":sklearn.__version__}
    ids=np.random.default_rng(331).choice(len(x),2000,replace=False);lib=clf.predict_proba(x[ids])[:,1];batch=batch_probability(model,x[ids]);row=np.array([probability(model,r.tolist()) for r in x[ids]])
    err=float(max(abs(lib-batch).max(),abs(row-batch).max()));assert err<1e-9,err
    model["portable_numeric_error_2000"]=err;print("field fit",len(y),flush=True)
    return model,digests
def field_cal(base,model,split):
    out={f:[] for f in FIELDS};h=hashlib.sha256()
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        rr=chain_episode(e,base);pr=rank_chain(rr,model)
        for (frame,g,_,_,_,_),r in zip(rr,pr):
            for f in FIELDS:
                if not g[f]["eligible"]:continue
                z=r[f]
                if z:
                    p,a=z[0];m=p-(z[1][0] if len(z)>1 else 0.)
                    out[f].append((p,m,int(a["candidate"]==g[f]["value"]),a["chain_support_count"]))
                else:out[f].append((-1.,-1.,0,0))
    return out,h.hexdigest()
def policy(domains,target,item_gate):
    result={}
    for f in FIELDS:
        arr=[np.array(d[f]) for d in domains];best=None
        for margin in (0.,.025,.05,.10,.15):
            for threshold in np.r_[np.arange(.40,.991,.01),.995,.998]:
                cs=[]
                for a in arr:
                    ix=(a[:,0]>=threshold)&(a[:,1]>=margin)
                    if item_gate and f=="item":ix&=a[:,3]>=2
                    n=int(ix.sum());k=int(a[ix,2].sum());cs.append((n,k,len(a)))
                if any(n<MIN or k/n<target for n,k,_ in cs):continue
                order=(sum(n for n,k,l in cs),sum(k for n,k,l in cs),threshold,margin)
                if best is None or order>best[0]:best=(order,float(threshold),float(margin),cs)
        if best:_,t,m,cs=best;status="calibration_target_met"
        else:t,m,cs,status=1.0001,0.,[(0,0,len(a)) for a in arr],"unsupported_on_calibration"
        result[f]={"threshold":t,"margin":m,"status":status,"calibration":{s:{"accepted":n,"correct":k,"eligible":l,"precision":k/n if n else None,"coverage":n/l} for s,(n,k,l) in zip(CAL,cs)}}
    return result
def sensor_eligible(e):
    """Evaluation-only denominator. Transparent fixed rule; future packet
    support used solely to decide whether event was in principle observable."""
    frames=e["frames"];loc={f["pts"]:i for i,f in enumerate(frames)}
    supp=set()
    for j,g in enumerate(e["events"]):
        i=loc[g["pts"]];field=g["field"];pivot=frames[i]
        def side(indices,value):
            hashes=set();prev=None
            for k in indices:
                if not 0<=k<len(frames):break
                fr=frames[k];o=fr["fields"][field]
                if not eligible(fr) or fr["shot_id"]!=pivot["shot_id"] or fr["phase"]!=pivot["phase"] or fr["patch_scope"]!=pivot["patch_scope"] or o["visibility"]!="visible" or not o["candidates"]:break
                if prev is not None and abs(fr["pts"]-prev)>1500:break
                if prev is None and abs(fr["pts"]-pivot["pts"])>1500:break
                prev=fr["pts"]
                if not any(c["value"]==value for c in o["candidates"]):break
                hashes.add(o["evidence"]["signal_sha256"])
            return len(hashes)>=2
        if side(range(i-1,i-5,-1),g["old"]) and side(range(i,i+4),g["new"]):supp.add(j)
    return supp
def event_groups(base,model,split):
    h=hashlib.sha256();groups=[]
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["events"]).encode())
        rows=chain_episode(e,base);rank=rank_chain(rows,model);ep=ChainEventProposer();pred=[]
        for (fr,g,_,_,_,reset),r in zip(rows,rank):
            o=predict(fr,r,LOW,item_confirmation=False);pred.extend(ep.step(fr,o,reset))
        hits=match_events(pred,e["events"])
        groups.append({"pred":pred,"gold":e["events"],"y":[int(i in hits) for i in range(len(pred))],"sensor_supported":sensor_eligible(e)})
    return groups,h.hexdigest()
def fit_event(groups):
    x=[event_features(p) for g in groups for p in g["pred"]];y=[t for g in groups for t in g["y"]]
    if len(x)<EMIN or len(set(y))<2:return {"status":"insufficient_training","features":list(EVENT_FEATURES),"fit_rows":len(x)}
    clf=LogisticRegression(max_iter=300,solver="lbfgs",C=1.,random_state=0).fit(np.asarray(x),np.asarray(y))
    return {"status":"fitted_synthetic","coef":clf.coef_[0].tolist(),"intercept":float(clf.intercept_[0]),"features":list(EVENT_FEATURES),"fit_rows":len(y),"fit_positive":sum(y)}
def choose_event(groups,model):
    arrays=[[(event_probability(model,p),y) for g in group for p,y in zip(g["pred"],g["y"])] for group in groups];best=None
    for threshold in np.r_[np.arange(.0,1.,.01),.995,.998]:
        cs=[(sum(p>=threshold for p,y in a),sum(y for p,y in a if p>=threshold)) for a in arrays]
        if any(n<EMIN or k/n<.90 for n,k in cs):continue
        order=(sum(n for n,k in cs),sum(k for n,k in cs),threshold)
        if best is None or order>best[0]:best=(order,float(threshold),cs)
    return {"threshold":best[1],"counts":[{"accepted":int(n),"correct":int(k)} for n,k in best[2]],"status":"calibration_target_met"} if best else {"threshold":1.0001,"counts":[],"status":"unsupported_on_calibration"}
def eval_all(base,base_card,field,policies,event_models,event_policies,split):
    names=("prev_gap_strict","prev_gap_high","chain_strict","chain_high","chain_strict_no_item_gate")
    event_names=names+("permissive_unfiltered","permissive_cue_only","permissive_normal_verifier","permissive_robust_verifier")
    h=hashlib.sha256();agg={n:Counter() for n in names};groups={n:[] for n in names};fields={n:{f:Counter() for f in FIELDS} for n in names}
    es={n:Counter() for n in event_names};eg={n:[] for n in event_names};widths={n:[] for n in event_names};lat={n:[] for n in event_names}
    frame_count=0;t0=time.perf_counter()
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode());group={n:Counter() for n in names}
        rr=chain_episode(e,base);rank=rank_chain(rr,field);props={n:ChainEventProposer() for n in names+("permissive_unfiltered",)}
        pred={n:[] for n in props};sensor=sensor_eligible(e)
        for (fr,g,base_rows,base_rank,_,reset),r in zip(rr,rank):
            frame_count+=1
            outs={"prev_gap_strict":old_predict(fr,base_rank,base_card["policies"]["expanded_gap_aware_strict"]),
                  "prev_gap_high":old_predict(fr,base_rank,base_card["policies"]["expanded_gap_aware_high"]),
                  "chain_strict":predict(fr,r,policies["strict"],True),
                  "chain_high":predict(fr,r,policies["high"],True),
                  "chain_strict_no_item_gate":predict(fr,r,policies["strict_no_item_gate"],False)}
            for n,o in outs.items():
                for f,a in o.items():
                    accept=a["status"]=="candidate";ok=g[f]["eligible"]
                    z=Counter(eligible=int(ok),accepted=int(ok and accept),correct=int(ok and accept and a["value"]==g[f]["value"]),ineligible=int(not ok),
                              unsafe_accepted=int(accept and not ok),unsafe_missing=int(accept and not fr["fields"][f].get("candidates")))
                    agg[n].update(z);group[n].update(z);fields[n][f].update(z)
                pred[n].extend(props[n].step(fr,o,reset))
            o=predict(fr,r,LOW,False);pred["permissive_unfiltered"].extend(props["permissive_unfiltered"].step(fr,o,reset))
        for n in names:groups[n].append(dict(group[n]))
        raw=pred["permissive_unfiltered"]
        pred["permissive_cue_only"]=[x for x in raw if x["action_hypothesis"]]
        for n in ("normal","robust"):
            pred["permissive_"+n+"_verifier"]=[x for x in raw if event_probability(event_models[n],x)>=event_policies[n]["threshold"]]
        for n,pp in pred.items():
            c=event_counts(pp,e["events"]);m=match_events(pp,e["events"])
            counts={k:v for k,v in c.items() if isinstance(v,int)}
            counts["sensor_supported_gold"]=len(sensor);counts["sensor_supported_matched"]=sum(i in sensor for i in m.values())
            counts["action_confirmed"]=sum(bool(x["action_confirmed"]) for x in pp);counts["event_confirmed"]=sum(bool(x.get("event_confirmed",False)) for x in pp)
            es[n].update(counts);eg[n].append(counts);widths[n]+=c["widths"];lat[n]+=c["latency"]
    field_result={n:{"overall":count_metrics(agg[n]),"precision_ci_episode_bootstrap":bootstrap(groups[n],("correct","accepted")),"coverage_ci_episode_bootstrap":bootstrap(groups[n],("accepted","eligible")),"fields":{f:count_metrics(c) for f,c in fields[n].items()}} for n in names}
    event_result={}
    for n,c in es.items():
        v=event_metrics(dict(c,widths=widths[n],latency=lat[n]));v["sensor_supported_recall"]=c["sensor_supported_matched"]/c["sensor_supported_gold"] if c["sensor_supported_gold"] else None
        v["p95_matched_latency_ms"]=float(np.percentile(lat[n],95)) if lat[n] else None
        v["precision_ci_episode_bootstrap"]=bootstrap(eg[n],("matched","predicted"));event_result[n]=v
    return {"episodes":COHORTS[split]["n"],"frames":frame_count,"digest":h.hexdigest(),"seconds_generate_all_inference_score":round(time.perf_counter()-t0,3),"field_models":field_result,"event_models":event_result}
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--base",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    t=time.perf_counter();base_card=json.loads(a.base.read_text());base=base_card["models"]["expanded_gap_aware_strict"]
    field,train_hash=field_fit(base);domains=[];cal_hash={}
    for split in CAL:
        rr,h=field_cal(base,field,split);domains.append(rr);cal_hash[split]=h;print("field cal",split,flush=True)
    policies={"strict":policy(domains,.95,True),"high":policy(domains,.975,True),"strict_no_item_gate":policy(domains,.95,False)}
    a.out.mkdir(parents=True,exist_ok=True)
    card={"status":"synthetic_candidate_only","generator":VERSION,"base_model_sha256":hashlib.sha256(a.base.read_bytes()).hexdigest(),
          "base_model_name":"expanded_gap_aware_strict","plan_sha256":hashlib.sha256((HERE/"plan.json").read_bytes()).hexdigest(),
          "train_digests":train_hash,"cal_digests":cal_hash,"cohorts":COHORTS,"model":field,"policies":policies}
    (a.out/"field-model.json").write_text(json.dumps(card,separators=(",",":"))+"\n");print("field model frozen",round(time.perf_counter()-t,1),flush=True)
    edata={};eh={}
    for split in ETRAIN+ECAL:
        edata[split],eh[split]=event_groups(base,field,split);print("event groups",split,len(edata[split]),sum(len(g["pred"]) for g in edata[split]),flush=True)
    emodels={"normal":fit_event(edata[ETRAIN[0]]),"robust":fit_event(edata[ETRAIN[0]]+edata[ETRAIN[1]])}
    epolicies={"normal":choose_event([edata[ECAL[0]]],emodels["normal"]),"robust":choose_event([edata[x] for x in ECAL],emodels["robust"])}
    ec={"status":"synthetic_interval_proposal_only","field_model_sha256":hashlib.sha256((a.out/"field-model.json").read_bytes()).hexdigest(),
        "base_model_sha256":card["base_model_sha256"],"proposal_policy":LOW,"train_cal_digests":eh,"event_models":emodels,"event_policies":epolicies}
    (a.out/"event-model.json").write_text(json.dumps(ec,indent=2)+"\n");print("event gates frozen",round(time.perf_counter()-t,1),flush=True)
    report={"status":"generated_sensor_only_no_real_accuracy","field_model_sha256":hashlib.sha256((a.out/"field-model.json").read_bytes()).hexdigest(),
            "event_model_sha256":hashlib.sha256((a.out/"event-model.json").read_bytes()).hexdigest(),"holdouts":{}}
    for split in TEST:
        r=eval_all(base,base_card,field,policies,emodels,epolicies,split);report["holdouts"][split]=r
        print(split,"field",[(n,round(v["overall"]["precision"] or 0.,4),round(v["overall"]["coverage"] or 0.,4),v["overall"]["unsafe_accepted"],v["overall"]["unsafe_missing"]) for n,v in r["field_models"].items()],flush=True)
        print(split,"event",[(n,v["predicted"],v["matched"],round(v["precision"] or 0.,4),round(v["recall"] or 0.,4),v["sensor_supported_gold"],v["sensor_supported_matched"]) for n,v in r["event_models"].items()],flush=True)
    report["seconds_total"]=round(time.perf_counter()-t,3);(a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
