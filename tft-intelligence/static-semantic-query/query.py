"""Local exact catalog semantic filter (static definitions only).
No temporal/terminal reads, no implicit version/locale/set mapping.
"""
from __future__ import annotations
from pathlib import Path
import argparse, collections, hashlib, json, re, sqlite3, sys

ROOT=Path(__file__).resolve().parents[1]
STATIC_PATH="reference/riot_static/entities.jsonl"
STATIC_MANIFEST="reference/riot_static/manifest.json"
ITEM_PATH="workstreams/items/riot_items.jsonl"
ITEM_MANIFEST="workstreams/items/items_manifest.json"
VERSION=re.compile(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}")
HASH=re.compile(r"[0-9a-f]{64}")
COMMON={"provider_id":str,"provider_key":str,"name":str}
FIELDS={
 "champion":COMMON|{"tier":int,"cost":int},
 "trait":COMMON,
 "augments":COMMON,
 "encounters":COMMON,
 "queues":COMMON|{"queueType":str},
 "unlockable":COMMON|{"requiredPlayerLevel":int,"fieldInCombat":bool,"requiresPostCombatUnlock":bool},
 "stage-round-data":COMMON|{"stage":int,"round":int,"mode":str},
 "item":COMMON,
}
MAX_FILE=8_000_000

def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return isinstance(x,str) and HASH.fullmatch(x) is not None
def sha(raw):return hashlib.sha256(raw).hexdigest()
def no_dupes(pairs):
    result={}
    for k,v in pairs:need(k not in result,"duplicate JSON key");result[k]=v
    return result
def parse(raw):
    return json.loads(raw,object_pairs_hook=no_dupes,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def bytes_pinned(p,expected):
    need(digest(expected),"invalid file digest")
    p=Path(p);need(p.is_file() and p.stat().st_size<=MAX_FILE,"missing/oversize input file")
    raw=p.read_bytes();need(len(raw)<=MAX_FILE and sha(raw)==expected,"source file checksum mismatch")
    return raw
def valid(v,typ):
    return type(v) is typ and (typ is not str or (0<len(v)<=256 and not any(ord(c)<32 for c in v))) and (typ is not int or -100000<=v<=100000)
def state(row,k,typ):
    if k not in row:return "missing"
    if row[k] is None:return "null"
    if not valid(row[k],typ):return "invalid"
    return "valid"
def normalize(row,kind):
    if kind=="item":
        # Exact field-name mapping only from the separate publisher item index;
        # class_hints are not provider facts and are intentionally not filterable.
        return {to:row[fr] for to,fr in (("provider_id","provider_item_id"),("provider_key","source_key"),("name","display_name")) if fr in row}
    return {k:row[k] for k in FIELDS[kind] if k in row}

def request(q):
    need(type(q) is dict and set(q)=={"scope","version","locale","kind","filters","mode","offset","limit"},"invalid request keys")
    need(q["scope"]=="static_provider_reference_only","terminal and temporal observations unsupported")
    need(type(q["version"]) is str and VERSION.fullmatch(q["version"]) is not None,"exact three-part CDN version required")
    need(q["locale"]=="en_US","only archived exact en_US; no locale fallback")
    need(q["kind"] in FIELDS,"unsupported kind")
    need(type(q["filters"]) is dict and set(q["filters"])<=set(FIELDS[q["kind"]]),"unsupported semantic field for kind")
    for k,v in q["filters"].items():need(valid(v,FIELDS[q["kind"]][k]),"invalid typed filter")
    need(q["mode"] in ("coverage","rows_local") and type(q["offset"]) is int and 0<=q["offset"]<=5000 and type(q["limit"]) is int and 1<=q["limit"]<=200,"invalid mode or pagination")
    return q

def open_catalog(path):
    p=Path(path).resolve();need(p.is_file(),"local catalog missing")
    c=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True);c.row_factory=sqlite3.Row;c.execute("pragma query_only=on")
    rows=c.execute("select type,sql from sqlite_master where name='records'").fetchall()
    need(len(rows)==1 and rows[0]["type"]=="table" and rows[0]["sql"].lstrip().upper().startswith("CREATE TABLE"),"not a compatible catalog records table")
    cols={r["name"] for r in c.execute("pragma table_info(records)")}
    need({"corpus","key","scope","path","payload"}<=cols,"incompatible catalog columns")
    def authorize(action,a,b,db,trigger):
        if action==sqlite3.SQLITE_SELECT:return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_READ and db=="main" and a=="records" and b in {"corpus","key","scope","path","payload"}:return sqlite3.SQLITE_OK
        if action==sqlite3.SQLITE_FUNCTION and b=="json_extract":return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    c.set_authorizer(authorize);return c

