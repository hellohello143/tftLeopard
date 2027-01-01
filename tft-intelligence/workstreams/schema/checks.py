"""Referential, temporal, epistemic and split validation (stdlib)."""
import json, math, re, hashlib
from collections import defaultdict, deque
from contract import TABLES, REF, VERSION, ID, TEXT
SQLITE_INTEGER_MAX=(1<<63)-1
SQLITE_INTEGER_MIN=-(1<<63)
class Invalid(ValueError): pass
def require(ok,msg):
    if not ok:raise Invalid(msg)
def scalar(x,s,p):
    if "anyOf" in s:
        if x is None:return
        return scalar(x,s["anyOf"][0],p)
    t=s.get("type")
    if t=="string":
        require(type(x) is str and len(x)>=s.get("minLength",0),p+": expected string")
        if "enum" in s:require(x in s["enum"],p+": invalid enum")
        if "pattern" in s:require(re.fullmatch(s["pattern"],x) is not None,p+": invalid pattern")
    elif t in ("integer","number"):
        require(type(x) is int if t=="integer" else type(x) in {int,float},p+": invalid number")
        if t=="integer":require(SQLITE_INTEGER_MIN<=x<=SQLITE_INTEGER_MAX,p+": outside SQLite INTEGER range")
        elif type(x) is float:require(math.isfinite(x),p+": invalid number")
        require(x>=s.get("minimum",-math.inf) and x<=s.get("maximum",math.inf),p+": range")
    elif t=="array":
        require(type(x) is list and s.get("minItems",0)<=len(x)<=s.get("maxItems",math.inf),p+": invalid array")
        for i,y in enumerate(x):scalar(y,s["items"],p+f"[{i}]")
    elif t=="boolean":require(type(x) is bool,p+": invalid bool")

