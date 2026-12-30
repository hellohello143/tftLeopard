"""Gap-aware generated-sensor consumer. No output during missing OCR.

Visible OCR failure differs from physical occlusion: recent independent
evidence may rank a later *current* candidate but cannot create a missing
value. Hard event/scene/view/mask boundaries still forbid continuity.
"""
from __future__ import annotations
import sys,copy
from collections import deque
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]/"temporal-filter";sys.path.insert(0,str(BASE))
from simulate import FIELDS
from temporal import FeatureStream,Observer,frame_key,eligible,MAX_GAP,HISTORY_MS,probability,BASE_FEATURES,TIME_FEATURES,RICH_FEATURES
BRIDGE_MS=1200
GAP_FEATURES=("since_last_valid_seconds","missing_run_frames","visible_gap_seconds",
              "recent_missing_fraction","recent_missing_count","short_gap_history_retained",
              "time_since_hard_reset_seconds","overlay_streak","previous_quality_overlay")
class GapFeatureStream:
    def __init__(self):
        self.base=FeatureStream("causal_rich")
        self.last_valid={};self.misses={};self.miss_start={}
        self.recent={f:deque() for f in FIELDS};self.hard_since=None
        self.overlay_streak=0;self.previous_quality=None
    def transform(self,frame):
        t=frame["pts"];k=frame_key(frame);prev=self.base.pts
        hard=(k!=self.base.key or frame.get("cut") or prev is not None and t-prev>MAX_GAP or not eligible(frame))
        # These metadata feature buffers have precisely the same boundaries
        # as base source/scene/POV/phase/patch eligibility.
        if hard:
            self.last_valid.clear();self.misses.clear();self.miss_start.clear()
            for d in self.recent.values():d.clear()
            self.hard_since=t;self.overlay_streak=0;self.previous_quality=None
        retained={};snapshots={}
        for field in FIELDS:
            o=frame["fields"].get(field,{})
            visible=eligible(frame) and o.get("visibility")=="visible"
            valid=visible and bool(o.get("candidates"))
            old=self.last_valid.get(field)
            short=old is not None and 0<=t-old<=BRIDGE_MS and not hard
            if not visible:
                self.last_valid.pop(field,None);self.misses.pop(field,None);self.miss_start.pop(field,None);self.recent[field].clear()
            elif valid and self.misses.get(field,0)>0 and not short:
                # A long visible sensor outage is not permission to carry
                # an old state. Drop history even if the current sample comes
                # back while the last intermediate PTS gap was small.
                self.base.history[field].clear();self.base.seen[field].clear();self.base.visible_since.pop(field,None)
            elif not valid and short:
                # Parent stream clears no-candidate rows by design. Preserve
                # only internal candidate evidence for future re-ranking.
                # No output is produced in this step.
                snapshots[field]=(copy.copy(self.base.history[field]),set(self.base.seen[field]),self.base.visible_since.get(field))
            retained[field]=int(valid and bool(self.misses.get(field)) and short and bool(self.base.history[field]))
        feats,reset=self.base.transform(frame)
        q=frame["quality"]
        self.overlay_streak=self.overlay_streak+1 if q=="overlay" else 0
        for field in FIELDS:
            o=frame["fields"].get(field,{});visible=eligible(frame) and o.get("visibility")=="visible"
            valid=visible and bool(o.get("candidates"))
            d=self.recent[field]
            while d and t-d[0][0]>HISTORY_MS:d.popleft()
            if not visible:
                continue
            old=self.last_valid.get(field);ms=self.misses.get(field,0);start=self.miss_start.get(field)
            if valid:
                x=[min(3.,(t-old)/1000) if old is not None else 0.,float(min(10,ms)),
                   min(3.,(t-start)/1000) if start is not None else 0.,
                   sum(z for _,z in d)/len(d) if d else 0.,float(sum(z for _,z in d)),
                   float(retained[field]),min(5.,(t-self.hard_since)/1000) if self.hard_since is not None else 0.,
                   float(min(10,self.overlay_streak)),float(self.previous_quality=="overlay")]
                for r in feats[field]:r["x"].extend(x)
                self.last_valid[field]=t;self.misses.pop(field,None);self.miss_start.pop(field,None);d.append((t,0))
            else:
                # No emitted features/candidates while sensor output missing.
                assert not feats[field]
                self.misses[field]=ms+1;self.miss_start.setdefault(field,t);d.append((t,1))
                if field in snapshots:
                    queue,seen,vis=snapshots[field]
                    while queue and t-queue[0][0]>HISTORY_MS:queue.popleft()
                    self.base.history[field]=queue;self.base.seen[field]=seen
                    if vis is not None:self.base.visible_since[field]=vis
        self.previous_quality=q
        return feats,reset
def stream_for(mode):
    return GapFeatureStream() if mode=="causal_gap_aware" else FeatureStream(mode)
class GapObserver:
    def __init__(self,model,policy):
        self.model=model;self.stream=stream_for(model["mode"])
        # Existing Observer's output contract/probability/tree scorer remains
        # unchanged. This instance receives features already validated by stream.
        compat=dict(model,mode="causal_rich") if model["mode"]=="causal_gap_aware" else model
        self.ob=Observer(compat,{f:policy[f]["threshold"] for f in FIELDS},{f:policy[f]["margin"] for f in FIELDS})
    def step(self,frame):
        features,reset=self.stream.transform(frame)
        result,_=self.ob.predict_features(frame,features,reset)
        if self.model["mode"]=="causal_gap_aware":
            for field,output in result.items():
                raw=frame["fields"].get(field,{})
                if eligible(frame) and raw.get("visibility")=="visible" and not raw.get("candidates"):
                    output["reason"]="visible_ocr_no_candidate"
                    output["gap_recovery"]={"value_carried":False,"missing_sensor":True}
                elif features[field]:
                    vals=features[field][0]["x"][-len(GAP_FEATURES):]
                    output["gap_recovery"]={"missing_sensor":False,"previous_visible_missing_frames":int(vals[1]),
                                             "short_history_retained":bool(vals[5]),"value_carried":False}
        return result,reset
    def predict_features(self,frame,features,reset):
        return self.ob.predict_features(frame,features,reset)
