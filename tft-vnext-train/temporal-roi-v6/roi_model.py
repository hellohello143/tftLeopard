"""Per-ROI generated current-candidate scorer and sampled state brackets."""
from __future__ import annotations
import math
from collections import deque
from roi_sim import ROIS,GROUP,GROUPS,verify_packet
from roi_schedule import visible,context
FEATURES=("raw_score","rank","margin","top_score","quality_blur","quality_overlay",
          *("group_"+g for g in GROUPS),"previous_weight","same_top_weight","same_any_score_weight","competing_weight",
          "same_top_streak","distinct_prior_packets","duplicate_packet","age_since_prior_seconds","selected_missing_run")
def sigmoid(x):
    if x>=0:return 1/(1+math.exp(-min(700,x)))
    z=math.exp(max(-700,x));return z/(1+z)
def probability(model,x):
    z=model["intercept"]
    for tree in model["trees"]:
        i=0
        while not tree[i][0]:
            _,f,t,l,r,_=tree[i];i=l if x[f]<=t else r
        z+=tree[i][5]
    return sigmoid(z)
def ref(meta,r,p):
    return {"source_sha256":meta["source_sha256"],"pts":meta["pts"],"time_base":meta["time_base"],"shot_id":meta["shot_id"],
            "roi":r,"bbox_xyxy_px":p["evidence"]["bbox_xyxy_px"],"signal_sha256":p["evidence"]["signal_sha256"]}
class Stream:
    def __init__(self):
        self.h={r:deque() for r in ROIS};self.seen={r:set() for r in ROIS};self.miss={};self.key=None;self.pts=None
    def step(self,meta,observed):
        if meta["time_base"]!=[1,1000]:raise ValueError("expected millisecond source clock")
        if not set(observed)<=set(ROIS):raise ValueError("unknown observed ROI")
        t=meta["pts"];k=context(meta)
        reset=k!=self.key or meta["cut"] or self.pts is not None and t-self.pts>1500
        if self.pts is not None and t<=self.pts:raise ValueError("nonmonotonic")
        if reset:
            for q in self.h.values():q.clear()
            for z in self.seen.values():z.clear()
            self.miss.clear()
        self.key=k;self.pts=t;out={}
        for r in ROIS:
            q=self.h[r];seen=self.seen[r]
            if not visible(meta,r):
                q.clear();seen.clear();self.miss.pop(r,None)
                if r in observed:raise ValueError("hidden recognition")
                continue
            while q and t-q[0][0]>2500:q.popleft()
            if r not in observed:continue # no output, not negative or carried value
            p=observed[r];verify_packet(r,p);cs=p["candidates"]
            if not cs:
                q.clear();seen.clear();self.miss[r]=self.miss.get(r,0)+1;out[r]=[];continue
            h=p["evidence"]["signal_sha256"];dup=h in seen;cur=ref(meta,r,p)
            prior=[z for z in q if z[2]["signal_sha256"]!=h];weighted=[(math.exp(-(t-z[0])/900),z) for z in prior];total=sum(w for w,z in weighted)
            rows=[]
            for rank,c in enumerate(cs):
                v=c["value"];s=c["score"];m=s-max((a["score"] for j,a in enumerate(cs) if j!=rank),default=0.)
                st=sum(w for w,z in weighted if z[1][0]["value"]==v);sa=sum(w*next((a["score"] for a in z[1] if a["value"]==v),0.) for w,z in weighted)
                streak=0
                for z in reversed(prior):
                    if z[1][0]["value"]!=v:break
                    streak+=1
                age=min(3.,(t-prior[-1][0])/1000) if prior else 3.
                x=[s,float(rank),m,cs[0]["score"],float(meta["quality"]=="blur"),float(meta["quality"]=="overlay")]
                x.extend(float(GROUP[r]==g) for g in GROUPS)
                x.extend([total,st,sa,total-st,float(streak),float(len(prior)),float(dup),age,float(self.miss.get(r,0))])
                rows.append({"value":v,"rank":rank,"x":x,"current_evidence":cur,"evidence":[z[2] for z in prior]+[cur]})
            out[r]=rows;self.miss.pop(r,None)
            if not dup:q.append((t,[dict(c) for c in cs],cur));seen.add(h)
        return out,reset
def predict(meta,ranked,policy):
    out={}
    for r,rows in ranked.items():
        if not rows:out[r]={"status":"abstain","reason":"visible_ocr_no_candidate","value":None,"evidence":[]};continue
        p,row=rows[0];margin=p-(rows[1][0] if len(rows)>1 else 0)
        accepted=p>=policy[GROUP[r]]["threshold"] and margin>=policy[GROUP[r]]["margin"]
        out[r]={"status":"candidate" if accepted else "abstain","reason":None if accepted else "confidence_or_margin","value":row["value"] if accepted else None,
                "score":round(float(p),8),"runner_margin":round(float(margin),8),"current_evidence":row["current_evidence"] if accepted else None,
                "evidence":row["evidence"] if accepted else [],"available_pts":meta["pts"] if accepted else None,"scope":"generated_roi_candidate_only","value_carried":False}
    return out
class Intervals:
    """Two distinct current-selected old/new boundary supports >=200ms.
    Unsampled ROI contributes nothing; known physical mask clears, selected
    missing clears. Bracket never claims continuous visibility or action."""
    def __init__(self):
        self.state={};self.pending={};self.last_selected={};self.seen={r:set() for r in ROIS};self.key=None;self.pts=None
    def clear(self,r):
        self.state.pop(r,None);self.pending.pop(r,None);self.last_selected.pop(r,None);self.seen[r].clear()
    def step(self,meta,observed,answers,reset=False):
        t=meta["pts"];k=context(meta)
        if reset or k!=self.key or meta["cut"] or self.pts is not None and t-self.pts>1500:
            for r in ROIS:self.clear(r)
        self.key=k;self.pts=t;out=[]
        for r in ROIS:
            if not visible(meta,r):self.clear(r);continue
            if r not in observed:
                if t-self.last_selected.get(r,t)>1500:self.clear(r)
                continue
            p=observed[r];a=answers.get(r,{})
            if not p["candidates"]:self.clear(r);continue
            self.last_selected[r]=t
            if a.get("status")!="candidate":continue
            e=a["current_evidence"];h=e["signal_sha256"];v=a["value"]
            if e!=ref(meta,r,p) or not any(c["value"]==v for c in p["candidates"]) or any(z["pts"]>t for z in a["evidence"]):raise ValueError("unsupported candidate")
            if h in self.seen[r]:continue
            self.seen[r].add(h)
            old=self.state.get(r)
            if old and old["value"]==v:
                self.pending.pop(r,None)
                if t-old["last"]["pts"]>=200:old["last"]=e
                continue
            pending=self.pending.get(r)
            if not pending or pending["value"]!=v or t-pending["first"]["pts"]>1500:
                self.pending[r]={"value":v,"first":e};continue
            if t-pending["first"]["pts"]<200:continue
            self.pending.pop(r,None)
            if old:
                lo=old["last"]["pts"];hi=pending["first"]["pts"]
                if 0<hi-lo<=1800:
                    out.append({"field":r,"old":old["value"],"new":v,"subject":"ownerA","shot_id":meta["shot_id"],"lower_pts":lo,"upper_pts":hi,"available_pts":t,
                                "evidence":[old["first"],old["last"],pending["first"],e],"kind":"sampled_state_difference_candidate","continuous_visibility_claim":False,
                                "event_confirmed":False,"action_confirmed":False})
            self.state[r]={"value":v,"first":pending["first"],"last":e}
        return out
