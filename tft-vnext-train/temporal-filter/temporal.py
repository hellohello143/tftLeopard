"""Causal candidate re-ranking + conservative interval hypothesis consumer.

This implementation deliberately accepts only *generated sensor packets*. It is
not a real video observer, online-game tool, or normative claim publisher.
The public output is a proposal with exact observable source pointers.
"""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
import math
from simulate import FIELDS, VALUES, ACTIONS, digest

VERSION="causal-toy-v1"
MAX_GAP=1500
HISTORY_MS=2500
DECAY_MS=900
BASE_FEATURES=("score","rank","margin_from_other","top_score","quality_blur","quality_overlay",
               "field_stage","field_gold","field_level","field_shop","field_item")
TIME_FEATURES=("past_weight","same_top_weight","same_any_score_weight","same_top_fraction",
               "same_any_fraction","latest_top_agrees","latest_decay","prior_top_conflict_weight",
               "independent_past_count","duplicate_signal")
RICH_FEATURES=("visible_continuity_seconds","span_continuity_seconds","other_visible_fraction","planning_phase",
               "current_candidate_count","recent_same_top_weight","recent_conflict_weight","historical_top_score_mean",
               "historical_top_score_std","historical_top_changes_fraction","historical_distinct_tops","current_top_streak",
               "current_score_minus_last_top_score","last_candidate_score","current_cue_count","current_max_cue_score")
def sigmoid(x):
    if x>=0: return 1/(1+math.exp(-min(700,x)))
    v=math.exp(max(-700,x));return v/(1+v)
def evidence_ref(frame,field,obs):
    e=obs["evidence"]
    return {"source_sha256":frame["source_sha256"],"source_class":"synthetic_observation",
            "pts":frame["pts"],"time_base":list(frame["time_base"]),"shot_id":frame["shot_id"],
            "view_role":frame["view_role"],"view_subject":frame["view_subject"],"field":field,
            "bbox_xyxy_px":list(e["bbox_xyxy_px"]),"signal_sha256":e["signal_sha256"]}
def eligible(frame):
    return (frame.get("source_class")=="synthetic_observation" and frame.get("grant_scope")=="generated_original_local_training"
            and frame.get("view_role")=="own" and frame.get("view_subject")=="ownerA"
            and frame.get("hud_subject")=="ownerA" and frame.get("patch_scope")=="toy-known")
def frame_key(f):
    return (f["episode_id"],f["source_sha256"],f["shot_id"],f.get("view_role"),f.get("view_subject"),
            f.get("hud_subject"),f.get("phase"),f.get("patch_scope"))
def sha256_string(v):
    return isinstance(v,str) and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def validate_frame(frame):
    # Fail-closed desktop-only prototype. The real v0.1 registry remains the
    # authority for actual media; these markers are for generated fixtures only.
    if frame.get("source_class")!="synthetic_observation" or frame.get("grant_scope")!="generated_original_local_training":
        raise ValueError("prototype only accepts generated original packets")
    if not isinstance(frame.get("pts"),int) or isinstance(frame["pts"],bool) or frame["pts"]<0 or frame.get("time_base")!=[1,1000]:
        raise ValueError("invalid toy presentation timestamp")
    if not sha256_string(frame.get("source_sha256")): raise ValueError("invalid source pointer")
    if set(frame.get("fields",{}))-set(FIELDS): raise ValueError("unknown field")
    if frame.get("quality") not in ("clear","blur","overlay"): raise ValueError("unknown sensor quality")
    for field,obs in frame["fields"].items():
        if obs.get("visibility") not in ("visible","hidden","occluded","unreadable","foreign_or_unknown"):
            raise ValueError("invalid visibility")
        if obs["visibility"]!="visible":
            if obs.get("candidates") or obs.get("evidence"): raise ValueError("hidden pixels supplied as known candidates")
            continue
        cs=obs.get("candidates",[]);ev=obs.get("evidence")
        if not cs: # a visible region with no recognized candidate is valid,
                   # and not evidence that it is empty.
            if ev is not None: raise ValueError("unsupported evidence with no candidates")
            continue
        if not ev or len(cs)>10 or len(set(c["value"] for c in cs))!=len(cs): raise ValueError("invalid candidates/evidence")
        box=ev.get("bbox_xyxy_px")
        if not (isinstance(box,list) and len(box)==4 and all(type(v)==int for v in box) and 0<=box[0]<box[2]<=640 and 0<=box[1]<box[3]<=480):
            raise ValueError("invalid synthetic ROI")
        if digest(ev.get("signal"))!=ev.get("signal_sha256"): raise ValueError("signal digest mismatch")
        sig=ev["signal"]
        if sig.get("synthetic_only") is not True or sig.get("episode")!=frame["episode_id"] or sig.get("field")!=field or sig.get("candidate_packet")!=cs or sig.get("bbox_xyxy_px")!=box:
            raise ValueError("evidence packet substitution")
        for c in cs:
            if c["value"] not in VALUES[field] or type(c["score"]) not in (float,int) or not math.isfinite(c["score"]) or not 0<=c["score"]<=1: raise ValueError("invalid candidate")
        if any(a["score"]<b["score"] for a,b in zip(cs,cs[1:])): raise ValueError("unsorted candidates")
    for c in frame.get("cues",[]):
        if c.get("field") not in ACTIONS or c.get("action") not in ACTIONS[c["field"]] or c.get("pts")!=frame["pts"] or c.get("signal_type")!="synthetic_action_cue" or c.get("actor")!="ownerA" or type(c.get("score")) not in (int,float) or not math.isfinite(c["score"]) or not 0<=c["score"]<=1:
            raise ValueError("invalid action cue")
        if digest({k:v for k,v in c.items() if k!="cue_sha256"})!=c.get("cue_sha256"):
            raise ValueError("action cue digest mismatch")