def snapshot(root,q,manifest_sha,row_sha):
    k=q["kind"];version=q["version"];items=k=="item"
    mpath=ITEM_MANIFEST if items else STATIC_MANIFEST;rpath=ITEM_PATH if items else STATIC_PATH
    mf=parse(bytes_pinned(root/mpath,manifest_sha))
    raw=bytes_pinned(root/rpath,row_sha)
    all_rows=[parse(line) for line in raw.splitlines() if line.strip()]
    need(all(type(x) is dict for x in all_rows),"invalid source row shape")
    if items:
        table=[x for x in mf["tables"] if x["file"]=="riot_items.jsonl"]
        need(len(table)==1 and table[0]["rows"]==len(all_rows) and table[0]["sha256"]==row_sha and table[0]["bytes"]==len(raw),"item derived-table metadata mismatch")
        source_id="dd:"+version
        src=[s for s in mf["sources"] if s.get("source_id")==source_id and s.get("locale")==q["locale"] and s.get("version_path")==version and s.get("source_version_field")==version]
        selected=[r for r in all_rows if r.get("source_id")==source_id]
        rowkey="ref"
        endpoint="https://ddragon.leagueoflegends.com/cdn/"+version+"/data/en_US/tft-item.json"
        if len(src)==1:
            chosen=src[0];source_sha=chosen["raw_sha256"]
    else:
        need(mf["row_count"]==len(all_rows),"static derived-row count mismatch")
        src=[s for s in mf["sources"] if s.get("kind")==k and s.get("cdn_version")==version and s.get("provider_reported_version")==version]
        selected=[r for r in all_rows if r.get("kind")==k and r.get("cdn_version")==version and r.get("locale")==q["locale"]]
        rowkey="reference_id"
        endpoint="https://ddragon.leagueoflegends.com/cdn/"+version+"/data/en_US/tft-"+k+".json"
        if len(src)==1:
            chosen=src[0];source_sha=chosen["sha256"]
            need(chosen["rows"]==len(selected),"static response declared row-count mismatch")
    if not src:
        need(not selected,"orphan derived rows without exact source metadata")
        return None
    need(len(src)==1 and chosen["url"]==endpoint and digest(source_sha) and type(chosen["bytes"]) is int and chosen["bytes"]>0 and selected,"missing/ambiguous exact source endpoint")
    refs={}
    for r in selected:
        need(valid(r.get(rowkey),str) and r[rowkey] not in refs,"duplicate source key/reference")
        if items:
            need(r.get("source_id")==source_id,"item anchor version mismatch")
        else:
            need(r.get("provider_reported_version")==version and r.get("scope")=="static_reference_not_observation" and r.get("source_url")==endpoint and r.get("source_sha256")==source_sha,"static row source commitment mismatch")
        refs[r[rowkey]]=r
    return refs,source_sha,rpath,("riot_item" if items else "static_entity")

