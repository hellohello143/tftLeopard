"""Terminal-to-static compatibility feasibility only. No terminal/entity values or joins."""
import argparse
import contextlib
import json
from pathlib import Path
import re
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
STOCKPILE=HERE.parent
sys.path.insert(0,str(STOCKPILE/"agent-preflight"))
from preflight import metadata, CORPORA

TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
VERSION=re.compile(r"[0-9]+(?:\.[0-9]+){1,4}[A-Za-z]?")
CDN=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
HASH=re.compile(r"[a-f0-9]{64}")
KINDS=("champion","trait","item","augments")
SOURCE_VERSION_KIND={"ranked2020":"unavailable","ranked2022":"filename_build","set4_2021":"source_reported_patch","set65_2022":"unavailable"}
NAMESPACES=("ranked2020_raw_dictionary_key","ranked2022_unit_dictionary_key","ranked2022_trait_dictionary_key",
            "set4_raw_array_or_alias","set65_raw_array_or_alias","numeric_item_id","raw_augment_id","unknown")
ADAPTERS={("ranked2022","champion","ranked2022_unit_dictionary_key"),
          ("ranked2022","trait","ranked2022_trait_dictionary_key")}
CATALOG_NAMESPACES=("exact_source_key","exact_provider_id")
ALLOWED={"version_catalog":{"version","list_sha256"},"sources":{"version","kind","url","sha256","bytes","provider_version","status","n_rows"}}
REQUEST={"corpus","publisher_revision","source_version","set_id","queue","locale","catalog_version","catalog_kind","source_namespace","namespace_prefix","bridge"}
BRIDGE={"review_receipt_sha256","independent_review_declared","completed_game_scope_declared",
        "source_archive_sha256","publisher_revision","source_version","verified_game_build_declared",
        "set_id","queue","locale","catalog_version","catalog_kind","snapshot_sha256","source_namespace","catalog_namespace",
        "exact_key_mapping_declared","set_queue_membership_review_declared","namespace_prefix","no_ambiguous_or_placeholder_keys_declared"}

def require(ok,msg):
    if not ok:raise ValueError(msg)
def token(x):return type(x)is str and TOKEN.fullmatch(x)is not None
def known_scope_token(x):
    return token(x) and x.lower() not in {"unknown","none","null","placeholder","unverified","not_applicable","na","n_a","all","any","0"}
def prefix_valid(namespace,prefix):
    if namespace=="ranked2022_unit_dictionary_key":
        return type(prefix)is str and re.fullmatch(r"TFT[1-9][0-9]?_",prefix) is not None
    if namespace=="ranked2022_trait_dictionary_key":
        return type(prefix)is str and re.fullmatch(r"Set[1-9][0-9]?_",prefix) is not None
    return prefix is None
def digest(x):return type(x)is str and HASH.fullmatch(x)is not None
def source_version(x):
    return (type(x)is dict and set(x)=={"kind","value"} and (
        x["kind"]=="unavailable" and x["value"] is None or
        x["kind"] in ("filename_build","source_reported_patch") and type(x["value"])is str and VERSION.fullmatch(x["value"]) is not None))
def valid_bridge(b):
    return (type(b)is dict and set(b)==BRIDGE and
            all(digest(b[k]) for k in ("review_receipt_sha256","source_archive_sha256","snapshot_sha256")) and
            all(b[k] is True for k in ("independent_review_declared","completed_game_scope_declared","exact_key_mapping_declared","set_queue_membership_review_declared","no_ambiguous_or_placeholder_keys_declared")) and
            type(b["publisher_revision"])is int and 1<=b["publisher_revision"]<=100000 and source_version(b["source_version"]) and
            type(b["verified_game_build_declared"])is str and VERSION.fullmatch(b["verified_game_build_declared"]) is not None and
            all(known_scope_token(b[k]) for k in ("set_id","queue","locale")) and
            type(b["catalog_version"])is str and CDN.fullmatch(b["catalog_version"]) is not None and
            b["catalog_kind"] in KINDS and b["source_namespace"] in NAMESPACES and b["catalog_namespace"] in CATALOG_NAMESPACES and prefix_valid(b["source_namespace"],b["namespace_prefix"]))
def validate(q):
    require(type(q)is dict and set(q)==REQUEST,"request shape")
    require(q["corpus"] in CORPORA and type(q["publisher_revision"])is int and 1<=q["publisher_revision"]<=100000,"invalid corpus revision")
    require(source_version(q["source_version"]) and q["source_version"]["kind"]==SOURCE_VERSION_KIND[q["corpus"]],"source version facet unsupported by corpus")
    require(all(known_scope_token(q[k]) for k in ("set_id","queue","locale")) and type(q["catalog_version"])is str and CDN.fullmatch(q["catalog_version"]) is not None,"invalid requested catalog scope")
    require(q["catalog_kind"] in KINDS and q["source_namespace"] in NAMESPACES and prefix_valid(q["source_namespace"],q["namespace_prefix"]),"invalid namespace or kind")
    require(q["bridge"] is None or valid_bridge(q["bridge"]),"invalid bridge metadata")
    return q

