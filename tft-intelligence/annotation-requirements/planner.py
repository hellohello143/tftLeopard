"""Bounded acquisition checklist over the ontology and caller-attested review metadata only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ONTOLOGY=HERE.parent/"workstreams/ontology/fields.json"
SOURCE_KINDS=("video","still","terminal_api","static_catalog")
CONDITIONS={"own_pov_confirmed","surface_visible","exact_native_layout","board_geometry_reviewed","slot_coverage_reviewed",
            "identity_and_geometry_reviewed","contiguous_context_reviewed","before_after_reviewed",
            "event_interval_reviewed","exact_terminal_receipt_reviewed","completed_game_link_reviewed"}
SCOPE={"set_id","game_version","queue","locale","hud_layout","dataset_class"}
TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
HASH=re.compile(r"[0-9a-f]{64}")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def token(x):return type(x)is str and TOKEN.fullmatch(x)is not None
def digest(x):return type(x)is str and HASH.fullmatch(x)is not None
def unique(x,check,lo,hi):
    return type(x)is list and lo<=len(x)<=hi and all(check(s) for s in x) and len(set(x))==len(x)
def parse_json(raw):
    def pairs(xs):
        d=dict(xs);require(len(d)==len(xs),"duplicate keys")
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))

def load(ontology_path=ONTOLOGY,pack_path=HERE/"packs.json"):
    raw=Path(ontology_path).read_bytes();require(len(raw)<=1_000_000,"ontology bound")
    ont=parse_json(raw);require(type(ont)is list and 1<=len(ont)<=1000,"ontology shape")
    by={r["field_id"]:r for r in ont};require(len(by)==len(ont),"duplicate ontology ID")
    spec=parse_json(Path(pack_path).read_bytes())
    require(type(spec)is dict and set(spec)=={"schema_version","ontology_sha256","fields"} and spec["schema_version"]==1
            and spec["ontology_sha256"]==hashlib.sha256(raw).hexdigest(),"ontology revision mismatch")
    rows=spec["fields"];require(type(rows)is list and 1<=len(rows)<=96,"spec bounds")
    curated={}
    for x in rows:
        require(type(x)is dict and set(x)=={"field_id","pack","source_kinds","required_conditions","collect","ontology_method","ontology_role","ontology_grain"},
                "spec shape")
        f=x["field_id"];require(f in by and f not in curated and token(x["pack"]),"invalid curated field")
        u=by[f]
        require(u["role"]!="forbidden" and u["method"]!="unavailable" and u["scope"]=="generic","forbidden or unsupported curated scope")
        require(all(x["ontology_"+k]==u[k] for k in ("method","role","grain")),"ontology field changed")
        require(unique(x["source_kinds"],lambda y:y in SOURCE_KINDS,1,4)
                and unique(x["required_conditions"],lambda y:y in CONDITIONS,1,12),"invalid source conditions")
        require((u["method"]=="api")== (x["source_kinds"]==["terminal_api"]),"terminal/visual method mismatch")
        require(type(x["collect"])is str and 1<=len(x["collect"])<=600,"invalid collection instruction")
        curated[f]=x
    return by,curated,spec["ontology_sha256"]

def scope_ok(x):
    return type(x)is dict and set(x)==SCOPE and x["dataset_class"] in ("real","synthetic") and all(token(x[k]) for k in SCOPE)
def review_metadata(x):
    if type(x)is not dict or set(x)!={"annotation_receipt_sha256","independent_human_review_declared","visible_known","explicit_unavailable","independent_groups"}:
        return False
    if not digest(x["annotation_receipt_sha256"]) or x["independent_human_review_declared"] is not True:return False
    a,b,g=(x[k] for k in ("visible_known","explicit_unavailable","independent_groups"))
    return all(type(n)is int and 0<=n<=100000 for n in (a,b,g)) and 1<=g<=a+b<=100000

def request_ok(q,ontology,curated):
    require(type(q)is dict and set(q)=={"scope","purpose","packs","fields","receipts"},"request shape")
    require(q["purpose"]=="offline_annotation_planning" and scope_ok(q["scope"]),"unsupported purpose or scope")
    require(unique(q["packs"],lambda k:token(k) and k in {r["pack"] for r in curated.values()},0,9)
            and unique(q["fields"],token,0,64) and (q["packs"] or q["fields"]),"select known acquisition packs or exact fields")
    selected=set(q["fields"])|{f for f,r in curated.items() if r["pack"] in q["packs"]}
    require(len(selected)<=96,"too many selected fields")
    require(type(q["receipts"])is list and len(q["receipts"])<=256,"receipt count bound")
    seen=set()
    for x in q["receipts"]:
        require(type(x)is dict and set(x)=={"field_id","scope","source_kind","source_sha256","stage","local_analysis_authorized_declared","conditions","review"},
                "receipt shape")
        require(token(x["field_id"]) and x["field_id"] in selected and scope_ok(x["scope"]) and x["source_kind"] in SOURCE_KINDS
                and digest(x["source_sha256"]) and type(x["local_analysis_authorized_declared"])is bool,"invalid receipt scope")
        require(unique(x["conditions"],lambda k:k in CONDITIONS,0,12),"invalid receipt conditions")
        require(x["stage"] in ("source_only","reviewed_metadata") and
                ((x["review"] is None) if x["stage"]=="source_only" else review_metadata(x["review"])),"invalid review receipt metadata")
        key=(x["field_id"],x["source_sha256"])
        require(key not in seen,"duplicate source/field receipt")
        seen.add(key)
    return selected

def scopes_match(target,actual,kind):
    # API/static declarations have no HUD surface. Exact patch/set/queue/class still mandatory.
    if kind in ("terminal_api","static_catalog"):
        return (all(target[k]==actual[k] for k in ("set_id","game_version","queue","dataset_class"))
                and actual["locale"]=="not_applicable" and actual["hud_layout"]=="not_applicable")
    return target==actual

def plan(q,ontology,curated,ontology_sha):
    selected=request_ok(q,ontology,curated)
    out=[]
    for f in sorted(selected):
        if f not in curated:
            state="unknown_field_id" if f not in ontology else ("intentionally_unobservable" if ontology[f]["role"]=="forbidden" or ontology[f]["method"]=="unavailable" else "not_curated_no_collection_recipe")
            out.append({"field_id":f,"readiness":state,"collect":None})
            continue
        recipe=curated[f]
        counts={k:0 for k in ("authorization_not_declared","scope_mismatch","source_kind_incompatible","source_only","reviewed_unavailable_only",
                              "review_metadata_missing_conditions","review_metadata_positive_conditions_met")}
        needed=set(recipe["required_conditions"]);missing=set()
        for x in q["receipts"]:
            if x["field_id"]!=f:continue
            if not x["local_analysis_authorized_declared"]:tag="authorization_not_declared"
            elif not scopes_match(q["scope"],x["scope"],x["source_kind"]):tag="scope_mismatch"
            elif x["source_kind"] not in recipe["source_kinds"]:tag="source_kind_incompatible"
            elif x["stage"]=="source_only":tag="source_only"
            elif x["review"]["visible_known"]==0:tag="reviewed_unavailable_only"
            elif not needed<=set(x["conditions"]):
                tag="review_metadata_missing_conditions";missing.update(needed-set(x["conditions"]))
            else:tag="review_metadata_positive_conditions_met"
            counts[tag]+=1
        if counts["review_metadata_positive_conditions_met"]:state="compatible_positive_review_metadata_attested"
        elif counts["review_metadata_missing_conditions"]:state="positive_review_metadata_conditions_missing"
        elif counts["reviewed_unavailable_only"]:state="review_metadata_unavailable_only"
        elif counts["source_only"]:state="compatible_source_declared_labels_missing"
        elif sum(counts.values()):state="no_compatible_authorized_source_metadata"
        else:state="no_source_metadata_declared"
        out.append({"field_id":f,"pack":recipe["pack"],"ontology_method":recipe["ontology_method"],"ontology_role":recipe["ontology_role"],
                    "source_kinds":recipe["source_kinds"],"required_conditions":recipe["required_conditions"],"readiness":state,
                    "receipt_metadata_counts":counts,"missing_positive_review_conditions":sorted(missing),
                    "collect":recipe["collect"]})
    return {"schema_version":1,"ontology_sha256":ontology_sha,"scope":q["scope"],"fields":out,
            "source_rows_read":0,"actual_evidence_validated":False,"rights_verified":False,
            "unique_games_or_training_coverage_estimated":False,"model_capability_verified":False}

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.parse_args()
    try:
        raw=sys.stdin.buffer.read(131073);require(len(raw)<=131072,"request exceeds bound")
        o,c,h=load();print(json.dumps(plan(parse_json(raw),o,c,h),indent=2))
    except (ValueError,TypeError,KeyError,OSError,RecursionError):a.exit(2,"invalid requirements scope or metadata; no partial result\n")
