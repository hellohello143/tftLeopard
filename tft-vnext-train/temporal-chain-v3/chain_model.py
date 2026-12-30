"""Causal current-candidate chain verifier features, not normative facts."""
from __future__ import annotations
import sys,math,copy
from collections import deque
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"temporal-filter"));sys.path.insert(0,str(ROOT/"temporal-gap-v2"))
from gap_model import GapFeatureStream,BASE_FEATURES,TIME_FEATURES,RICH_FEATURES,GAP_FEATURES
from train_gap import batch_probability
from temporal import probability,frame_key,eligible,EventProposer
from simulate import FIELDS

CHAIN_FEATURES=("base_probability","base_margin","base_rank","same_prob_weight","competing_top_weight","same_top_weight",
                "same_top_count","same_candidate_count","same_top_streak","age_last_same_ms_scaled","age_last_independent_ms_scaled",
                "prior_top_flip_fraction","distinct_prior_packets","duplicate_packet","contiguous_visible_support",
                "candidate_in_last_two","prior_best_same_probability","candidate_same_latest_top")
HIST=2500;DECAY=900
class ChainStream:
    def __init__(self):
        self.history={f:deque() for f in FIELDS};self.contig={f:deque() for f in FIELDS};self.seen={f:set() for f in FIELDS}
        self.key=None;self.pts=None;self.last_valid={}
    def transform(self,frame,ranked,reset=False):
        t=frame["pts"];key=frame_key(frame)
        hard=reset or key!=self.key or frame.get("cut") or self.pts is not None and t-self.pts>1500 or not eligible(frame)
        if hard:
            for d in self.history.values():d.clear()
            for d in self.contig.values():d.clear()
            for d in self.seen.values():d.clear()
            self.last_valid.clear()
        self.key=key;self.pts=t;out={}
        for f in FIELDS:
            rows=ranked[f];raw=frame["fields"].get(f,{});vis=eligible(frame) and raw.get("visibility")=="visible"
            hist=self.history[f];cont=self.contig[f];seen=self.seen[f]
            if not vis:
                hist.clear();cont.clear();seen.clear();self.last_valid.pop(f,None);out[f]=[];continue
            if not rows:
                cont.clear() # visible outage breaks multi-frame confirmation, even short
                if t-self.last_valid.get(f,-99999)>1200:hist.clear();seen.clear()
                out[f]=[];continue
            if t-self.last_valid.get(f,t)>1200:hist.clear();seen.clear();cont.clear()
            while hist and t-hist[0]["pts"]>HIST:hist.popleft()
            while cont and t-cont[0]["pts"]>HIST:cont.popleft()
            h=rows[0][1]["ref"]["signal_sha256"];duplicate=h in seen
            candidates=[];top=rows[0][1]["candidate"]
            past=[p for p in hist if p["hash"]!=h];weighted=[(math.exp(-(t-p["pts"])/DECAY),p) for p in past]
            latest=past[-1] if past else None
            for rank,(p,r) in enumerate(rows):
                v=r["candidate"];other=max((q for j,(q,rr) in enumerate(rows) if j!=rank),default=0.)
                same=sum(w*next((q for value,q in p0["scores"] if value==v),0.) for w,p0 in weighted)
                conflict=sum(w*p0["scores"][0][1] for w,p0 in weighted if p0["top"]!=v)
                same_top=sum(w for w,p0 in weighted if p0["top"]==v)
                sc=sum(p0["top"]==v for p0 in past);anyc=sum(any(a==v for a,q in p0["scores"]) for p0 in past)
                streak=0
                for p0 in reversed(past):
                    if p0["top"]!=v:break
                    streak+=1
                same_pts=[p0["pts"] for p0 in past if any(a==v for a,q in p0["scores"])]
                top_seq=[p0["top"] for p0 in past];flip=sum(a!=b for a,b in zip(top_seq,top_seq[1:]))/max(1,len(top_seq)-1)
                # For multi-frame current item confirmation, previous packets must
                # be independently identified, contiguous and support this value
                # as their base top with minimal confidence/margin. Missing
                # candidate frames break this chain; no previous state is inserted.
                support={p0["hash"] for p0 in cont if p0["top"]==v and p0["scores"][0][1]>=.45 and p0["margin"]>=.03}
                # The current candidate contributes one packet regardless of its
                # rank; current score/margin has its own stronger policy gate.
                support.add(h)
                x=list(r["x"])+[p,p-other,float(rank),same,conflict,same_top,float(sc),float(anyc),float(streak),
                    min(3.,(t-max(same_pts))/1000) if same_pts else 3.,
                    min(3.,(t-latest["pts"])/1000) if latest else 3.,flip,float(len(past)),float(duplicate),
                    float(len(support)),float(any(any(a==v for a,q in p0["scores"]) for p0 in past[-2:])),
                    max((q for p0 in past for a,q in p0["scores"] if a==v),default=0.),float(bool(latest) and latest["top"]==v)]
                # Preserve historical evidence used by chain features.
                parents={(z["pts"],z["signal_sha256"]):z for z in r["parents"]}
                for p0 in past:
                    z=p0["ref"];parents[(z["pts"],z["signal_sha256"])]=z
                for p0 in cont:
                    if p0["hash"] in support:
                        z=p0["ref"];parents[(z["pts"],z["signal_sha256"])]=z
                candidates.append(dict(r,x=x,parents=list(parents.values()),chain_support_count=len(support),chain_support_hashes=sorted(support),base_probability=p))
            out[f]=candidates
            packet={"pts":t,"hash":h,"scores":[(r["candidate"],float(q)) for q,r in rows],"top":top,
                    "margin":rows[0][0]-(rows[1][0] if len(rows)>1 else 0.),"ref":rows[0][1]["ref"]}
            if not duplicate:
                hist.append(packet);seen.add(h)
            # After a visible gap, a repeated old packet may be the first current
            # support, but cannot count twice in the contiguous chain.
            if not any(p["hash"]==h for p in cont):cont.append(packet)
            self.last_valid[f]=t
        return out,hard

