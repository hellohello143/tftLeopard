#!/usr/bin/env python3
"""Portable offline CLI. All query commands write JSON or JSONL and no telemetry."""
import argparse, hashlib, json, os, sqlite3, sys, tempfile
from collections import defaultdict
from pathlib import Path
from contract import VERSION, TABLES, ddl
from checks import Invalid, SQLITE_INTEGER_MAX, parse, require, validate
HERE=Path(__file__).resolve().parent
def numbers(x):
    if type(x) is float and x.is_integer():return int(x)
    if isinstance(x,dict):return {k:numbers(v) for k,v in x.items()}
    if isinstance(x,list):return list(map(numbers,x))
    return x
def js(d):return json.dumps(numbers(d),sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(b):return hashlib.sha256(b).hexdigest()
def file_digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()
def enc(t,k,x):
    if x is not None and (k=="bbox" or (t=="facts" and k=="value")):return js(x)
    return x
def dec(t,r):
    r=dict(r)
    for k in (["value"] if t=="facts" else ["bbox"] if t=="evidence" else []):
        if r.get(k) is not None:r[k]=json.loads(r[k])
    return r
def build(d,path):
    counts=validate(d);path=Path(path);require(not path.exists(),"target already exists; choose a new release path")
    fd,temp=tempfile.mkstemp(dir=path.parent,suffix=".tftdb");os.close(fd);db=None
    try:
        db=sqlite3.connect(temp);db.executescript(ddl())
        with db:
            for k in ("schema_version","release_id","description"):db.execute("insert into release_meta values (?,?)",(k,d[k]))
            db.execute("insert into release_meta values (?,?)",("payload_sha256",digest(js(d).encode())))
            for t,cols in TABLES.items():
                names=",".join('"'+k+'"' for k in cols);marks=",".join("?" for _ in cols)
                db.executemany(f'insert into "{t}" ({names}) values ({marks})',([enc(t,k,r[k]) for k in cols] for r in d[t]))
        # Freeze insertions after loading as well: public APIs only build new release files.
        for t in ["release_meta",*TABLES]:db.execute(f"CREATE TRIGGER freeze_{t}_INSERT BEFORE INSERT ON {t} BEGIN SELECT RAISE(ABORT,'immutable release: create new version'); END;")
        require(db.execute("PRAGMA integrity_check").fetchone()==("ok",),"SQLite integrity check failed")
        require(not db.execute("PRAGMA foreign_key_check").fetchall(),"SQLite foreign key violations");db.close();db=None
        os.link(temp,path)
    finally:
        if db:db.close()
        os.unlink(temp)
    return {"release_id":d["release_id"],"counts":counts,"database_sha256":file_digest(path)}
def open_db(path):
    p=Path(path).resolve();db=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True);db.row_factory=sqlite3.Row;db.execute("PRAGMA query_only=ON");return db
def query(db,sql,args=()):return [dict(r) for r in db.execute(sql,args)]
def check_context(db,game,pov,at):
    require(type(at) is int and at>=0,"as-of must be nonnegative integer milliseconds")
    require(at<=SQLITE_INTEGER_MAX,"as-of exceeds SQLite INTEGER range")
    require(db.execute("select 1 from participants where game_id=? and id=? and role='player'",(game,pov)).fetchone() is not None,"unknown game or player POV")
def state(db,game,pov,at):
    check_context(db,game,pov,at)
    rows=query(db,"""select id,subject_id,field,mode,status,value,confidence,start_ms,available_ms
    from facts where game_id=? and pov_id=? and access='pov' and available_ms<=? and start_ms<=? and ?<end_ms
    order by subject_id,field,id""",(game,pov,at,at,at))
    groups=defaultdict(list)
    for r in rows:
        r=dec("facts",r);groups[r.pop("subject_id"),r.pop("field")].append(r)
    return {"game_id":game,"pov_id":pov,"as_of_ms":at,"view":"decision_time","fields":[{"subject_id":s,"field":f,"disagreement":len({js(x["value"]) for x in claims if x["status"]=="known"})>1,"claims":claims} for (s,f),claims in groups.items()]}