def run(q,*,root:Path,db:Path,manifest_sha,row_sha):
    q=request(q);base={"scope":"static_provider_reference_only","version":q["version"],"locale":q["locale"],"kind":q["kind"],
                       "verified_game_build":False,"verified_set_queue_mapping":False,"terminal_or_temporal_observation":False,
                       "rights_verified":False}
    snap=snapshot(root,q,manifest_sha,row_sha)
    if snap is None:return base|{"status":"exact_snapshot_unavailable","matching_definitions":None,"unresolved_definitions":None,"not_matching_definitions":None}
    refs,source_sha,rpath,corpus=snap
    if corpus=="riot_item":
        sql="select key,scope,path,payload from records where corpus=? and json_extract(payload,'$.source_id')=?";params=(corpus,"dd:"+q["version"])
    else:
        sql="select key,scope,path,payload from records where corpus=? and json_extract(payload,'$.kind')=? and json_extract(payload,'$.cdn_version')=? and json_extract(payload,'$.locale')=?";params=(corpus,q["kind"],q["version"],q["locale"])
    c=open_catalog(db)
    rows={}
    try:
        for r in c.execute(sql,params):
            need(r["scope"]=="static_provider_definition" and r["path"]==rpath and r["key"] in refs and r["key"] not in rows,"unexpected catalog row identity/scope")
            val=parse(r["payload"]);need(json.dumps(val,sort_keys=True,ensure_ascii=False,allow_nan=False)==json.dumps(refs[r["key"]],sort_keys=True,ensure_ascii=False,allow_nan=False),"catalog row differs from pinned derived record")
            rows[r["key"]]=normalize(val,q["kind"])
    finally:c.close()
    need(set(rows)==set(refs),"catalog incomplete for exact snapshot")
    fields=FIELDS[q["kind"]];coverage={k:dict.fromkeys(("valid","missing","null","invalid"),0) for k in fields}
    matched=[];unresolved=0;rejected=0
    dup=collections.Counter()
    for ref,row in sorted(rows.items()):
        for k,typ in fields.items():coverage[k][state(row,k,typ)]+=1
        if state(row,"provider_id",str)=="valid":dup[(row["provider_id"],)]+=1
        statuses=[(state(row,k,fields[k]),row.get(k),v) for k,v in q["filters"].items()]
        if any(s=="valid" and a!=b for s,a,b in statuses):rejected+=1
        elif any(s!="valid" for s,a,b in statuses):unresolved+=1
        else:matched.append((ref,row))
    result=base|{"status":"exact_reference_definitions","source_sha256":source_sha,"local_manifest_sha256":manifest_sha,"local_derived_rows_sha256":row_sha,
                 "all_snapshot_definitions":len(rows),"matching_definitions":len(matched),"not_matching_definitions":rejected,
                 "unresolved_definitions":unresolved,"coverage":coverage,
                 "ambiguous_provider_id_groups":sum(v>1 for v in dup.values()),
                 "query_result_unique_definition":len(matched)==1 and unresolved==0,
                 "query_resolution":"ambiguous_multiple" if len(matched)>1 else "unknown_possible_additional" if unresolved else "one_definition" if len(matched)==1 else "no_matching_definition"}
    if q["mode"]=="rows_local":
        # Explicit local-only narrow definition values; not a publication surface.
        result["local_definition_rows"]=[{"catalog_ref":ref,"fields":{k:{"status":state(row,k,typ),"value":row[k] if state(row,k,typ)=="valid" else None} for k,typ in fields.items()}} for ref,row in matched[q["offset"]:q["offset"]+q["limit"]]]
        result["offset"]=q["offset"];result["limit"]=q["limit"]
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT);p.add_argument("--db",type=Path,required=True)
    p.add_argument("--manifest-sha",required=True);p.add_argument("--rows-sha",required=True);a=p.parse_args()
    try:
        data=sys.stdin.buffer.read(8193);need(len(data)<=8192,"request too large")
        print(json.dumps(run(parse(data),root=a.root,db=a.db,manifest_sha=a.manifest_sha,row_sha=a.rows_sha),indent=2,allow_nan=False))
    except (ValueError,sqlite3.Error,OSError,KeyError,TypeError) as e:
        p.error(str(e))
if __name__=="__main__":main()