class FeatureStream:
    def __init__(self,mode):
        if mode not in ("independent","causal","causal_rich"): raise ValueError("unknown mode")
        self.mode=mode; self.history={f:deque() for f in FIELDS};self.seen={f:set() for f in FIELDS};self.key=None;self.pts=None;self.visible_since={};self.span_since=None
    def transform(self,frame):
        validate_frame(frame)
        t=frame["pts"];key=frame_key(frame)
        if self.pts is not None and key[:2]==self.key[:2] and t<=self.pts:raise ValueError("non-monotonic PTS in source")
        reset=(key!=self.key or frame.get("cut") or self.pts is not None and t-self.pts>MAX_GAP or not eligible(frame))
        if reset:
            for q in self.history.values(): q.clear()
            for hashes in self.seen.values(): hashes.clear()
            self.visible_since.clear();self.span_since=t
        self.key=key;self.pts=t
        result={}
        for field,q in self.history.items():
            o=frame["fields"].get(field,{})
            if not eligible(frame) or o.get("visibility")!="visible" or not o.get("candidates"):
                q.clear();self.seen[field].clear();self.visible_since.pop(field,None)
                result[field]=[]
                continue
            self.visible_since.setdefault(field,t)
            cs=o["candidates"]; ref=evidence_ref(frame,field,o); h=ref["signal_sha256"]
            while q and t-q[0][0]>HISTORY_MS:q.popleft()
            duplicate=h in self.seen[field]
            # Exact duplicate ROIs never create a new independent historical vote.
            prior=[p for p in q if p[2]["signal_sha256"]!=h]
            values=[]
            for rank,c in enumerate(cs):
                v=c["value"];s=c["score"]
                others=[d["score"] for j,d in enumerate(cs) if j!=rank]
                x=[s,float(rank),s-max(others,default=0.0),cs[0]["score"],
                   float(frame["quality"]=="blur"),float(frame["quality"]=="overlay")]
                x.extend(float(field==f) for f in FIELDS)
                if self.mode in ("causal","causal_rich"):
                    weighted=[(math.exp(-(t-pt)/DECAY_MS),p) for p in prior for pt in [p[0]]]
                    total=sum(w for w,p in weighted)
                    same_top=sum(w for w,p in weighted if p[1][0]["value"]==v)
                    same_any=sum(w*next((cc["score"] for cc in p[1] if cc["value"]==v),0.) for w,p in weighted)
                    last=weighted[-1] if weighted else None
                    x.extend([total,same_top,same_any,same_top/(total+1e-12),same_any/(total+1e-12),
                              float(bool(last) and last[1][1][0]["value"]==v),last[0] if last else 0.,
                              total-same_top,float(len(prior)),float(duplicate)])
                if self.mode=="causal_rich":
                    recent=[(w,p) for w,p in weighted if t-p[0]<=850]
                    tops=[p[1][0]["value"] for p in prior];old_scores=[p[1][0]["score"] for p in prior]
                    mu=sum(old_scores)/len(old_scores) if old_scores else 0.
                    sd=math.sqrt(sum((s0-mu)**2 for s0 in old_scores)/len(old_scores)) if old_scores else 0.
                    changes=sum(a!=b for a,b in zip(tops,tops[1:]))/max(1,len(tops)-1)
                    streak=0
                    for z in reversed(tops):
                        if z!=v:break
                        streak+=1
                    same_recent=sum(w for w,p in recent if p[1][0]["value"]==v)
                    conflict_recent=sum(w for w,p in recent if p[1][0]["value"]!=v)
                    cues=[c for c in frame.get("cues",[]) if c["field"]==field]
                    last_score=next((cc["score"] for cc in prior[-1][1] if cc["value"]==v),0.) if prior else 0.
                    x.extend([min(5.,(t-self.visible_since[field])/1000),min(5.,(t-self.span_since)/1000),
                              sum(f0!=field and frame["fields"].get(f0,{}).get("visibility")=="visible" for f0 in FIELDS)/(len(FIELDS)-1),
                              float(frame["phase"]=="planning"),float(len(cs)),same_recent,conflict_recent,mu,sd,
                              changes,float(len(set(tops))),float(streak),s-(old_scores[-1] if old_scores else s),
                              last_score,float(len(cues)),max((c0["score"] for c0 in cues),default=0.)])
                parents=([p[2] for p in prior] if self.mode in ("causal","causal_rich") else [])+[ref]
                values.append({"candidate":v,"x":x,"rank":rank,"ref":ref,"parents":parents,
                               "auxiliary_cue_evidence":[dict(c0) for c0 in frame.get("cues",[]) if c0["field"]==field] if self.mode=="causal_rich" else [],
                               "context_ref":{"pts":t,"source_sha256":frame["source_sha256"],"phase":frame["phase"],"quality":frame["quality"],
                                              "visibility_by_field":{f0:frame["fields"].get(f0,{}).get("visibility","missing") for f0 in FIELDS}}})
            result[field]=values
            # Copy state as immutable containers. Do not mutate source frames.
            if not duplicate:
                q.append((t,[dict(c) for c in cs],ref));self.seen[field].add(h)
        return result,reset

