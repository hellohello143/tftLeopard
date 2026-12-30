"""Matched-cost per-ROI schedule experiment on original generated packets."""
from __future__ import annotations
import argparse,json,hashlib,time,os,math
from pathlib import Path
from collections import Counter
os.environ.setdefault("OMP_NUM_THREADS","1");os.environ.setdefault("OPENBLAS_NUM_THREADS","1");os.environ.setdefault("MKL_NUM_THREADS","1");os.environ.setdefault("LOKY_MAX_CPU_COUNT","1")
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
import sklearn
from roi_sim import dataset,ROIS,GROUP,GROUPS,COHORTS,VERSION,digest
from roi_schedule import metadata,RandomTrain,run_schedule,COST
from roi_model import Stream,FEATURES,probability,predict,Intervals
HERE=Path(__file__).resolve().parent;PLAN=json.loads((HERE/"plan.json").read_text())
POLICIES=("fixed5","static_field_rates","adaptive_priority");LOW={g:{"threshold":.45,"margin":.06} for g in GROUPS}
def batch_prob(model,x):
    if not len(x):return np.empty(0)
    x=np.asarray(x,float);z=np.full(len(x),model["intercept"],dtype=float);rows=np.arange(len(x))
    for tree in model["trees"]:
        a=np.asarray(tree,float);leaf=a[:,0].astype(bool);feat=a[:,1].astype(int);left=a[:,3].astype(int);right=a[:,4].astype(int);idx=np.zeros(len(x),np.int32)
        while True:
            ok=~leaf[idx]
            if not ok.any():break
            v=idx[ok];idx[ok]=np.where(x[rows[ok],feat[v]]<=a[v,2],left[v],right[v])
        z+=a[idx,5]
    return 1/(1+np.exp(-np.clip(z,-700,700)))
def random_obs(e,seed):
    p=RandomTrain(seed)
    for f in e["frames"]:
        m=metadata(f);ids=p.choose(m)
        yield {"metadata":m,"selected":ids,"observed":{r:f["packets"][r] for r in ids}}
def extract(schedule):
    s=Stream();out=[]
    for row in schedule:
        features,reset=s.step(row["metadata"],row["observed"]);out.append((row,features,reset))
    return out
def scores(rows,model):
    flat=[];loc=[]
    for row,fs,reset in rows:
        d={}
        for r,rr in fs.items():d[r]=(len(flat),len(rr));flat.extend(rr)
        loc.append(d)
    p=batch_prob(model,[r["x"] for r in flat]);return [{r:sorted(((float(p[j]),flat[j]) for j in range(i,i+n)),key=lambda v:(-v[0],v[1]["rank"])) for r,(i,n) in d.items()} for d in loc]
def fit():
    arr=[];ys=[];h=hashlib.sha256()
    for i,e in enumerate(dataset("train")):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode());a=[];y=[]
        for (_,fs,_),g in zip(extract(random_obs(e,910001+i*997)),e["gold"]):
            for r,rr in fs.items():
                for v in rr:a.append(v["x"]);y.append(int(g[r]["eligible"] and v["value"]==g[r]["value"]))
        arr.append(np.asarray(a,np.float32));ys.append(np.asarray(y,np.uint8))
    x=np.concatenate(arr);y=np.concatenate(ys)
    clf=HistGradientBoostingClassifier(max_iter=70,max_leaf_nodes=24,learning_rate=.10,min_samples_leaf=80,l2_regularization=2.,
                                      early_stopping=False,random_state=0).fit(x,y)
    trees=[[[bool(v["is_leaf"]),int(v["feature_idx"]),float(v["num_threshold"]),int(v["left"]),int(v["right"]),float(v["value"])] for v in p[0].nodes] for p in clf._predictors]
    model={"status":"generated_roi_candidate_only","features":list(FEATURES),"intercept":float(clf._baseline_prediction[0,0]),"trees":trees,
           "training_rows":len(y),"positive_rows":int(y.sum()),"sklearn":sklearn.__version__}
    ix=np.random.default_rng(14).choice(len(x),2000,replace=False);a=clf.predict_proba(x[ix])[:,1];b=batch_prob(model,x[ix]);c=np.array([probability(model,r.tolist()) for r in x[ix]])
    err=float(max(abs(a-b).max(),abs(b-c).max()));assert err<1e-9;model["portable_numeric_error_2000"]=err
    return model,h.hexdigest()
