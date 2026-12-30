"""Local-only SQLite/JSONL interface for the source-bound Atlas still sidecar."""
from __future__ import annotations
import argparse,hashlib,json,os,sqlite3,tempfile
from pathlib import Path
from collections import Counter
from still_contract import TABLES,REF,VERSION,canon,validate,ddl,require

def hashed(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def scope_guard(release,private):
    if release["scope"]=="private_diagnostic_only" and not private:raise ValueError("private diagnostic access requires --private-local")
def encode(x,s):
    typ=s.get("anyOf",[s])[0].get("type")
    if x is None:return None
    if typ=="boolean":return int(x)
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
            "reviewed_known_labels":len(known),"known_machine_facts":0,"unpromoted_machine_candidates":sum(len([v for v in d["candidates"] if v["claim_id"]==r["id"]]) for r in d["claims"] if r["origin"]=="machine_prediction"),
            "machine_claims_with_candidate_on_manual_hidden":len(exposed),"candidate_records":len(d["candidates"]),
            "claim_counts":rows,"prediction_run_counts":[{"run_id":r,"count":n} for r,n in sorted(by_run.items())],
            "catalog_entries":len(d["catalog_entries"]),"scope_note":"Counts are still-local assertions, not independent match counts, timelines or accuracy. Context and predictions are not manual gold."}
def evidence(d,claim_id):
    ix=validate(d);c=ix["claims"].get(claim_id)
    if c is None:raise ValueError("unknown claim")
    s=ix["stills"][c["still_id"]];sub=ix["subjects"][c["subject_id"]];source=ix["sources"][s["source_id"]]
    ev=[ix["evidence"][l["evidence_id"]] for l in d["claim_evidence"] if l["claim_id"]==claim_id]
    ca=[x for x in d["candidates"] if x["claim_id"]==claim_id];ca.sort(key=lambda x:x["rank"])
    roster={}
    for k in [c["catalog_entry_id"]]+[x["catalog_entry_id"] for x in ca]:
        if k is not None:
            r=ix["catalog_entries"][k];cat=ix["catalogs"][r["catalog_id"]]
            roster[k]={"entry":r,"catalog":cat,"reference_source":ix["sources"][cat["source_id"]],"patch_reference":ix["patches"][cat["patch_id"]]}
    return {"claim":c,"subject":sub,"still":s,"source":source,"source_policy":next(x for x in d["source_policy"] if x["source_id"]==source["id"]),
            "source_group":{"split_group":ix["split_groups"][s["group_id"]],"context":next(x for x in d["group_context"] if x["group_id"]==s["group_id"])},
            "evidence":ev,"candidates":ca,"roster_refs":roster,"run":ix["runs"].get(c["run_id"]),
            "related":[x for x in d["claim_relations"] if claim_id in (x["left_claim_id"],x["right_claim_id"])]}
def export(d,out,private=False,table=None):
    scope_guard(d,private);out=Path(out)
    if table is not None and table not in TABLES:raise ValueError("unknown table")
    with out.open("x",encoding="utf-8") as f:
        if table:
            for row in d[table]:f.write(canon(row)+"\n")
        else:
            for c in d["claims"]:f.write(canon(evidence(d,c["id"]))+"\n")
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