def probability(model,x):
    if model.get("score_type")=="raw": return x[0]
    if model.get("score_type")=="hist_gbm":
        z=model["intercept"]
        for tree in model["trees"]:
            i=0
            while not tree[i][0]:
                _,f,thr,left,right,val=tree[i]
                i=left if x[f]<=thr else right
            z+=tree[i][5]
        return sigmoid(z)
    co=model["coef"]; bias=model["intercept"]
    return sigmoid(bias+sum(w*v for w,v in zip(co,x)))

class Observer:
    def __init__(self,model,threshold,margin=0.02):
        self.model=model;self.threshold=threshold;self.margin=margin;self.stream=FeatureStream(model["mode"])
    def step(self,frame):
        features,reset=self.stream.transform(frame)
        return self.predict_features(frame,features,reset)
    def predict_features(self,frame,features,reset):
        output={}
        for f,rows in features.items():
            if not rows:
                output[f]={"status":"abstain","reason":"ineligible_view_or_missing","value":None,"score":None,"evidence":[]}
                continue
            evaluated=sorted([(probability(self.model,row["x"]),row) for row in rows],key=lambda i:(-i[0],i[1]["rank"]))
            score,r=evaluated[0]; runner=evaluated[1][0] if len(evaluated)>1 else 0
            threshold=self.threshold[f] if isinstance(self.threshold,dict) else self.threshold
            margin=self.margin[f] if isinstance(self.margin,dict) else self.margin
            accepted=score>=threshold and score-runner>=margin
            output[f]={"status":"candidate" if accepted else "abstain","reason":None if accepted else "confidence_or_margin",
                       "value":r["candidate"] if accepted else None,"score":round(score,8),
                       "current_evidence":r["ref"] if accepted else None,"evidence":r["parents"] if accepted else [],
                       "auxiliary_cue_evidence":r.get("auxiliary_cue_evidence",[]) if accepted else [],
                       "context_ref":r.get("context_ref") if accepted else None,
                       "availability_pts":frame["pts"] if accepted else None,"scope":"causal_synthetic_candidate",
                       "runner_margin":round(score-runner,8)}
        return output,reset

