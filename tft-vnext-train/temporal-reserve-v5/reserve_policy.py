"""Budget-matched base-reserve+backoff scheduler, source packets never guessed."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"temporal-sampling-v4"));sys.path.insert(0,str(ROOT/"temporal-filter"))
from temporal import eligible
from simulate import FIELDS
from schedule import select_indices,run_schedule as previous_run,Adaptive
CREDIT=.45
class Reserve:
    """400ms baseline guaranteed, additional midpoint only if independent 200ms
    spacing and enough budget. Source-sample token accounting, not guessed fps.
    Current scout + past selected recognition feedback only."""
    def __init__(self,threshold=.65,backoff=.55,idle=2.4,use_scout=True,use_feedback=True):
        self.threshold=threshold;self.backoff_fraction=backoff;self.idle=idle;self.use_scout=use_scout;self.use_feedback=use_feedback
        self.credit=1.;self.cap=3.;self.next_base=None;self.last_selected=None;self.last_t=None
        self.burst_until=-1;self.recovery_until=-1;self.backoff_until=-1;self.consecutive_bad=0;self.last_top={};self.last_shot=None
        self.reason=None;self.extra_count=0;self.base_count=0;self.backoff_blocks=0;self.credit_blocks=0;self.midpoints=0;self.min_credit=1.;self.base_credit_blocks=0
    def choose(self,scout):
        t=scout["pts"]
        if self.last_t is not None and t<=self.last_t:raise ValueError("nonmonotonic scout time")
        self.last_t=t;self.credit=min(self.cap,self.credit+CREDIT)
        if self.use_scout and (scout.get("change_score",0)>=self.threshold or scout.get("cut_hint")):
            self.burst_until=max(self.burst_until,t+650)
            if scout.get("cut_hint"):self.backoff_until=-1;self.consecutive_bad=0
        if self.next_base is None or t>=self.next_base:
            if self.credit<1.-1e-9:self.base_credit_blocks+=1;return False
            self.next_base=t+400;self.last_selected=t;self.credit-=1.;self.min_credit=min(self.min_credit,self.credit)
            self.base_count+=1;self.reason="reserved_base";return True
        # Only actual present samples >=200ms from both base observations.
        # This reserves old-state cadence and avoids eating future base credit.
        if t-self.last_selected<200 or self.next_base-t<200:return False
        self.midpoints+=1
        if t<self.backoff_until:
            self.backoff_blocks+=1;return False
        if self.credit<1.2:
            self.credit_blocks+=1;return False
        triggered=t<=self.burst_until or t<=self.recovery_until
        if not triggered and self.credit<self.idle:return False
        self.credit-=1.;self.min_credit=min(self.min_credit,self.credit);self.last_selected=t
        self.extra_count+=1;self.reason="reserved_midpoint_trigger" if triggered else "reserved_midpoint_idle";return True
    def feedback(self,frame):
        if frame["pts"]!=self.last_selected:raise ValueError("feedback not selected")
        if not self.use_feedback:return
        t=frame["pts"]
        if self.last_shot!=frame["shot_id"] or frame["cut"]:
            self.last_top.clear();self.consecutive_bad=0;self.backoff_until=-1;self.burst_until=max(self.burst_until,t+650)
        self.last_shot=frame["shot_id"]
        if not eligible(frame):
            self.last_top.clear();self.backoff_until=max(self.backoff_until,t+400);return
        visible=0;miss=0;strong_change=False
        for f in FIELDS:
            o=frame["fields"].get(f,{})
            if o.get("visibility")!="visible":self.last_top.pop(f,None);continue
            visible+=1;cs=o.get("candidates",[])
            if not cs:miss+=1;continue
            p=cs[0]["score"];margin=p-(cs[1]["score"] if len(cs)>1 else 0.)
            good=p>=.82 and margin>=.16;v=cs[0]["value"]
            old=self.last_top.get(f)
            if good and old and old[1] and old[0]!=v:strong_change=True
            self.last_top[f]=(v,good)
        if visible:
            frac=miss/visible
            if frac>=self.backoff_fraction:
                self.consecutive_bad+=1
                if self.consecutive_bad>=2:self.backoff_until=max(self.backoff_until,t+900)
                else:self.recovery_until=max(self.recovery_until,t+400)
            else:
                self.consecutive_bad=0
                if frac<=.15:self.backoff_until=-1
                elif frac>0:self.recovery_until=max(self.recovery_until,t+400)
            if strong_change:self.burst_until=max(self.burst_until,t+650)
        else:
            self.backoff_until=max(self.backoff_until,t+400)

def run(e,policy):
    if not isinstance(policy,Reserve):return previous_run(e,policy)
    idx,reasons=select_indices(e["scout"],lambda i:e["frames"][i],policy)
    sec=(e["frames"][-1]["pts"]-e["frames"][0]["pts"]+100)/1000
    scout_n=len(e["scout"]) if policy.use_scout else 0;cost=len(idx)+.05*scout_n
    return {"indices":idx,"reasons":reasons,"recognitions":len(idx),"scout_samples":scout_n,"source_seconds":sec,"recognition_fps":len(idx)/sec,
            "cost_units":cost,"cost_units_per_second":cost/sec,"reserved_base":policy.base_count,"reserved_extra":policy.extra_count,
            "backoff_blocks":policy.backoff_blocks,"credit_blocks":policy.credit_blocks,"midpoints":policy.midpoints,"min_credit":policy.min_credit,"base_credit_blocks":policy.base_credit_blocks}