def validate(d):
    require(type(d) is dict and set(d)==set(TABLES)|{"schema_version","release_id","description"},"unexpected/missing release keys")
    require(d["schema_version"]==VERSION,"unsupported schema_version");scalar(d["release_id"],ID,"release_id");scalar(d["description"],TEXT,"description")
    tab={}
    for t,fields in TABLES.items():
        require(type(d[t]) is list,t+": expected array");tab[t]={}
        for i,r in enumerate(d[t]):
            p=f"{t}[{i}]";require(type(r) is dict and set(r)==set(fields),p+": missing or extra columns")
            for k,s in fields.items(): scalar(r[k],s,p+"."+k)
            if t=="facts":
                try:json.dumps(r["value"],allow_nan=False)
                except (ValueError,TypeError,RecursionError) as exc:raise Invalid(p+".value: expected finite JSON") from exc
            require(r["id"] not in tab[t],p+": duplicate ID");tab[t][r["id"]]=r
    for t,refs in REF.items():
        for r in d[t]:
            for k,ot in refs.items():
                v=r[k]
                if v is None:continue
                require(v in tab[ot],f"{t}:{r['id']}.{k}: broken reference")
                other=tab[ot][v]
                if "game_id" in r and "game_id" in other:require(r["game_id"]==other["game_id"],f"{t}:{r['id']}.{k}: cross-game")
    def unique(t,cols):
        keys={tuple(r[c] for c in cols) for r in d[t]}
        require(len(keys)==len(d[t]),t+": duplicate "+"/".join(cols))
    for t,cols in {"participants":["game_id","seat"],"rounds":["game_id","stage","round"],"fact_evidence":["fact_id","evidence_id"],"event_evidence":["event_id","evidence_id"],"lineage":["parent_fact_id","child_fact_id"],"event_inputs":["event_id","fact_id"]}.items():unique(t,cols)
    group_for=defaultdict(set)
    for g in d["games"]:group_for["canonical:"+g["canonical_key"]].add(g["group_id"])
    for e in d["equivalences"]:
        l=tab["games"][e["left_game_id"]];r=tab["games"][e["right_game_id"]]
        require(l["id"]!=r["id"] and l["group_id"]==r["group_id"],"linked games must share leakage group")
    for r in d["rounds"]:require(r["start_ms"]<r["end_ms"],"invalid round interval")
    for s in d["segments"]:
        require(s["src_start_ms"]<s["src_end_ms"] and s["game_start_ms"]<s["game_end_ms"],"invalid timeline segment")
        if s["view"]=="player":
            require(s["pov_id"] is not None,"player view without POV")
            require(tab["participants"][s["pov_id"]]["role"]=="player","player view requires player POV")
    for r in [*d["segments"],*d["evidence"]]:
        g=tab["games"][r["game_id"]];s=tab["sources"][r["source_id"]]
        require(g["dataset_class"]==s["dataset_class"],"synthetic/real source mixed")
        group_for["sha:"+s["sha256"]].add(g["group_id"])
    require(all(len(v)==1 for v in group_for.values()),"duplicate source or canonical match placed across split groups")
    for e in d["evidence"]:
        a,b=e["src_start_ms"],e["src_end_ms"]
        require((a is None)==(b is None) and (a is None or a<=b),"invalid evidence interval")
        bb=e["bbox"]
        if bb is not None:require(bb[0]<bb[2] and bb[1]<bb[3],"invalid bbox; use normalized xyxy")
        if e["segment_id"] is not None:
            s=tab["segments"][e["segment_id"]]
            require(s["source_id"]==e["source_id"] and a is not None and s["src_start_ms"]<=a<=b<=s["src_end_ms"] and a<s["src_end_ms"],"evidence outside source segment")
        src=tab["sources"][e["source_id"]]
        if src["rights"] in {"unknown","metadata_only"}:require(src["kind"] in {"catalog","manual"} and bb is None and a is None,"unlicensed content as observation source")
    links=defaultdict(list)
    for t,main,f in [("fact_evidence","facts","fact_id"),("event_evidence","events","event_id")]:
        for l in d[t]:
            r=tab[main][l[f]];e=tab["evidence"][l["evidence_id"]]
            require(r["game_id"]==e["game_id"],"cross-game evidence");links[(main,r["id"])].append(e)
    inputs=defaultdict(list);adj=defaultdict(list); indegree={i:0 for i in tab["facts"]}
    def parents(p,c):
        require(p["game_id"]==c["game_id"],"cross-game derivation")
        if c["access"]=="pov":
            require(p["access"]=="pov" and p["pov_id"]==c["pov_id"] and p["available_ms"] is not None and c["available_ms"] is not None and p["available_ms"]<=c["available_ms"],"future, hidden or alternate-POV dependency")
    for l in d["lineage"]:
        p=tab["facts"][l["parent_fact_id"]];c=tab["facts"][l["child_fact_id"]];parents(p,c)
        inputs["facts",c["id"]].append(p["id"]);adj[p["id"]].append(c["id"]);indegree[c["id"]]+=1
    for l in d["event_inputs"]:
        p=tab["facts"][l["fact_id"]];c=tab["events"][l["event_id"]];parents(p,c);inputs["events",c["id"]].append(p["id"])
    q=deque(i for i,n in indegree.items() if n==0);count=0
    while q:
        i=q.popleft();count+=1
        for j in adj[i]:
            indegree[j]-=1
            if indegree[j]==0:q.append(j)
    require(count==len(indegree),"cycle in fact derivation")
    for l in d["relations"]:
        p=tab["facts"][l["left_fact_id"]];c=tab["facts"][l["right_fact_id"]]
        require(p["id"]!=c["id"] and (p["game_id"],p["subject_id"],p["field"])==(c["game_id"],c["subject_id"],c["field"]),"incomparable facts linked")
        require((p["start_ms"] is None and c["start_ms"] is None) or (None not in (p["start_ms"],p["end_ms"],c["start_ms"],c["end_ms"]) and p["start_ms"]<c["end_ms"] and c["start_ms"]<p["end_ms"]),"relation between disjoint time windows")
    for main in ("facts","events"):
        for r in d[main]:
            evidence=links[main,r["id"]];deps=inputs[main,r["id"]]
            require(evidence or deps,f"{main}:{r['id']}: no traceable evidence")
            if r["mode"]=="derived":require(deps,"derived claim needs explicit parent(s)")
            if main=="facts":
                lo,hi=r["start_ms"],r["end_ms"]
                require(((lo is None and hi is None) or (lo is not None and hi is not None and lo<hi)) and ((r["status"]=="known")==(r["value"] is not None)),"bad fact validity/value")
                if r["status"]!="known":require(r["note"] is not None,"unavailable fact needs reason")
            else:
                lo,hi=r["earliest_ms"],r["latest_ms"];require((lo is None and hi is None) or (lo is not None and hi is not None and lo<=hi),"reversed event")
                if r["item_id"] is not None:require(tab["entities"][r["item_id"]]["kind"]=="item","event item_id not an item")
            if r["round_id"] is not None:
                rd=tab["rounds"][r["round_id"]]
                require(lo is not None and hi is not None and rd["start_ms"]<=lo<rd["end_ms"] and hi<=rd["end_ms"] and (main=="facts" or hi<rd["end_ms"]),"outside declared round")
            if r["access"]=="pov":
                av=r["available_ms"]
                require(lo is not None and hi is not None and av is not None and r["pov_id"] is not None and av>=(lo if main=="facts" else hi) and r["mode"]!="api_reported","invalid POV/availability or postgame API leaked")
                require(tab["participants"][r["pov_id"]]["role"]=="player","decision claim requires player POV")
                for e in evidence:
                    s=tab["segments"].get(e["segment_id"])
                    require(s is not None and s["pov_id"]==r["pov_id"] and s["view"]=="player" and s["alignment"]=="confirmed","unconfirmed/non-POV source in decision feed")
                    # Integer cross multiplication avoids rounding leakage.
                    require((av-s["game_start_ms"])*(s["src_end_ms"]-s["src_start_ms"]) >= (e["src_end_ms"]-s["src_start_ms"])*(s["game_end_ms"]-s["game_start_ms"]),"future evidence in decision feed")
            if r["mode"]=="api_reported":
                require(evidence and all(tab["sources"][e["source_id"]]["kind"]=="api" for e in evidence),"API claim lacks API evidence")
    return {t:len(v) for t,v in tab.items()}
def parse(path):
    def no_pairs(pairs):
        out={}
        for k,v in pairs:require(k not in out,"duplicate JSON key "+k);out[k]=v
        return out
    def no_constant(x):raise Invalid("nonfinite "+x)
    with open(path,encoding="utf8") as f:return json.load(f,object_pairs_hook=no_pairs,parse_constant=no_constant)

