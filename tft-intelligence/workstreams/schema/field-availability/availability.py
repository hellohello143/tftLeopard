"""Local research-only Atlas field availability; never reads fact values or source locators."""
import argparse
import contextlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import time

MODES=("observed","inferred","api_reported","annotated","derived")
STATUSES=("known","unknown","not_visible","not_applicable","redacted","ambiguous")
ACCESSES=("pov","retrospective")
KINDS=("vod","image","api","manual","catalog","fixture")
RIGHTS=("own","permission","licensed","metadata_only","unknown")
CLASSES=("real","synthetic")
SPLITS=("train","validation","test","unsplit")
VERSION="1.0.0"
COLS={
    "release_meta":{"key","value"},
    "patches":{"id","set_id","game_version","queue","locale"},
    "runs":{"id","config_sha256"},
    "games":{"id","patch_id","dataset_class","group_id"},
    "split_groups":{"id","partition"},
    "facts":{"id","game_id","run_id","field","mode","status","access"},
    "fact_evidence":{"fact_id","evidence_id"},
    "lineage":{"child_fact_id"},
    "evidence":{"id","source_id","game_id"},
    "sources":{"id","kind","rights","dataset_class"},
}
REQUEST={"release_payload_sha256","patch_id","set_id","game_version","queue","locale",
         "run_id","run_config_sha256","dataset_class","split","fields"}
TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
HASH=re.compile(r"[a-f0-9]{64}")
def validate(q):
    if type(q) is not dict or set(q)!=REQUEST:raise ValueError("invalid request shape")
    for k in REQUEST-{"fields","dataset_class","split","release_payload_sha256","run_config_sha256"}:
        if type(q[k]) is not str or not TOKEN.fullmatch(q[k]):raise ValueError("invalid scope token")
    for k in ("release_payload_sha256","run_config_sha256"):
        if type(q[k]) is not str or not HASH.fullmatch(q[k]):raise ValueError("invalid digest")
    if q["dataset_class"] not in CLASSES or q["split"] not in SPLITS:raise ValueError("invalid class or split")
    fs=q["fields"]
    if type(fs)is not list or not 1<=len(fs)<=16 or any(type(f)is not str or not TOKEN.fullmatch(f) for f in fs) or len(set(fs))!=len(fs):
        raise ValueError("fields must be 1..16 distinct exact tokens")
    return q

def authorizer(action,table,col,db,context):
    if action==sqlite3.SQLITE_SELECT:return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_READ and db=="main" and context in (None,"selected") and table in COLS and (col in COLS[table] or col==""):
        return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_FUNCTION and col=="count":return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_PRAGMA and db=="main" and context is None and (
            table=="table_list" and col is None or table=="table_xinfo" and col in COLS):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def exact(c,sql,params):
    return c.execute(sql,params).fetchone()==(1,)

# A match on a scope is not a claim that every game was processed by the run.
BASE="""FROM facts f JOIN games g ON g.id=f.game_id JOIN split_groups sp ON g.group_id=sp.id
 WHERE g.patch_id COLLATE BINARY=? AND g.dataset_class COLLATE BINARY=? AND sp.partition COLLATE BINARY=? AND f.run_id COLLATE BINARY=? AND f.field COLLATE BINARY=?"""
CTE="WITH selected AS (SELECT f.id,f.game_id,f.mode,f.status,f.access "+BASE+") "
def grouped(c,field,args):
    known={"observed":"known_observed","annotated":"known_annotated","api_reported":"known_api_reported",
           "inferred":"known_inferred_candidate","derived":"known_derived_not_observed"}
    unresolved={"unknown":"explicit_unknown","not_visible":"not_visible","not_applicable":"not_applicable",
                "redacted":"withheld_redacted","ambiguous":"ambiguous"}
    result={"field":field,"assertion_count":0,"mode_status_access_counts":[],"direct_source_counts":[],
            "disposition_counts":{k:0 for k in (*known.values(),*unresolved.values())}}
    counts=c.execute("SELECT f.mode,f.status,f.access,count(*) "+BASE+" GROUP BY f.mode,f.status,f.access ORDER BY f.mode,f.status,f.access",args)
    for mode,status,access,n in counts:
        if mode not in MODES or status not in STATUSES or access not in ACCESSES or not isinstance(n,int):
            raise ValueError("unexpected assertion metadata")
        result["assertion_count"]+=n
        result["disposition_counts"][known[mode] if status=="known" else unresolved[status]]+=n
        result["mode_status_access_counts"].append({"mode":mode,"status":status,"access":access,"assertions":n})
    result["availability"]="assertions_recorded" if result["assertion_count"] else "no_assertion_recorded"
    # Existence of same-game same-class direct evidence is reported independently from a lineage edge.
    # Cross-game or cross-class direct links are malformed and abort; do not quietly omit them.
    malformed=c.execute(CTE+"""SELECT count(*) FROM selected x JOIN fact_evidence fe ON x.id=fe.fact_id
      LEFT JOIN evidence e ON fe.evidence_id=e.id LEFT JOIN sources s ON s.id=e.source_id
      WHERE e.id IS NULL OR s.id IS NULL OR e.game_id IS NOT x.game_id OR s.dataset_class IS NOT ?""",
      (*args,args[1])).fetchone()[0]
    if malformed:raise ValueError("invalid direct evidence association")
    n_direct=c.execute(CTE+"""SELECT count(DISTINCT x.id) FROM selected x JOIN fact_evidence fe ON x.id=fe.fact_id""",args).fetchone()[0]
    n_lineage=c.execute(CTE+"""SELECT count(DISTINCT x.id) FROM selected x JOIN lineage l ON l.child_fact_id=x.id
      WHERE NOT EXISTS(SELECT 1 FROM fact_evidence fe WHERE fe.fact_id=x.id)""",args).fetchone()[0]
    result["evidence_link_counts"]={"has_direct_evidence":n_direct,"lineage_edge_only":n_lineage,
                                   "no_direct_evidence_or_lineage_edge":result["assertion_count"]-n_direct-n_lineage}
    links=c.execute(CTE+"""SELECT s.kind,s.rights,count(DISTINCT x.id) FROM selected x JOIN fact_evidence fe ON x.id=fe.fact_id
     JOIN evidence e ON fe.evidence_id=e.id JOIN sources s ON s.id=e.source_id GROUP BY s.kind,s.rights ORDER BY s.kind,s.rights""",args)
    for kind,rights,n in links:
        if kind not in KINDS or rights not in RIGHTS:raise ValueError("unexpected source metadata")
        result["direct_source_counts"].append({"source_kind":kind,"declared_rights":rights,"assertions_with_source":n})
    return result

