"""Local-only SQLite/JSONL interface for the source-bound Atlas still sidecar."""
from __future__ import annotations
import argparse,hashlib,json,os,sqlite3,tempfile,math
from pathlib import Path
from collections import Counter,defaultdict
from still_contract import TABLES,REF,VERSION,canon,validate,ddl,require

def hashed(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def scope_guard(release,private):
    if release["scope"]=="private_diagnostic_only" and not private:raise ValueError("private diagnostic access requires --private-local")
def encode(x,s):
    typ=s.get("anyOf",[s])[0].get("type")
    if x is None:return None
    if typ=="boolean":return int(x)
    if typ=="number":return float(x)
    if typ in ("string","integer","number"):return x
    return canon(x)
def decode(x,s):
    if x is None:return None
    typ=s.get("anyOf",[s])[0].get("type")
    if typ=="boolean":return bool(x)
    if typ in ("string","integer","number"):return x
    return json.loads(x)
def build(release,out,private=False):
    validate(release);scope_guard(release,private);out=Path(out)
    if out.exists():raise ValueError("refuse overwrite")
    if not out.parent.is_dir():raise ValueError("output parent must exist")
    fd,temp=tempfile.mkstemp(prefix=".still-",suffix=".sqlite",dir=out.parent);os.close(fd)
    try:
        conn=sqlite3.connect(temp)
        try:
            conn.executescript(ddl())
            conn.execute("BEGIN");conn.execute("PRAGMA defer_foreign_keys=ON")
            meta={"schema_version":VERSION,"release_id":release["release_id"],"description":release["description"],"scope":release["scope"],"release_sha256":hashed(release)}
            # SQLite REAL affinity loses the distinction between 1 and 1.0
            # and the sign of -0.0. Preserve these JSON representations.
            special={r["id"]:r["raw_score"] for r in release["candidates"]
                     if type(r["raw_score"]) is int or
                     (type(r["raw_score"]) is float and r["raw_score"]==0 and math.copysign(1,r["raw_score"])<0)}
            if special:meta["raw_score_representations"]=canon(special)
            conn.executemany("INSERT INTO release_meta VALUES(?,?)",meta.items())
            for t,cols in TABLES.items():
                rows=[tuple(encode(r[k],s) for k,s in cols.items()) for r in release[t]]
                keys=",".join('"'+k+'"' for k in cols)
                conn.executemany(f'INSERT INTO "{t}"({keys}) VALUES('+','.join("?" for _ in cols)+')',rows)
            conn.commit()
            if conn.execute("PRAGMA foreign_key_check").fetchall():raise ValueError("foreign key check failed")
            # Preserve append-only release semantics in the local database;
            # owner can replace file, so verify canonical content on reads.
            for t in ("release_meta",*TABLES):
                for action in ("INSERT","UPDATE","DELETE"):
                    conn.execute(f'CREATE TRIGGER "sealed_{t}_{action.lower()}" BEFORE {action} ON "{t}" BEGIN SELECT RAISE(ABORT,\'sealed still release\'); END')
            conn.commit()
        finally:conn.close()
        os.link(temp,out)
        os.chmod(out,0o600 if private else 0o644)
    finally:Path(temp).unlink(missing_ok=True)
    return {"release_sha256":meta["release_sha256"],"database_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"counts":{t:len(release[t]) for t in TABLES}}
def read_db(path,private=False):
    p=Path(path).resolve()
    if not p.is_file():raise ValueError("existing SQLite release required")
    with sqlite3.connect(p.as_uri()+"?mode=ro",uri=True) as conn:
        conn.row_factory=sqlite3.Row
        if conn.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or conn.execute("PRAGMA foreign_key_check").fetchall():raise ValueError("database integrity check failed")
        meta=dict(conn.execute("SELECT key,value FROM release_meta").fetchall())
        d={k:meta[k] for k in ("schema_version","release_id","description","scope")}
        scope_guard(d,private)
        for t,cols in TABLES.items():
            d[t]=[{k:decode(r[k],s) for k,s in cols.items()} for r in conn.execute(f'SELECT * FROM "{t}" ORDER BY rowid')]
        if "raw_score_representations" in meta:
            special=json.loads(meta["raw_score_representations"])
            if not isinstance(special,dict):raise ValueError("invalid raw score metadata")
            by_id={r["id"]:r for r in d["candidates"]}
            for key,value in special.items():
                if key not in by_id or type(value) not in (int,float) or by_id[key]["raw_score"]!=float(value):
                    raise ValueError("invalid raw score metadata")
                by_id[key]["raw_score"]=value
        elif hashed(d)!=meta["release_sha256"]:
            # Older databases have no representation metadata. Recover releases
            # whose integral scores were all supplied as integers, only if the
            # original digest confirms the reconstruction.
            for r in d["candidates"]:
                x=r["raw_score"]
                if type(x) is float and x.is_integer():r["raw_score"]=int(x)
        if hashed(d)!=meta["release_sha256"]:raise ValueError("release digest mismatch")
    validate(d);return d
def counters(d):
    idx=validate(d);c=Counter((r["field"],r["origin"],r["status"]) for r in d["claims"])
    rows=[{"field":f,"origin":o,"status":s,"count":n} for (f,o,s),n in sorted(c.items())]
    bysource=Counter((r["origin"],r["status"]) for r in d["claims"])
    hidden={(r["still_id"],r["subject_id"],r["field"]) for r in d["claims"] if r["origin"] in ("manual_label","adjudicated_label") and r["status"]=="not_visible"}
    cand_ids={r["claim_id"] for r in d["candidates"]}
    exposed=[r for r in d["claims"] if r["origin"]=="machine_prediction" and r["id"] in cand_ids and (r["still_id"],r["subject_id"],r["field"]) in hidden]
    known=[r for r in d["claims"] if r["origin"] in ("manual_label","adjudicated_label") and r["status"]=="known"]
    by_run=Counter(r["run_id"] for r in d["claims"] if r["origin"]=="machine_prediction")
    groups={r["group_id"] for r in d["stills"]}
    return {"release_id":d["release_id"],"release_sha256":hashed(d),"scope":d["scope"],
            "source_stills":len(d["stills"]),"distinct_image_sha256":len({idx["sources"][s["source_id"]]["sha256"] for s in d["stills"]}),
            "source_family_groups":len(groups),"verified_capture_dates":sum(s["capture_status"]=="verified_exact_date" for s in d["stills"]),
            "verified_capture_patches":sum(s["patch_status"]=="verified_exact_capture" for s in d["stills"]),
            "reviewed_known_labels":len(known),"known_machine_facts":0,"unpromoted_machine_candidates":sum(idx["claims"][v["claim_id"]]["origin"]=="machine_prediction" for v in d["candidates"]),
            "machine_claims_with_candidate_on_manual_hidden":len(exposed),"candidate_records":len(d["candidates"]),
            "claim_counts":rows,"prediction_run_counts":[{"run_id":r,"count":n} for r,n in sorted(by_run.items())],
            "catalog_entries":len(d["catalog_entries"]),"scope_note":"Counts are still-local assertions, not independent match counts, timelines or accuracy. Context and predictions are not manual gold."}
def evidence_index(d):
    ix=validate(d)
    links=defaultdict(list);candidates=defaultdict(list);relations=defaultdict(list)
    for r in d["claim_evidence"]:links[r["claim_id"]].append(ix["evidence"][r["evidence_id"]])
    for r in d["candidates"]:candidates[r["claim_id"]].append(r)
    for rows in candidates.values():rows.sort(key=lambda r:r["rank"])
    for r in d["claim_relations"]:
        relations[r["left_claim_id"]].append(r)
        relations[r["right_claim_id"]].append(r)
    return (ix,links,candidates,relations,
            {r["source_id"]:r for r in d["source_policy"]},
            {r["group_id"]:r for r in d["group_context"]})
def indexed_evidence(index,claim_id):
    ix,links,candidates,relations,policies,groups=index
    c=ix["claims"].get(claim_id)
    if c is None:raise ValueError("unknown claim")
    s=ix["stills"][c["still_id"]];sub=ix["subjects"][c["subject_id"]];source=ix["sources"][s["source_id"]]
    ca=candidates[claim_id];roster={}
    for k in [c["catalog_entry_id"]]+[x["catalog_entry_id"] for x in ca]:
        if k is not None:
            r=ix["catalog_entries"][k];cat=ix["catalogs"][r["catalog_id"]]
            roster[k]={"entry":r,"catalog":cat,"reference_source":ix["sources"][cat["source_id"]],"patch_reference":ix["patches"][cat["patch_id"]]}
    return {"claim":c,"subject":sub,"still":s,"source":source,"source_policy":policies[source["id"]],
            "source_group":{"split_group":ix["split_groups"][s["group_id"]],"context":groups[s["group_id"]]},
            "evidence":links[claim_id],"candidates":ca,"roster_refs":roster,"run":ix["runs"].get(c["run_id"]),
            "related":relations[claim_id]}
def evidence(d,claim_id):
    return indexed_evidence(evidence_index(d),claim_id)
def export(d,out,private=False,table=None):
    scope_guard(d,private);out=Path(out)
    if table is not None and table not in TABLES:raise ValueError("unknown table")
    index=evidence_index(d) if table is None else None
    with out.open("x",encoding="utf-8") as f:
        if table:
            for row in d[table]:f.write(canon(row)+"\n")
        else:
            for c in d["claims"]:f.write(canon(indexed_evidence(index,c["id"]))+"\n")
    if private:os.chmod(out,0o600)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--private-local",action="store_true");a=p.add_subparsers(dest="action",required=True)
    q=a.add_parser("validate");q.add_argument("release",type=Path)
    q=a.add_parser("build");q.add_argument("release",type=Path);q.add_argument("out",type=Path)
    q=a.add_parser("counts");q.add_argument("db",type=Path)
    q=a.add_parser("evidence");q.add_argument("db",type=Path);q.add_argument("claim_id");q.add_argument("--out",type=Path)
    q=a.add_parser("export");q.add_argument("db",type=Path);q.add_argument("out",type=Path);q.add_argument("--table")
    a=p.parse_args()
    if a.action in ("validate","build"):
        d=json.loads(a.release.read_text());scope_guard(d,a.private_local)
        print(json.dumps(counters(d) if a.action=="validate" else build(d,a.out,a.private_local),indent=2));return
    d=read_db(a.db,a.private_local)
    if a.action=="counts":print(json.dumps(counters(d),indent=2))
    elif a.action=="evidence":
        data=evidence(d,a.claim_id)
        # Real row payload can only go to an explicit local output; don't dump
        # private source or labels to a tool log/standard output by default.
        if d["scope"]=="private_diagnostic_only" and not a.out:raise ValueError("private evidence requires --out local path")
        if a.out:
            with a.out.open("x") as f:f.write(json.dumps(data,indent=2)+"\n")
            if a.private_local:os.chmod(a.out,0o600)
        else:print(json.dumps(data,indent=2))
    else:export(d,a.out,a.private_local,a.table)
if __name__=="__main__":main()
