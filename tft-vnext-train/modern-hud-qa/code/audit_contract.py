"""Independent, offline candidate benchmark validation. Never imports a model or source pixels."""
from __future__ import annotations
import argparse,collections,hashlib,json,math,re
from pathlib import Path

FIELDS=("phase.round_raw","lobby.level","economy.gold")
ARMS=("operational","diagnostic_all_fields")

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path): return json.loads(Path(path).read_text())
def ensure(condition,message):
    if not condition: raise ValueError(message)
def valid_sha(s): return isinstance(s,str) and re.fullmatch(r"[a-f0-9]{64}",s) is not None
def value_valid(f,v):
    if v is None:return True
    if f==FIELDS[0]:return type(v) is str and re.fullmatch(r"[1-9][0-9]?-[1-9][0-9]?",v) is not None
    return type(v) is int and (1<=v<=20 if f==FIELDS[1] else 0<=v<=999999)
def roi_valid(v,w,h):
    return isinstance(v,(list,tuple)) and len(v)==4 and all(type(x) is int for x in v) and 0<=v[0]<v[2]<=w and 0<=v[1]<v[3]<=h
def exact_equal(a,b):return type(a) is type(b) and a==b

def validate_and_score(split,reference,prediction,*,split_sha,model_sha,profile_sha,role=None):
    """Validate source identity/shape, strict typed fields, no promoted game state, and complete denominator."""
    d=prediction;ensure(valid_sha(model_sha) and valid_sha(profile_sha) and valid_sha(split_sha),"invalid pinned digest")
    ensure(d.get("source_split_sha256")==split_sha,"prediction bound to wrong source split")
    ensure(d.get("predictor_sha256")==model_sha and d.get("profile_sha256")==profile_sha,"prediction bound to wrong model/profile")
    ensure(d.get("raw_media_exported") is False,"unexpected raw media export flag")
    # Check before filtering. A repeated source across train and heldout
    # partitions would otherwise look unique to each individual evaluation.
    partitions = {}
    for row in split["rows"]:
        source = row["source_sha256"]
        ensure(valid_sha(source) and source not in partitions, "bad/duplicate source hash")
        partitions[source] = row.get("partition")
    rows = [r for r in split["rows"] if role is None or r["partition"] == role]
    indexed={}
    for r in rows:
        h = r["source_sha256"]
        wh=r.get("dimensions",[1280,720]);ensure(len(wh)==2 and all(type(i) is int and i>0 for i in wh),"invalid dimensions");indexed[h]=wh
    ensure(type(d.get("source_count")) is int and d["source_count"] == len(indexed) and indexed, "source count mismatch")
    refs={}
    for r in reference["rows"]:
        if role is not None and r["partition"]!=role:continue
        k=(r["source_sha256"],r["field"]);ensure(k[0] in indexed and k[1] in FIELDS and k not in refs,"bad/duplicate reference slot")
        if r.get("partition") is not None and partitions[k[0]] is not None:
            ensure(r["partition"] == partitions[k[0]], "reference partition mismatch")
        s=r["status"];v=r["reference_value"];ensure(isinstance(s,str) and s,"missing reference status")
        ensure(value_valid(k[1],v),"invalid reference value")
        ensure((s=="agreed_readable")==(v is not None),"reference availability contradiction")
        refs[k]=r
    ensure(set(refs)=={(h,f) for h in indexed for f in FIELDS},"reference denominator missing field")
    ensure(set(d["runs"])==set(ARMS),"missing or unexpected scoring arm")
    reports={}
    for arm in ARMS:
        a=d["runs"][arm];pred=a["predictions"];ensure(set(pred)==set(indexed),"missing/unexpected source prediction")
        expected_repeats=d["repeats"];ensure(type(expected_repeats) is int and expected_repeats>0,"invalid repeats")
        t = a["timing"]
        ensure(type(t["n"]) is int and t["n"] == len(indexed) * expected_repeats,
               "timing denominator mismatch")
        for metric in ("p50_ms","p95_nearest_rank_ms","max_ms"):
            v=t[metric];ensure(type(v) in (float,int) and math.isfinite(v) and v>=0,"invalid timing")
        ensure(t["p50_ms"]<=t["p95_nearest_rank_ms"]<=t["max_ms"],"impossible timing ordering")
        c=collections.Counter();by={f:collections.Counter() for f in FIELDS}
        for h,p in pred.items():
            ensure("game_state" in p and p["game_state"] is None,"promoted or missing game state")
            fs=p["fields"];ensure(set(fs)==set(FIELDS),"missing/unexpected fields")
            for f,q in fs.items():
                ensure("value" in q and "roi" in q,"missing candidate evidence")
                v=q["value"];ensure(value_valid(f,v),"invalid candidate type/grammar")
                if v is not None:
                    ensure(roi_valid(q["roi"],*indexed[h]),"positive candidate lacks valid source ROI")
                ensure(q.get("accepted_game_state") is None,"field promoted to game state")
                r=refs[h,f];s=r["status"]
                if s=="agreed_readable":
                    label="correct" if exact_equal(v,r["reference_value"]) else "abstain" if v is None else "wrong"
                    c["readable"]+=1;by[f]["readable"]+=1;c[label]+=1;by[f][label]+=1
                elif s=="agreed_hidden":
                    c["hidden"]+=1;by[f]["hidden"]+=1;c["hidden_false_accept"]+=int(v is not None);by[f]["hidden_false_accept"]+=int(v is not None)
                else:
                    c["excluded"]+=1;by[f]["excluded"]+=1
        ensure(c["correct"]+c["wrong"]+c["abstain"]==c["readable"],"visible scoring denominator mismatch")
        for k in ("readable","correct","wrong","abstain","hidden","hidden_false_accept","excluded"):c.setdefault(k,0)
        reports[arm]={"counts":dict(c),"by_field":{k:dict(v) for k,v in by.items()},"readable_exact_rate":c["correct"]/c["readable"] if c["readable"] else None,"accept_precision":c["correct"]/(c["correct"]+c["wrong"]+c["hidden_false_accept"]) if c["correct"]+c["wrong"]+c["hidden_false_accept"] else None,"warm_timing":t}
    return {"schema":"private-qa-aggregate/1","source_count":len(indexed),"reports":reports,"raw_media_exported":False,"promotion_allowed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("split","reference","prediction","out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--model-sha256",required=True);p.add_argument("--profile-sha256",required=True);p.add_argument("--role")
    a=p.parse_args()
    result=validate_and_score(read(a.split),read(a.reference),read(a.prediction),split_sha=digest(a.split),model_sha=a.model_sha256,profile_sha=a.profile_sha256,role=a.role)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
