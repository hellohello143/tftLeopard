"""Causal scheduling policy. Decision receives scout/time only; expensive packet
is revealed to feedback only after selection. No gold access."""
from __future__ import annotations
from bisect import bisect_left
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"temporal-filter"))
from temporal import eligible
from simulate import FIELDS
SCOUT_COST=.05
class Fixed:
    def __init__(self,fps):
        self.fps=fps;self.last=None;self.reason=None
    def choose(self,scout):
        t=scout["pts"]
        yes=self.last is None or t-self.last>=1000/self.fps-1e-8
        if yes:self.last=t;self.reason="fixed_period"
        return yes
    def feedback(self,frame):pass

class Adaptive:
    """Token bucket constrains average expensive recognition + scout cost.
    Base 2fps, burst 10 when cheap change scout triggers, recovery 5 on prior
    selected low confidence/miss. No current expensive values before choice."""
    def __init__(self,budget,threshold):
        self.budget=budget;self.threshold=threshold;self.rate=budget-10*SCOUT_COST
        self.tokens=1.;self.cap=3.;self.last_t=None;self.last_selected=None;self.burst_until=-1;self.recovery_until=-1
        self.last_top={};self.last_shot=None;self.reason=None
    def choose(self,scout):
        t=scout["pts"]
        if self.last_t is not None:self.tokens=min(self.cap,self.tokens+self.rate*(t-self.last_t)/1000)
        self.last_t=t
        trigger=scout["change_score"]>=self.threshold or scout["cut_hint"]
        if trigger:self.burst_until=max(self.burst_until,t+800)
        period=100 if t<=self.burst_until else 200 if t<=self.recovery_until else 500
        due=self.last_selected is None or t-self.last_selected>=period
        if not due or self.tokens<1.-1e-9:return False
        self.tokens=max(0.,self.tokens-1.);self.last_selected=t
        self.reason="scout_burst" if t<=self.burst_until else "feedback_recovery" if t<=self.recovery_until else "base_period"
        return True
    def feedback(self,frame):
        if frame["pts"]!=self.last_selected:raise ValueError("feedback not selected")
        t=frame["pts"]
        if self.last_shot!=frame["shot_id"] or frame["cut"]:
            self.last_top.clear();self.burst_until=max(self.burst_until,t+800)
        self.last_shot=frame["shot_id"]
        if not eligible(frame):self.last_top.clear();return
        for f in FIELDS:
            o=frame["fields"].get(f,{})
            if o.get("visibility")!="visible":self.last_top.pop(f,None);continue
            cs=o.get("candidates",[])
            if not cs:
                self.recovery_until=max(self.recovery_until,t+900);continue
            v=cs[0]["value"];p=cs[0]["score"];margin=p-(cs[1]["score"] if len(cs)>1 else 0.)
            old=self.last_top.get(f)
            if old is not None and v!=old:self.burst_until=max(self.burst_until,t+500)
            if p<.75 or margin<.13:self.recovery_until=max(self.recovery_until,t+900)
            self.last_top[f]=v

def select_indices(scout,recognize,policy):
    """Recognition callback is called only for selected positions. It must
    supply actual present source packet, not interpolated or cached future."""
    indices=[];reasons=[]
    for i,s in enumerate(scout):
        if policy.choose(s):
            frame=recognize(i);policy.feedback(frame);indices.append(i);reasons.append(policy.reason)
    return indices,reasons

def run_schedule(e,policy):
    idx,reasons=select_indices(e["scout"],lambda i:e["frames"][i],policy)
    duration=(e["frames"][-1]["pts"]-e["frames"][0]["pts"]+100)/1000
    scout_n=len(e["scout"]) if isinstance(policy,Adaptive) else 0
    cost=len(idx)+SCOUT_COST*scout_n
    return {"indices":idx,"reasons":reasons,"recognitions":len(idx),"scout_samples":scout_n,"source_seconds":duration,
            "recognition_fps":len(idx)/duration,"cost_units":cost,"cost_units_per_second":cost/duration}

def sampled_episode(e,indices):
    """View of original source packets. Original source hash remains identity;
    subset is not a new source content digest. No unselected packets included."""
    return {"episode_id":e["episode_id"],"source_sha256":e["source_sha256"],"dataset_class":"synthetic_only",
            "frames":[e["frames"][i] for i in indices],"gold":[e["gold"][i] for i in indices],"events":e["events"]}

def sensor_supported(e,indices):
    """Evaluation only; no source gold enters scheduler. Fixed independent
    support criterion with >=200ms separation, actual dense source visibility
    continuity around the change. All-observable event recall remains primary."""
    frames=e["frames"];pts=[frames[i]["pts"] for i in indices];allpts=[f["pts"] for f in frames]
    support=set();first_attempt=[]
    for j,g in enumerate(e["events"]):
        t=g["pts"];f=g["field"];k=bisect_left(pts,t);i=bisect_left(allpts,t);pivot=frames[i]
        if k<len(indices):
            first=frames[indices[k]]
            if first["shot_id"]==pivot["shot_id"] and first["pts"]-t<=1500:
                first_attempt.append(first["pts"]-t)
        def side(seq,value,window):
            seen=set();last_t=None;boundary=None
            for si in seq:
                ix=indices[si];fr=frames[ix];o=fr["fields"][f];dt=abs(fr["pts"]-t)
                if dt>window:break
                if not eligible(fr) or fr["shot_id"]!=pivot["shot_id"] or fr["phase"]!=pivot["phase"] or o["visibility"]!="visible" or not o["candidates"]:break
                if not any(c["value"]==value for c in o["candidates"]):break
                h=o["evidence"]["signal_sha256"]
                if h not in seen and (last_t is None or abs(fr["pts"]-last_t)>=200):
                    seen.add(h);last_t=fr["pts"];boundary=ix
                    if len(seen)>=2:return boundary
            return None
        before=side(range(k-1,-1,-1),g["old"],1500)
        after=side(range(k,len(indices)),g["new"],1800)
        if before is None or after is None:continue
        # Oracle check that intervening dense view/field was actually human
        # visible; model does not use it or claim continuity on unsampled frames.
        if all(e["gold"][z][f]["eligible"] and frames[z]["shot_id"]==pivot["shot_id"] for z in range(before,after+1)):
            support.add(j)
    return support,first_attempt