def timeline(db,game,pov,at):
    check_context(db,game,pov,at)
    return query(db,"""select id,kind,actor_id,target_id,item_id,earliest_ms,latest_ms,available_ms,mode,confidence from events
    where game_id=? and pov_id=? and access='pov' and latest_ms<=? and available_ms<=? order by latest_ms,id""",(game,pov,at,at))
def evidence(db,typ,id):
    t="facts" if typ=="fact" else "events";require(db.execute(f"select 1 from {t} where id=?",(id,)).fetchone() is not None,"unknown claim")
    # Seed ancestry directly in SQL: never bind a placeholder per ancestor/input.
    seed="select id from facts where id=?" if typ=="fact" else "select fact_id from event_inputs where event_id=?"
    ancestry=f"""WITH RECURSIVE ancestry(id) AS ({seed}
      union select l.parent_fact_id from lineage l join ancestry a on l.child_fact_id=a.id) """
    fact_ids=sorted(r["id"] for r in query(db,ancestry+"select id from ancestry",(id,)))
    fact_spans=[dec("evidence",r) for r in query(db,ancestry+"""select l.fact_id claim_id,e.*,s.kind source_kind,s.locator,s.sha256,s.rights,s.rights_note
      from ancestry a join fact_evidence l on l.fact_id=a.id join evidence e on e.id=l.evidence_id
      join sources s on s.id=e.source_id order by l.fact_id,e.id""",(id,))]
    event_spans=[dec("evidence",r) for r in query(db,"""select l.event_id claim_id,e.*,s.kind source_kind,s.locator,s.sha256,s.rights,s.rights_note
      from event_evidence l join evidence e on e.id=l.evidence_id join sources s on s.id=e.source_id
      where l.event_id=? order by l.event_id,e.id""",(id,))] if typ=="event" else []
    return {"view":"research_not_decision_time","claim_id":id,"fact_chain":fact_ids,"evidence":fact_spans+event_spans}

def inspect(db):
    return {"release":dict(db.execute("select key,value from release_meta")),"tables":{t:db.execute('select count(*) from '+t).fetchone()[0] for t in TABLES},"game_classes":query(db,"select dataset_class, count(*) games from games group by dataset_class"),"coverage":query(db,"select mode,access,status,count(*) claims from facts group by mode,access,status order by mode,access,status"),"splits":query(db,"select partition,count(*) games from games join split_groups on group_id=split_groups.id group by partition")}