def calibrate(model):
    data={g:[] for g in GROUPS};h=hashlib.sha256()
    for i,e in enumerate(dataset("calibration")):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        rr=extract(random_obs(e,920001+i*991));ss=scores(rr,model)
        for (row,_,_),g,r in zip(rr,e["gold"],ss):
            for roi in row["selected"]:
                if not g[roi]["eligible"]:continue
                z=r[roi]
                if z:
                    p,v=z[0];margin=p-(z[1][0] if len(z)>1 else 0.)
                    data[GROUP[roi]].append((p,margin,int(v["value"]==g[roi]["value"])))
                else:data[GROUP[roi]].append((-1.,-1.,0))
    out={}
    for label,target in (("strict",.95),("high",.975)):
        pol={}
        for group,rows in data.items():
            a=np.asarray(rows);best=None
            for margin in (0.,.025,.05,.1,.15):
                for t in np.r_[np.arange(.4,.991,.01),.995,.998]:
                    ok=(a[:,0]>=t)&(a[:,1]>=margin);n=int(ok.sum());k=int(a[ok,2].sum())
                    if n<100 or k/n<target:continue
                    z=(n,k,t,margin)
                    if best is None or z>best[0]:best=(z,float(t),float(margin),n,k)
            if best:_,t,m,n,k=best;status="calibration_target_met"
            else:t,m,n,k,status=1.0001,0.,0,0,"unsupported_on_calibration"
            pol[group]={"threshold":t,"margin":m,"status":status,"accepted":n,"correct":k,"eligible_selected":len(a),"precision":k/n if n else None}
        out[label]=pol
    return out,h.hexdigest()
def matches(pred,gold):
    graph=[]
    for p in pred:
        graph.append([i for i,g in enumerate(gold) if p["field"]==g["field"] and p["old"]==g["old"] and p["new"]==g["new"] and p["shot_id"]==g["shot_id"] and p["lower_pts"]<g["pts"]<=p["upper_pts"]])
    used={}
    def dfs(i,seen):
        for j in graph[i]:
            if j in seen:continue
            seen.add(j)
            if j not in used or dfs(used[j],seen):used[j]=i;return True
        return False
    for i in range(len(pred)):dfs(i,set())
    return {i:j for j,i in used.items()}
def sensor_support(e,schedule):
    loc={f["pts"]:i for i,f in enumerate(e["frames"])};selected={r:[] for r in ROIS}
    for i,row in enumerate(schedule):
        for r in row["selected"]:selected[r].append(i)
    support=set()
    for j,g in enumerate(e["events"]):
        i=loc[g["pts"]];r=g["field"];pivot=e["frames"][i];sel=selected[r]
        def side(ix,v,window):
            seen=set();last=None
            for z in ix:
                fr=e["frames"][z];p=fr["packets"][r]
                if abs(fr["pts"]-g["pts"])>window or fr["shot_id"]!=pivot["shot_id"] or fr["visibility"][r]!="visible" or not p["candidates"] or not any(c["value"]==v for c in p["candidates"]):break
                h=p["evidence"]["signal_sha256"]
                if h not in seen and (last is None or abs(fr["pts"]-last)>=200):
                    seen.add(h);last=fr["pts"]
                    if len(seen)>=2:return z
            return None
        before=side([x for x in reversed(sel) if x<i],g["old"],1500);after=side([x for x in sel if x>=i],g["new"],1800)
        if before is not None and after is not None and all(e["gold"][z][r]["eligible"] and e["frames"][z]["shot_id"]==pivot["shot_id"] for z in range(before,after+1)):support.add(j)
    return support
