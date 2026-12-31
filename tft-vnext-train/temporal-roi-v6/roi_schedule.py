"""Causal per-ROI scheduling; current mask metadata only before choice,
recognition feedback only for selected ROI. Exact cumulative fixed5 cost cap."""
from __future__ import annotations
import json,random
from pathlib import Path
from roi_sim import GROUP,ROIS,GROUPS
P=Path(__file__).resolve().parent
TARGET=json.loads((P/"plan.json").read_text())["target_ms"]
COST_BY_GROUP=json.loads((P/"cost-profile.json").read_text())["cost_ms"]
COST={r:COST_BY_GROUP[g] for r,g in GROUP.items()}
def metadata(fr):return {k:fr[k] for k in ("pts","time_base","source_sha256","shot_id","cut","view_role","patch","phase","quality","visibility")}
def visible(meta,r):return meta["view_role"]=="own" and meta["patch"]=="toy-known" and meta["visibility"][r]=="visible"
def context(meta):return (meta["source_sha256"],meta["shot_id"],meta["view_role"],meta["patch"],meta["phase"])
class Fixed5:
    def __init__(self):self.last=None
    def choose(self,meta):
        t=meta["pts"]
        if self.last is not None and t-self.last<200:return []
        self.last=t;return [r for r in ROIS if visible(meta,r)]
class Budget:
    def __init__(self,adaptive=False):
        self.adaptive=adaptive;self.credit=0.;self.capacity=2*sum(COST.values());self.key=None;self.last_pts=None;self.next_due={};self.last_attempt={};self.feedback_state={}
        self.total_spent=0.;self.total_deposit=0.;self.max_over=0.;self.skipped_budget=0
    def choose(self,meta,deposit):
        t=meta["pts"];k=context(meta)
        if k!=self.key or meta["cut"] or self.last_pts is not None and t-self.last_pts>1500:
            self.next_due.clear();self.last_attempt.clear();self.feedback_state.clear()
        self.key=k;self.last_pts=t;self.total_deposit+=deposit;self.credit=min(self.capacity,self.credit+deposit)
        ready=[]
        for r in ROIS:
            if not visible(meta,r):
                self.next_due.pop(r,None);self.last_attempt.pop(r,None);self.feedback_state.pop(r,None);continue
            period=TARGET[GROUP[r]];self.next_due.setdefault(r,t);age=t-self.last_attempt.get(r,t-int(period*3))
            due=t>=self.next_due[r]
            urgency=age/period
            if self.adaptive:
                f=self.feedback_state.get(r,{})
                # Uncertainty and credible recent change use prior selected
                # readings only. Persistent no-candidate backs off, never fills.
                ambiguity=f.get("uncertainty",.5)
                urgency+=.45*ambiguity
                if t<f.get("change_until",-1):urgency+=.65
                if f.get("misses",0)>=2 and t<f.get("backoff_until",-1) and age<max(600,period*3):
                    urgency-=1.5
                if age>=100 and urgency>=1.0:due=True
                if age<100:due=False
                if urgency<.75 and age<max(500,period*2):due=False
            if due:
                # Cost-aware ranking without starving high-cost ROIs: age urgency
                # grows unbounded if repeatedly budget-blocked; sqrt cost is a
                # modest efficiency penalty, not an oracle of truth.
                priority=(urgency+(.1 if GROUP[r] in ("item","shop") else 0))/(COST[r]**.18)
                ready.append((priority,r))
        chosen=[]
        for _,r in sorted(ready,key=lambda z:(-z[0],z[1])):
            c=COST[r]
            if c>self.credit+1e-9:self.skipped_budget+=1;continue
            self.credit=max(0.,self.credit-c);self.total_spent+=c;chosen.append(r);self.last_attempt[r]=t
            period=TARGET[GROUP[r]]
            while self.next_due[r]<=t:self.next_due[r]+=period
        self.max_over=max(self.max_over,self.total_spent-self.total_deposit)
        if self.total_spent>self.total_deposit+1e-6:raise ValueError("fixed5 cumulative budget exceeded")
        return chosen
    def feedback(self,meta,selected,packets):
        if set(selected)!=set(packets):raise ValueError("feedback outside selected ROI")
        if not self.adaptive:return
        t=meta["pts"]
        for r,p in packets.items():
            if not visible(meta,r):raise ValueError("hidden ROI feedback")
            q=self.feedback_state.setdefault(r,{})
            cs=p["candidates"]
            if not cs:
                q["misses"]=q.get("misses",0)+1;q["uncertainty"]=1.
                if q["misses"]>=2:q["backoff_until"]=t+500
                continue
            q["misses"]=0;q["backoff_until"]=-1
            v=cs[0]["value"];s=cs[0]["score"];m=s-(cs[1]["score"] if len(cs)>1 else 0)
            good=s>=.80 and m>=.15
            q["uncertainty"]=min(1.,max(0.,(1-s)+(.25 if m<.13 else 0)))
            if good and q.get("credible") and q.get("value")!=v:q["change_until"]=t+600
            q["value"]=v;q["credible"]=good
class RandomTrain:
    def __init__(self,seed):
        self.rng=random.Random(seed);self.rates={r:self.rng.choice((.25,.5,.75)) for r in ROIS};self.last={}
    def choose(self,meta):
        t=meta["pts"];out=[]
        for r in ROIS:
            if visible(meta,r):
                if self.rng.random()<self.rates[r] or t-self.last.get(r,-999)>1000:out.append(r);self.last[r]=t
        return out

def run_schedule(e,name):
    """Select metadata first, reveal expensive per-ROI packets only for chosen.
    Output rows are actual selected source samples, no unseen values."""
    if name not in ("fixed5","static_field_rates","adaptive_priority"):raise ValueError("unknown scheduling policy")
    baseline=Fixed5();policy=Budget(name=="adaptive_priority") if name!="fixed5" else None
    schedule=[];cost=0.;basecost=0.;pergroup={g:0 for g in GROUPS}
    for fr in e["frames"]:
        m=metadata(fr);bs=baseline.choose(m);deposit=sum(COST[r] for r in bs);basecost+=deposit
        selected=bs if name=="fixed5" else policy.choose(m,deposit)
        observed={r:fr["packets"][r] for r in selected}
        if policy:policy.feedback(m,selected,observed)
        cost+=sum(COST[r] for r in selected)
        for r in selected:pergroup[GROUP[r]]+=1
        schedule.append({"metadata":m,"selected":selected,"observed":observed,"budget_deposit":deposit})
    if cost>basecost+1e-6:raise ValueError("budget cap")
    return schedule,{"measured_proxy_ms":cost,"fixed5_budget_ms":basecost,"attempts":sum(pergroup.values()),"attempts_by_group":pergroup,
                     "unused_budget_ms":basecost-cost,"budget_blocked_rois":policy.skipped_budget if policy else 0,"max_cumulative_over_ms":policy.max_over if policy else 0}