def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__);ss=a.add_subparsers(dest="cmd",required=True)
    for c in ("demo","inspect","verify"):ss.add_parser(c).add_argument("database")
    v=ss.add_parser("validate");v.add_argument("release")
    b=ss.add_parser("build");b.add_argument("release");b.add_argument("database")
    for c in ("state","timeline"):
        p=ss.add_parser(c);p.add_argument("database");p.add_argument("--game",required=True);p.add_argument("--pov",required=True);p.add_argument("--at",required=True,type=int)
    p=ss.add_parser("evidence");p.add_argument("database");p.add_argument("type",choices=["fact","event"]);p.add_argument("id")
    p=ss.add_parser("export");p.add_argument("database");p.add_argument("table",choices=list(TABLES))
    p=ss.add_parser("import-match");p.add_argument("inputs",nargs="+");p.add_argument("--out",required=True);p.add_argument("--rights",choices=["own","permission","licensed"],required=True);p.add_argument("--rights-note",required=True);p.add_argument("--synthetic",action="store_true");p.add_argument("--receipt",action="append",default=[],help="Exact local sealed caller-attested receipt per payload (repeatable)");p.add_argument("--require-receipts",action="store_true");p.add_argument("--terminal-metadata",action="store_true")
    p=ss.add_parser("assign-splits");p.add_argument("release");p.add_argument("--out",required=True);p.add_argument("--salt",required=True);p.add_argument("--holdout-patch",action="append",default=[])
    p=ss.add_parser("verify-sources");p.add_argument("release");p.add_argument("--root",required=True,help="Only checks local files relative to this explicit root; never fetches URLs")
    o=a.parse_args(argv)
    if o.cmd in ("demo","build"):out=build(parse(HERE/"example/release.json" if o.cmd=="demo" else o.release),o.database)
    elif o.cmd=="validate":out={"valid":True,"counts":validate(parse(o.release))}
    elif o.cmd=="import-match":
        from match_import import convert
        d=convert(o.inputs,o.rights,o.rights_note,o.synthetic,receipts=o.receipt,terminal_metadata=o.terminal_metadata,require_receipts=o.require_receipts)
        with open(o.out,"x",encoding="utf8") as f:f.write(js(d)+"\n")
        out={"release":o.out,"counts":validate(d)}
    elif o.cmd=="assign-splits":
        d=parse(o.release);validate(d);groups=defaultdict(list)
        require(set(o.holdout_patch)<=set(p["id"] for p in d["patches"]),"unknown holdout patch")
        for g in d["games"]:groups[g["group_id"]].append(g)
        for gp in d["split_groups"]:
            gs=groups[gp["id"]];require(gp["partition"]=="unsplit","refuse implicit reassignment of an existing split")
            if not gs or any(g["dataset_class"]=="synthetic" for g in gs):continue
            hold=any(g["patch_id"] in o.holdout_patch for g in gs)
            bucket=int(digest((o.salt+"|"+gp["id"]).encode())[:16],16)%100
            gp["partition"]="test" if hold or bucket>=90 else ("validation" if bucket>=80 else "train")
            gp["reason"]+=f" | keyed-group-v1: bucket {bucket}; patch holdout={hold}; salt hash "+digest(o.salt.encode())[:16]
        d["release_id"]="split-"+digest(js(d).encode())[:24];validate(d)
        with open(o.out,"x",encoding="utf8") as f:f.write(js(d)+"\n")
        out={"release_id":d["release_id"],"groups_by_split":dict(__import__("collections").Counter(x["partition"] for x in d["split_groups"]))}
    elif o.cmd=="verify-sources":
        d=parse(o.release);validate(d);report=[];root=Path(o.root).resolve()
        for s in d["sources"]:
            loc=s["locator"];path=(root/loc).resolve()
            if ":" in loc or not path.is_relative_to(root):result="not_checked"
            elif not path.is_file():result="missing"
            else:result="match" if file_digest(path)==s["sha256"] else "mismatch"
            report.append({"source_id":s["id"],"status":result})
        out={"sources":report};print(js(out));return 2 if any(x["status"]!="match" for x in report) else 0
    else:
        db=open_db(o.database)
        try:
            if o.cmd=="inspect":out=inspect(db)
            elif o.cmd=="state":out=state(db,o.game,o.pov,o.at)
            elif o.cmd=="timeline":out=timeline(db,o.game,o.pov,o.at)
            elif o.cmd=="evidence":out=evidence(db,o.type,o.id)
            elif o.cmd=="verify":
                m=dict(db.execute("select key,value from release_meta"));expected=m.pop("payload_sha256");d={**m,**{t:[dec(t,r) for r in db.execute(f"select * from {t} order by rowid")] for t in TABLES}}
                require(not db.execute("PRAGMA foreign_key_check").fetchall(),"broken foreign keys");require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok","SQLite integrity error")
                counts=validate(d);require(digest(js(d).encode())==expected,"release payload hash mismatch");out={"valid":True,"payload_sha256":expected,"counts":counts}
            elif o.cmd=="export":
                for row in db.execute('select * from '+o.table+' order by id'):print(js(dec(o.table,row)))
                return 0
        finally:db.close()
    print(js(out));return 0
if __name__=="__main__":
    try:sys.exit(main())
    except (Invalid,ValueError,OSError,sqlite3.Error,TypeError,KeyError,OverflowError) as e:
        print(js({"error":str(e)}),file=sys.stderr);sys.exit(2)