def chain_episode(e,base_model):
    """Base scoring is row-wise; all gap features are built prefix-only first.
    The chain then consumes that current score stream in source order."""
    gap=GapFeatureStream();raw=[];flat=[];ranges=[]
    for fr,g in zip(e["frames"],e.get("gold",[None]*len(e["frames"]))):
        fs,reset=gap.transform(fr);loc={}
        for f,rows in fs.items():
            loc[f]=(len(flat),len(rows));flat.extend(rows)
        raw.append((fr,g,fs,reset));ranges.append(loc)
    vals=batch_probability(base_model,[r["x"] for r in flat]);chain=ChainStream();results=[]
    for (fr,g,base,reset),loc in zip(raw,ranges):
        ranked={f:sorted(((float(vals[j]),flat[j]) for j in range(i,i+n)),key=lambda z:(-z[0],z[1]["rank"])) for f,(i,n) in loc.items()}
        c,r=chain.transform(fr,ranked,reset);results.append((fr,g,base,ranked,c,r))
    return results
def rank_chain(rows,model):
    flat=[];ranges=[]
    for fr,g,base,ranked,chain,reset in rows:
        d={}
        for f,rr in chain.items():d[f]=(len(flat),len(rr));flat.extend(rr)
        ranges.append(d)
    probs=batch_probability(model,[r["x"] for r in flat]);out=[]
    for d in ranges:
        out.append({f:sorted(((float(probs[j]),flat[j]) for j in range(i,i+n)),key=lambda z:(-z[0],z[1]["rank"])) for f,(i,n) in d.items()})
    return out
def predict(frame,ranked,policy,item_confirmation=True):
    out={}
    for f,rows in ranked.items():
        if not rows:
            vis=frame["fields"].get(f,{}).get("visibility")
            out[f]={"status":"abstain","reason":"visible_ocr_no_candidate" if eligible(frame) and vis=="visible" else "ineligible_view_or_missing","value":None,"score":None,"evidence":[]};continue
        s,r=rows[0];margin=s-(rows[1][0] if len(rows)>1 else 0.)
        chain_ok=not item_confirmation or f!="item" or r.get("chain_support_count",0)>=2
        accepted=chain_ok and s>=policy[f]["threshold"] and margin>=policy[f]["margin"]
        reason=None if accepted else "insufficient_current_visible_item_chain" if not chain_ok else "confidence_or_margin"
        out[f]={"status":"candidate" if accepted else "abstain","reason":reason,"value":r["candidate"] if accepted else None,
                "score":round(s,8),"current_evidence":r["ref"] if accepted else None,"evidence":r["parents"] if accepted else [],
                "context_ref":r.get("context_ref") if accepted else None,"auxiliary_cue_evidence":r.get("auxiliary_cue_evidence",[]) if accepted else [],
                "availability_pts":frame["pts"] if accepted else None,"scope":"causal_synthetic_candidate","runner_margin":round(margin,8),
                "chain_support_count":r.get("chain_support_count",0),"chain_support_hashes":r.get("chain_support_hashes",[]),
                "value_carried":False,"state_confirmed":False}
    return out

class ChainEventProposer:
    """Permissive candidate input, same existing hard boundary and two-observation
    rule. Output remains interval hypothesis only. Chain metadata uses source
    pointers of already-seen boundary observations."""
    def __init__(self):
        self.base=EventProposer(max_bracket_ms=1800);self.meta={}
    def step(self,frame,o,reset):
        if reset:self.meta.clear()
        t=frame["pts"]
        self.meta={k:v for k,v in self.meta.items() if t-k[1]<=5000}
        for f,a in o.items():
            if a["status"]=="candidate":
                r=a["current_evidence"];self.meta[(f,r["pts"],r["signal_sha256"])]=a.get("chain_support_count",1)
        events=self.base.step(frame,o,reset)
        for e in events:
            e["boundary_chain_support"]=[self.meta.get((e["field"],r["pts"],r["signal_sha256"]),1) for r in e["boundary_evidence"]]
            e["event_confirmed"]=False
        return events