class EventProposer:
    """State differences, not confirmed player actions. No smoothing across masks.
    Old/new boundaries must be independently supported; optional action cues
    remain separately typed hypotheses with confidence and candidate source IDs."""
    def __init__(self,cue_threshold=.92,max_bracket_ms=1800):
        self.cue_threshold=cue_threshold;self.max_bracket_ms=max_bracket_ms
        self.confirmed={};self.pending={};self.cues={f:deque() for f in FIELDS};self.seen={f:set() for f in FIELDS}
        self.key=None;self.pts=None
    def step(self,frame,observations,reset=False):
        validate_frame(frame)
        t=frame["pts"]; key=frame_key(frame)
        if self.pts is not None and key[:2]==self.key[:2] and t<=self.pts:raise ValueError("non-monotonic event PTS")
        if reset or key!=self.key or frame.get("cut") or not eligible(frame) or self.pts is not None and t-self.pts>MAX_GAP:
            self.confirmed.clear();self.pending.clear()
            for q in self.cues.values():q.clear()
            for hashes in self.seen.values():hashes.clear()
        self.pts=t;self.key=key
        if not eligible(frame):return []
        out=[]
        for f in FIELDS:
            q=self.cues[f]; obs=observations[f]; raw=frame["fields"].get(f,{})
            if raw.get("visibility")!="visible" or not raw.get("candidates"):
                self.confirmed.pop(f,None);self.pending.pop(f,None);q.clear();self.seen[f].clear();continue
            while q and t-q[0]["pts"]>3500:q.popleft()
            q.extend(c for c in frame.get("cues",[]) if c["field"]==f and c["score"]>=.70)
            if obs["status"]!="candidate":continue
            v=obs["value"];e=obs.get("current_evidence");expected=evidence_ref(frame,f,raw)
            if (e!=expected or v not in {c["value"] for c in raw["candidates"]} or obs.get("scope")!="causal_synthetic_candidate" or obs.get("availability_pts")!=t or not obs.get("evidence") or expected not in obs["evidence"] or any(r.get("pts",t+1)>t or r.get("source_sha256")!=frame["source_sha256"] or r.get("view_subject")!=frame["view_subject"] or r.get("shot_id")!=frame["shot_id"] or r.get("field")!=f for r in obs["evidence"])):
                raise ValueError("candidate does not have current causal source evidence")
            h=e["signal_sha256"]
            if h in self.seen[f]:continue
            self.seen[f].add(h)
            old=self.confirmed.get(f)
            # Re-observation of known candidate updates the last observed bound,
            # but an exact duplicate cannot advance the independent evidence time.
            if old and old["value"]==v:
                self.pending.pop(f,None)
                if old["last"]["signal_sha256"]!=h:
                    old["last"]=e;old["last_obs"]=obs
                continue
            p=self.pending.get(f)
            if not p or p["value"]!=v or t-p["first"]["pts"]>MAX_GAP:
                self.pending[f]={"value":v,"first":e,"first_obs":obs,"second":None};continue
            if p["first"]["signal_sha256"]==h:continue
            p["second"]=e;p["second_obs"]=obs
            self.pending.pop(f,None)
            if old:
                lo=old["last"]["pts"];hi=p["first"]["pts"]
                if 0<hi-lo<=self.max_bracket_ms:
                    cues=[c for c in q if lo<c["pts"]<=hi and c["actor"]==frame["view_subject"]]
                    actions={c["action"] for c in cues}
                    selected=[c for c in cues if c["score"]>=self.cue_threshold] if len(actions)==1 else []
                    
                    supporting_observations=[old["first_obs"],old["last_obs"],p["first_obs"],p["second_obs"]]
                    parents={ (r["pts"],r["signal_sha256"]):r for o in supporting_observations for r in o["evidence"]}
                    event={"kind":"observed_state_difference_candidate","field":f,"old":old["value"],"new":v,"subject":frame["view_subject"],
                           "shot_id":frame["shot_id"],"source_sha256":frame["source_sha256"],"lower_pts":lo,"upper_pts":hi,"time_base":[1,1000],
                           "available_pts":t,"evidence":list(parents.values()),"boundary_evidence":[old["first"],old["last"],p["first"],p["second"]],
                           "boundary_scores":[o["score"] for o in supporting_observations],
                           "boundary_margins":[o["runner_margin"] for o in supporting_observations],
                           "boundary_context":[o.get("context_ref") for o in supporting_observations],
                           "boundary_auxiliary_cues":[o.get("auxiliary_cue_evidence",[]) for o in supporting_observations],
                           "observed_cue_candidates":[dict(c) for c in cues],
                           "action_hypothesis":selected[0]["action"] if selected else None,
                           "cue_evidence":[dict(c) for c in selected],"action_confirmed":False,"scope":"causal_synthetic_candidate"}
                    out.append(event)
            self.confirmed[f]={"value":v,"first":p["first"],"last":p["second"],"first_obs":p["first_obs"],"last_obs":p["second_obs"]}
        return out