def authorizer(action,table,col,db,context):
    if action==sqlite3.SQLITE_SELECT:return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_READ and db=="main" and context is None and col in ALLOWED.get(table,set()):return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_PRAGMA and db=="main" and context is None and (
            table=="table_list" and col is None or table=="table_xinfo" and col in ALLOWED):return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def static_metadata(path,version,kind,locale):
    if locale!="en_US":return None,"archive_locale_not_supported"
    try:
        p=Path(path).resolve()
        if not p.is_file():return None,"static_database_missing"
        with contextlib.closing(sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=1)) as c:
            c.execute("PRAGMA trusted_schema=OFF");c.execute("PRAGMA query_only=ON");c.execute("BEGIN");c.set_authorizer(authorizer)
            kinds={r[1]:r[2] for r in c.execute("PRAGMA main.table_list")}
            for t,cols in ALLOWED.items():
                if kinds.get(t)!="table" or not cols<={r[1] for r in c.execute("PRAGMA main.table_xinfo("+t+")") if r[6]==0}:
                    return None,"static_schema_incompatible"
            vr=c.execute("SELECT list_sha256 FROM version_catalog WHERE version COLLATE BINARY=? LIMIT 2",(version,)).fetchall()
            if len(vr)!=1 or not digest(vr[0][0]):return None,"catalog_version_list_entry_missing_or_invalid"
            expected="https://ddragon.leagueoflegends.com/cdn/"+version+"/data/"+locale+"/tft-"+kind+".json"
            rows=c.execute("""SELECT provider_version,status,sha256,bytes,n_rows FROM sources
                WHERE version COLLATE BINARY=? AND kind COLLATE BINARY=? AND url COLLATE BINARY=? LIMIT 2""",(version,kind,expected)).fetchall()
            if len(rows)!=1:return None,"exact_snapshot_endpoint_missing_or_ambiguous"
            provider,status,sha,nbytes,nrows=rows[0]
            if status!="ok":return None,"exact_snapshot_recorded_unavailable"
            if provider!=version:return None,"provider_version_mismatch"
            if not digest(sha) or type(nbytes)is not int or not 0<nbytes<=10_000_000 or type(nrows)is not int or not 0<nrows<=1000000:
                return None,"snapshot_metadata_invalid_or_empty"
            return {"catalog_version":version,"kind":kind,"locale":locale,"response_sha256":sha,
                    "version_list_sha256":vr[0][0],"archived_response_bytes":nbytes,"catalog_key_rows_declared":nrows},None
    except (OSError,sqlite3.Error):return None,"static_metadata_unavailable"

def plan(root,static_path,request):
    q=validate(request);reasons=[]
    source,error=metadata(Path(root),q["corpus"])
    if error:reasons.append(error)
    if source and source["publisher_revision"]!=q["publisher_revision"]:reasons.append("publisher_revision_mismatch")
    snap,error=static_metadata(static_path,q["catalog_version"],q["catalog_kind"],q["locale"])
    if error:reasons.append(error)
    if (q["corpus"],q["catalog_kind"],q["source_namespace"]) not in ADAPTERS:reasons.append("exact_namespace_adapter_not_curated")
    if q["source_version"]["kind"]=="unavailable":reasons.append("source_game_version_unavailable")
    b=q["bridge"]
    if b is None:reasons.append("independent_build_and_namespace_bridge_required")
    else:
        if any(b[k]!=q[k] for k in ("publisher_revision","source_version","set_id","queue","locale","catalog_version","catalog_kind","source_namespace","namespace_prefix")):
            reasons.append("bridge_scope_mismatch")
        if source and b["source_archive_sha256"]!=source["archive_sha256"]:reasons.append("bridge_source_archive_mismatch")
        if snap and b["snapshot_sha256"]!=snap["response_sha256"]:reasons.append("bridge_snapshot_digest_mismatch")
    # Even a matching bridge is caller-attested metadata. Entity existence, unique key alignment,
    # set/queue membership, source provenance and actual source rights are never assessed here.
    return {"schema_version":1,"corpus":q["corpus"],"publisher_revision_requested":q["publisher_revision"],
            "source_version_evidence":q["source_version"]["kind"],"requested_catalog_version":q["catalog_version"],
            "requested_catalog_kind":q["catalog_kind"],"requested_locale":q["locale"],
            "requested_source_namespace":q["source_namespace"],"requested_namespace_prefix":q["namespace_prefix"],"source_catalog_metadata":source,"static_snapshot_metadata":snap,
            "status":"bridge_metadata_compatible_for_independent_local_review" if not reasons else "blocked",
            "reasons":reasons,"required_next_checks":["verify exact completed-game source/build mapping and independent review receipt",
                "verify exact set/queue membership for the selected snapshot; endpoint alone does not identify scope",
                "verify one-to-one exact source key/provider ID crosswalk and reject ambiguous/placeholders/zero membership",
                "verify source rights and local snapshot/receipt bytes before any authorized local join"],
            "entity_rows_read":0,"terminal_rows_read":0,"entity_matches_verified":0,
            "game_build_verified":False,"rights_verified":False,"set_queue_membership_verified":False,
            "temporal_alignment_available":False,"join_executed":False}

def parse(raw):
    def pairs(items):
        d=dict(items);require(len(d)==len(items),"duplicate key");return d
    return json.loads(raw,object_pairs_hook=pairs)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=STOCKPILE)
    p.add_argument("--static-db",type=Path,default=None)
    a=p.parse_args()
    try:
        raw=sys.stdin.buffer.read(16385);require(len(raw)<=16384,"request too large")
        print(json.dumps(plan(a.root,a.static_db or a.root/"riot-static.sqlite",parse(raw)),indent=2))
    except (ValueError,OSError,TypeError,KeyError,RecursionError):p.exit(2,"invalid metadata request; no partial result\n")