class BudgetExceeded(ValueError): pass

def summary(db,request):
    q=validate(request)
    p=Path(db).resolve()
    if not p.is_file():raise ValueError("local database missing")
    with contextlib.closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=1)) as c:
        c.execute("PRAGMA trusted_schema=OFF")
        c.execute("PRAGMA query_only=ON")
        c.execute("BEGIN")
        c.set_authorizer(authorizer)
        budget=10000  # At most approximately 10M SQLite VM operations and a 3s progress deadline.
        deadline=time.monotonic()+3
        exhausted=False
        def step():
            nonlocal budget,exhausted
            budget-=1
            exhausted=budget<=0 or time.monotonic()>deadline
            return int(exhausted)
        c.set_progress_handler(step,1000)
        try:
            kinds={r[1]:r[2] for r in c.execute("PRAGMA main.table_list")}
            for t,cols in COLS.items():
                if kinds.get(t)!="table" or not cols<={r[1] for r in c.execute("PRAGMA main.table_xinfo("+t+")") if r[6]==0}:
                    raise ValueError("incompatible Atlas schema")
            if not exact(c,"SELECT count(*) FROM release_meta WHERE key COLLATE BINARY='schema_version' AND value COLLATE BINARY=?",(VERSION,)) or not exact(c,"SELECT count(*) FROM release_meta WHERE key COLLATE BINARY='payload_sha256' AND value COLLATE BINARY=?",(q["release_payload_sha256"],)):
                raise ValueError("release identity/schema mismatch")
            if not exact(c,"SELECT count(*) FROM patches WHERE id COLLATE BINARY=? AND set_id COLLATE BINARY=? AND game_version COLLATE BINARY=? AND queue COLLATE BINARY=? AND locale COLLATE BINARY=?",tuple(q[k] for k in ("patch_id","set_id","game_version","queue","locale"))):
                raise ValueError("exact patch scope mismatch")
            if not exact(c,"SELECT count(*) FROM runs WHERE id COLLATE BINARY=? AND config_sha256 COLLATE BINARY=?",(q["run_id"],q["run_config_sha256"])):
                raise ValueError("exact run identity/config mismatch")
            scope=(q["patch_id"],q["dataset_class"],q["split"])
            games=c.execute("SELECT count(*) FROM games g JOIN split_groups sp ON g.group_id=sp.id WHERE g.patch_id COLLATE BINARY=? AND g.dataset_class COLLATE BINARY=? AND sp.partition COLLATE BINARY=?",scope).fetchone()[0]
            fields=[grouped(c,f,(*scope,q["run_id"],f)) for f in q["fields"]]
        except sqlite3.Error as e:
            if exhausted:raise BudgetExceeded("inspection work budget exceeded; no partial output") from None
            raise ValueError("metadata query failed") from None
    return {"schema_version":1,"scope_matches_declared_metadata":True,"not_recomputed_release_payload_sha256":True,
            "dataset_class":q["dataset_class"],"split":q["split"],"games_in_patch_class_split":games,
            "fields":fields,"canonical_values_returned":0,"rights_verified":False,"decision_time_available":False}

def read_request(f):
    raw=f.read(8193)
    if len(raw)>8192:raise ValueError("request too large")
    def pairs(p):
        d=dict(p)
        if len(d)!=len(p):raise ValueError("duplicate key")
        return d
    return json.loads(raw,object_pairs_hook=pairs)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("database",type=Path)
    x=a.parse_args()
    try:print(json.dumps(summary(x.database,read_request(sys.stdin.buffer)),indent=2,allow_nan=False))
    except (ValueError,UnicodeError,RecursionError,OSError,sqlite3.Error):a.exit(2,"invalid or unavailable scoped metadata; no partial result\n")