def ratio(a,b):return a/b if b else None
def count_metrics(c):
    x=dict(c);x.update(precision=ratio(c["correct"],c["accepted"]),selected_coverage=ratio(c["accepted"],c["selected_visible"]),
                       correct_dense_fraction=ratio(c["correct"],c["dense_visible"]),wrong_accepted=c["accepted"]-c["correct"])
    return x
def boot(groups,a,b):
    z=np.array([[x.get(a,0),x.get(b,0)] for x in groups]);ids=np.random.default_rng(13).integers(len(z),size=(1000,len(z)));s=z[ids].sum(axis=1);ok=s[:,1]>0
    return list(map(float,np.percentile(s[ok,0]/s[ok,1],[2.5,97.5]))) if ok.any() else None

def evaluate(model,policies,split):
    fields={n:{p:{g:Counter() for g in GROUPS} for p in policies} for n in POLICIES};fg={n:{p:[] for p in policies} for n in POLICIES}
    ec={n:{p:{g:Counter() for g in GROUPS} for p in ("strict","permissive")} for n in POLICIES};elat={n:{p:[] for p in ("strict","permissive")} for n in POLICIES}
    sched={n:Counter() for n in POLICIES};attempt_group={n:Counter() for n in POLICIES};h=hashlib.sha256();dense_groups=Counter();nog=Counter()
    for e in dataset(split):
        h.update(e["source_sha256"].encode());h.update(digest(e["gold"]).encode())
        dense=Counter(GROUP[r] for g in e["gold"] for r in ROIS if g[r]["eligible"])
        dense_groups.update(dense);nog.update(GROUP[z["field"]] for z in e["events"])
        for name in POLICIES:
            t0=time.perf_counter();schedule,budget=run_schedule(e,name);rr=extract(schedule);sc=scores(rr,model);support=sensor_support(e,schedule)
            c={p:{g:Counter(dense_visible=dense[g]) for g in GROUPS} for p in policies};props={p:Intervals() for p in ("strict","permissive")};pr={p:[] for p in props}
            for (row,fs,reset),rank,gold in zip(rr,sc,e["gold"]):
                m=row["metadata"];obs=row["observed"];selected=row["selected"]
                strict=predict(m,rank,policies["strict"]);hi=predict(m,rank,policies["high"])
                for p,o in (("strict",strict),("high",hi)):
                    for r in selected:
                        a=o[r];ok=gold[r]["eligible"];accept=a["status"]=="candidate"
                        c[p][GROUP[r]].update(selected_visible=int(ok),accepted=int(ok and accept),correct=int(ok and accept and a["value"]==gold[r]["value"]),
                                                unsafe_accepted=int(accept and not ok),unsafe_missing=int(accept and not obs[r]["candidates"]))
                pr["strict"].extend(props["strict"].step(m,obs,strict,reset));pr["permissive"].extend(props["permissive"].step(m,obs,predict(m,rank,LOW),reset))
            sched[name].update(measured_proxy_ms=budget["measured_proxy_ms"],fixed5_budget_ms=budget["fixed5_budget_ms"],
                               attempts=budget["attempts"],unused_budget_ms=budget["unused_budget_ms"],budget_blocked_rois=budget["budget_blocked_rois"],
                               source_seconds=(e["frames"][-1]["pts"]-e["frames"][0]["pts"]+100)/1000,cpu_seconds=time.perf_counter()-t0)
            attempt_group[name].update(budget["attempts_by_group"])
            for p in policies:
                combined=Counter()
                for group,z in c[p].items():fields[name][p][group].update(z);combined.update(z)
                fg[name][p].append(dict(combined))
            for p,pp in pr.items():
                match=matches(pp,e["events"]);z={g:Counter() for g in GROUPS}
                for i,a in enumerate(e["events"]):
                    group=GROUP[a["field"]];z[group]["gold"]+=1
                    if i in support:z[group]["sensor_supported_gold"]+=1
                for i,a in enumerate(pp):
                    group=GROUP[a["field"]];z[group]["predicted"]+=1;z[group]["confirmed"]+=int(a["event_confirmed"] or a["action_confirmed"])
                    if i in match:
                        j=match[i];z[group]["matched"]+=1;z[group]["sensor_supported_matched"]+=int(j in support);elat[name][p].append(a["available_pts"]-e["events"][j]["pts"])
                for group,v in z.items():ec[name][p][group].update(v)
    result={}
    def ev_metrics(c):
        return dict(c,precision=ratio(c["matched"],c["predicted"]),recall=ratio(c["matched"],c["gold"]),sensor_supported_recall=ratio(c["sensor_supported_matched"],c["sensor_supported_gold"]))
    for n,c in sched.items():
        z=dict(c,measured_proxy_ms_per_source_second=c["measured_proxy_ms"]/c["source_seconds"],budget_fraction=c["measured_proxy_ms"]/c["fixed5_budget_ms"],attempts_by_group=dict(attempt_group[n]))
        fr={}
        for p in policies:
            x=Counter()
            for v in fields[n][p].values():x.update(v)
            m=count_metrics(x);m["correct_per_proxy_cpu_second"]=x["correct"]/(c["measured_proxy_ms"]/1000)
            fr[p]={"overall":m,"precision_ci":boot(fg[n][p],"correct","accepted"),"dense_yield_ci":boot(fg[n][p],"correct","dense_visible"),
                   "groups":{g:count_metrics(v) for g,v in fields[n][p].items()}}
        ev={}
        for p in ("strict","permissive"):
            x=Counter()
            for v in ec[n][p].values():x.update(v)
            la=elat[n][p];m=ev_metrics(x);m.update(median_latency_ms=float(np.median(la)) if la else None,p95_latency_ms=float(np.percentile(la,95)) if la else None)
            ev[p]={"overall":m,"groups":{g:ev_metrics(v) for g,v in ec[n][p].items()}}
        result[n]={"schedule":z,"field_models":fr,"events":ev}
    return {"episodes":COHORTS[split][0],"source_digest":h.hexdigest(),"dense_visible_by_group":dict(dense_groups),"gold_events_by_group":dict(nog),"policies":result}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();t=time.perf_counter()
    model,train_hash=fit();print("fit",model["training_rows"],round(time.perf_counter()-t,1),flush=True)
    pol,cal_hash=calibrate(model);card={"status":"generated_roi_sensor_only","generator":VERSION,"plan_sha256":sha(HERE/"plan.json"),"cost_profile_sha256":sha(HERE/"cost-profile.json"),
         "train_digest":train_hash,"cal_digest":cal_hash,"model":model,"policies":pol}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"model.json").write_text(json.dumps(card,separators=(",",":"))+"\n")
    print("frozen",round(time.perf_counter()-t,1),flush=True)
    report={"status":"synthetic_roi_candidate_only_not_real_accuracy","model_sha256":sha(a.out/"model.json"),"holdouts":{}}
    for split in ("mixed_test","novel_field_dropout"):
        r=evaluate(model,pol,split);report["holdouts"][split]=r
        for n,v in r["policies"].items():
            m=v["field_models"]["strict"]["overall"];e=v["events"]["permissive"]["overall"]
            print(split,n,"budget",round(v["schedule"]["budget_fraction"],4),"precision",round(m["precision"] or 0.,4),"yield",round(m["correct_dense_fraction"] or 0.,4),"matches",e.get("matched",0),"proposals",e.get("predicted",0),"support",e.get("sensor_supported_gold",0),"gold",e.get("gold",0),flush=True)
    report["seconds_total"]=round(time.perf_counter()-t,3);(a.out/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":main()
