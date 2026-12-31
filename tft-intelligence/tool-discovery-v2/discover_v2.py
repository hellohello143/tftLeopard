"""Read-only metadata discovery. Never imports indexed tools, opens data or executes templates."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent.parent
BASE_REGISTRY = "tft-intelligence/tool-discovery/registry.json"
BASE_CHECKER = "tft-intelligence/tool-discovery/discover.py"
VERSION = 2
FIELDS = {
    "task": ("discover_reference","validate_evidence","query_terminal","prepare_review","prepare_annotation","evaluate_hud","verify_source_release","evaluate_association","evaluate_body_geometry"),
    "status": ("supported","pending_dependency","draft_workflow","experimental_opt_in","rejected_experiment","diagnostic_only"),
    "permission": ("local_reference_review","authorized_local_database","authorized_local_corpus","exact_active_analysis_grant","human_reviewed_local_evidence","authorized_local_media","trusted_source_checkout","independently_reviewed_local_cohort","authorized_local_media_and_terminal_receipt","local_generated_engineering"),
    "access": ("read_local","write_local_private"),
    "evidence": ("reference_catalog","mixed_source_schema","historical_terminal_variants","generated_software_tests","retained_diagnostic_stills","generated_diagnostic_experiment","source_pin_and_generated_tests"),
}
PATH_ROOTS = ("tft-intelligence","tft-vision-next","tft-vnext-train","tft-public-footage")
MAX_SOURCE_BYTES = 2*1024*1024

def valid_path(path):
    return (type(path) is str and len(path)<=200 and re.fullmatch(r"[a-zA-Z0-9_./-]+",path)
            and path.split("/")[0] in PATH_ROOTS and
            all(x and not x.startswith(".") for x in path.split("/")) and
            PurePosixPath(path).suffix in (".py",".json",".md",".html",".js",".css") and
            not set(path.split("/")) & {"private","example","data","__pycache__"})

def token(s):
    return type(s) is str and re.fullmatch(r"[a-z][a-z0-9_-]{0,79}",s) is not None

def distinct_strings(x, check, minimum=1):
    return (type(x) is list and minimum<=len(x)<=32 and all(check(y) for y in x) and len(set(x))==len(x))

def hexstr(v,n):
    return type(v) is str and re.fullmatch(r"[0-9a-f]{"+str(n)+"}",v) is not None

def validate(doc):
    def require(condition):
        if not condition: raise ValueError("invalid curated tool registry")
    require(type(doc) is dict and set(doc)=={"schema_version","baseline_commit","pins","tools"})
    require(type(doc["schema_version"]) is int and doc["schema_version"]==VERSION and hexstr(doc["baseline_commit"],40))
    p=doc["pins"]; ts=doc["tools"]
    require(type(p) is dict and 1<=len(p)<=128 and type(ts) is list and 1<=len(ts)<=64)
    for path, pin in p.items():
        require(valid_path(path) and type(pin) is dict and set(pin)=={"git_blob_sha1","sha256","bytes","provenance"})
        require(hexstr(pin["git_blob_sha1"],40) and hexstr(pin["sha256"],64) and type(pin["bytes"]) is int and 0<pin["bytes"]<=MAX_SOURCE_BYTES)
        require(pin["provenance"] in ("published_baseline","pending_dependency"))
    ids=set()
    refs=set()
    for t in ts:
        require(type(t) is dict and set(t)==set(FIELDS)|{"id","required_inputs","source_files","limitations","read_only_argv_template","depends_on"})
        require(token(t["id"]) and t["id"] not in ids)
        ids.add(t["id"])
        require(all(t[f] in opts for f,opts in FIELDS.items()))
        require(distinct_strings(t["required_inputs"],token) and distinct_strings(t["source_files"],lambda x: type(x) is str and x in p))
        require(distinct_strings(t["depends_on"],lambda x: token(x) and x!=t["id"],minimum=0))
        require(type(t["limitations"]) is str and 1<=len(t["limitations"])<=1000)
        refs.update(t["source_files"])
        a=t["read_only_argv_template"]
        if a is not None:
            require(t["access"]=="read_local" and t["status"]!="rejected_experiment")
            require(type(a) is list and 3<=len(a)<=16 and a[0]=="python" and a[1] in t["source_files"] and a[1].endswith(".py"))
            for x in a[2:]:
                require(type(x) is str and len(x)<=100 and (token(x) or x in ("--db","--root") or
                    x.startswith("{") and x.endswith("}") and x[1:-1] in t["required_inputs"]))
    require(refs|{BASE_REGISTRY,BASE_CHECKER}==p.keys() and all(set(t["depends_on"])<=ids for t in ts))
    deps={t["id"]:t["depends_on"] for t in ts}
    visited=set()
    def cycle(k,ancestors):
        require(k not in ancestors)
        if k in visited:return
        for d in deps[k]:cycle(d,ancestors|{k})
        visited.add(k)
    for k in ids:cycle(k,set())
    return doc

def parse_json(raw):
    def pairs(p):
        d=dict(p)
        if len(d)!=len(p):raise ValueError("duplicate key")
        return d
    return json.loads(raw,object_pairs_hook=pairs)

def load(root=DEFAULT_ROOT):
    root=Path(root).resolve()
    with (HERE/"extension.json").open("rb") as f:
        raw=f.read(200001)
    if len(raw)>200000:raise ValueError("registry exceeds max size")
    d=parse_json(raw)
    if type(d)is not dict or set(d)!={"schema_version","baseline_commit","base_registry","base_checker","pins","tools"}:
        raise ValueError("invalid extension schema")
    if d["base_registry"]!=BASE_REGISTRY or d["base_checker"]!=BASE_CHECKER or d["schema_version"]!=VERSION:
        raise ValueError("invalid base registry linkage")
    if not isinstance(d["pins"],dict):raise ValueError("invalid extension pins")
    for path in (BASE_REGISTRY,BASE_CHECKER):
        if path not in d["pins"] or verify_one(root,path,d["pins"][path])!="match":
            raise ValueError("base source pin mismatch")
    with (root/BASE_REGISTRY).open("rb") as f:b=f.read(200001)
    if len(b)>200000 or hashlib.sha256(b).hexdigest()!=d["pins"][BASE_REGISTRY]["sha256"]:
        raise ValueError("base registry changed")
    base=parse_json(b)
    if type(base)is not dict or base.get("schema_version")!=1 or type(base.get("pins"))is not dict or type(base.get("tools"))is not list:
        raise ValueError("invalid base registry")
    # Revalidate every prior pin's exact digest/length under the newer separately checked baseline.
    # Only provenance may change when a formerly pending tool is confirmed published.
    for path,old in base["pins"].items():
        new=d["pins"].get(path)
        if new is None or any(old[k]!=new.get(k) for k in ("bytes","sha256","git_blob_sha1")):
            raise ValueError("base pin changed")
    combined=[]
    for t in base["tools"]:
        row=dict(t)
        if row["id"]=="terminal-preflight":
            if all(d["pins"][path]["provenance"]=="published_baseline" for path in row["source_files"]):
                row["status"]="supported"
                row["limitations"]="Metadata-only feasibility; never runs terminal query or grants rights. Patch/build/revision distinct. Prior pending dependency confirmed in the pinned baseline."
        combined.append(row)
    return validate({"schema_version":VERSION,"baseline_commit":d["baseline_commit"],"pins":d["pins"],"tools":combined+d["tools"]})

def verify_one(root,path,pin):
    source=root/path
    try:
        if any((root.joinpath(*PurePosixPath(path).parts[:i])).is_symlink()
               for i in range(1,len(PurePosixPath(path).parts)+1)):
            return "symlink_rejected"
        if not source.is_file():return "missing"
        if source.stat().st_size!=pin["bytes"]:return "mismatch"
        with source.open("rb") as f:b=f.read(pin["bytes"]+1)
        git=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
        return "match" if len(b)==pin["bytes"] and hashlib.sha256(b).hexdigest()==pin["sha256"] and git==pin["git_blob_sha1"] else "mismatch"
    except OSError:return "unavailable"

def discover(root,doc,filters=None,*,include_rejected=False,verify=False):
    root=Path(root).resolve()
    filters=filters or {}
    if filters.keys()- (FIELDS.keys()|{"id"}) or any(k!="id" and v not in FIELDS[k] for k,v in filters.items()):
        raise ValueError("invalid filter")
    byid={t["id"]:t for t in doc["tools"]}
    checked={}
    closure_cache={}
    def closure(t):
        key=t["id"]
        if key not in closure_cache:
            paths=set(t["source_files"])
            for dep in t["depends_on"]:paths.update(closure(byid[dep]))
            closure_cache[key]=paths
        return closure_cache[key]
    out=[]
    for t in doc["tools"]:
        if not include_rejected and t["status"]=="rejected_experiment":continue
        if any(t[k]!=v for k,v in filters.items()):continue
        paths=sorted(closure(t))
        r=dict(t)
        if verify:
            for p in paths:
                if p not in checked:checked[p]=verify_one(root,p,doc["pins"][p])
            r["indexed_source_pin_status"]={p:checked[p] for p in paths}
            if any(checked[p]!="match" for p in paths):
                # Stale source or missing dependent tool means no recommended command.
                r["read_only_argv_template"]=None
        else:
            r["indexed_source_pin_status"]=None
            r["read_only_argv_template"]=None
        r["pending_release_dependency"]=any(doc["pins"][p]["provenance"]=="pending_dependency" for p in paths)
        out.append(r)
    return {"schema_version":VERSION,"baseline_commit":doc["baseline_commit"],"verified_pins":verify,
            "source_read_count":len(checked),"base_registry_source_pin_checks":2,"tools":out}

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--root",type=Path,default=DEFAULT_ROOT)
    for field,values in FIELDS.items():a.add_argument("--"+field,choices=values)
    a.add_argument("--id");a.add_argument("--verify",action="store_true");a.add_argument("--include-rejected",action="store_true")
    q=a.parse_args()
    z={k:getattr(q,k) for k in (*FIELDS,"id") if getattr(q,k) is not None}
    try:
        print(json.dumps(discover(q.root,load(q.root),z,include_rejected=q.include_rejected,verify=q.verify),indent=2))
    except (ValueError,OSError,KeyError,TypeError,RecursionError):a.exit(2,"invalid or unreadable curated registry\n")
