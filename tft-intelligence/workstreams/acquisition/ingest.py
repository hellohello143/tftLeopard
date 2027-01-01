#!/usr/bin/env python3
"""Offline completed-game media registry. Does not copy or download footage."""
import argparse, datetime as dt, fractions, itertools, hashlib, json, math, os, re, sqlite3, subprocess, sys
from pathlib import Path

VERSION="1.0.0"
SCOPES=("analyze_local","train","evaluate","publish_labels","redistribute_media","use_audio")
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
def uid(x):
    if not isinstance(x,str) or not KEY.fullmatch(x): raise ValueError("expected opaque identifier")
    return x
def digest(x):
    if not isinstance(x,str) or not re.fullmatch("[0-9a-f]{64}",x): raise ValueError("SHA-256 must be 64 lowercase hex digits")
    return x
def hash_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(4*1024*1024),b""):h.update(block)
    return h.hexdigest()
def utc():return dt.datetime.now(dt.timezone.utc).isoformat()
def parsed(t):
    if not isinstance(t,str):raise ValueError("timestamp required")
    v=dt.datetime.fromisoformat(t.replace("Z","+00:00"))
    if v.tzinfo is None:raise ValueError("timestamp requires explicit zone")
    return v
def verify(g):
    required={"schema_version","grant_id","source_id","basis","evidence_ref","evidence_sha256","media_sha256","scopes","expires_at","completed_game","dataset_class","family_key"}
    if set(g)!=required or g["schema_version"]!=VERSION:raise ValueError("invalid grant keys or schema_version")
    for k in ("grant_id","source_id","evidence_ref","family_key"):uid(g[k])
    for k in ("evidence_sha256","media_sha256"):digest(g[k])
    if g["basis"] not in ("own_recording","written_license","cleared_open_license","synthetic_fixture"):raise ValueError("unverified rights basis")
    if g["dataset_class"] not in ("real","synthetic_fixture"):raise ValueError("unknown dataset class")
    if (g["basis"]=="synthetic_fixture")!=(g["dataset_class"]=="synthetic_fixture"):raise ValueError("fixtures must stay separate")
    if g["completed_game"] is not True and g["basis"]!="synthetic_fixture":raise ValueError("only post-game footage is permitted")
    if set(g["scopes"])!=set(SCOPES) or not all(type(v) is bool for v in g["scopes"].values()):raise ValueError("explicit boolean scopes required")
    if not g["scopes"]["analyze_local"]:raise ValueError("local analysis not authorized")
    if g["expires_at"] is not None and parsed(g["expires_at"])<=parsed(utc()):raise ValueError("expired grant")
def held_out(g):
    # Exact upstream media hash and parent-upload family fence; not near-duplicate detection.
    ref=Path(__file__).resolve().parent/"reference"/"omni_tft_video_index.jsonl"
    with ref.open() as f:
        for line in f:
            r=json.loads(line)
            if r["upstream_file_sha256"]==g["media_sha256"] or r["parent_family_key"]==g["family_key"]:return True
    return False
def probe(p):
    cmd=["ffprobe","-v","error","-protocol_whitelist","file","-format_whitelist","mov,matroska,webm,avi,mpegts","-show_entries","format=format_name,duration:stream=index,codec_type,codec_name,width,height,time_base,start_pts,duration_ts,avg_frame_rate,r_frame_rate:stream_disposition=attached_pic","-of","json",str(p.resolve())]
    out=json.loads(subprocess.run(cmd,check=True,capture_output=True,timeout=60).stdout)
    vid=[s for s in out.get("streams",[]) if s.get("codec_type")=="video" and not s.get("disposition",{}).get("attached_pic",0) and s.get("width",0)>0 and s.get("height",0)>0]
    if not vid:raise ValueError("regular playable video stream required")
    s=vid[0]
    tb=fractions.Fraction(s["time_base"])
    if tb<=0:raise ValueError("invalid time base")
    dur=float(out["format"]["duration"])
    if not math.isfinite(dur) or dur<=0:raise ValueError("completed media must have finite positive duration")
    return {"container":out["format"]["format_name"],"duration_seconds":dur,"selected_stream_index":s["index"],"codec":s["codec_name"],"width":s["width"],"height":s["height"],"time_base_num":tb.numerator,"time_base_den":tb.denominator,"stream_start_pts":s.get("start_pts"),"stream_duration_ts":s.get("duration_ts"),"avg_frame_rate":s.get("avg_frame_rate"),"r_frame_rate":s.get("r_frame_rate"),"audio_present":any(x.get("codec_type")=="audio" for x in out.get("streams",[])),"clock_domain":"container_presentation","game_time_map":None}
def connect(path):
    c=sqlite3.connect(path,timeout=30)
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""CREATE TABLE IF NOT EXISTS media(sha TEXT PRIMARY KEY,nbytes INTEGER NOT NULL, probe TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS grantlog(id TEXT PRIMARY KEY,sha TEXT NOT NULL REFERENCES media(sha),record TEXT NOT NULL,registered TEXT NOT NULL,revoked TEXT);
""")
    return c
def asset_identity(g):
    # Scope amendments can vary rights, expiry and grant ID, not the
    # dataset partition or known source family attached to identical bytes.
    return g["dataset_class"],g["family_key"]
def register(c,media,grant,evidence):
    g=json.loads(Path(grant).read_text());verify(g)
    if g["scopes"]["train"] and held_out(g):raise ValueError("external benchmark overlap; training blocked")
    p=Path(media);e=Path(evidence)
    if not p.is_file() or not e.is_file():raise ValueError("local media and evidence files required")
    if hash_file(e)!=g["evidence_sha256"]:raise ValueError("permission proof checksum mismatch")
    before=p.stat()
    sha=hash_file(p)
    if sha!=g["media_sha256"]:raise ValueError("media is not bound to this grant")
    d=probe(p);after=p.stat()
    if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError("media changed during ingestion")
    canon=json.dumps(g,sort_keys=True,separators=(",",":"))
    with c:
        c.execute("INSERT OR IGNORE INTO media VALUES(?,?,?)",(sha,after.st_size,json.dumps(d,sort_keys=True)))
        # The preceding write acquires the SQLite write lock before this
        # historical-identity check. Revocation does not erase asset history.
        if any(asset_identity(json.loads(row[0]))!=asset_identity(g)
               for row in c.execute("SELECT record FROM grantlog WHERE sha=?",(sha,))):
            raise ValueError("conflicting asset identity")
        prev=c.execute("SELECT record,revoked FROM grantlog WHERE id=?",(g["grant_id"],)).fetchone()
        if prev:
            if prev[0]!=canon or prev[1]:raise ValueError("conflicting or revoked grant ID")
            return {"status":"already_registered","media_sha256":sha,"grant_id":g["grant_id"]}
        c.execute("INSERT INTO grantlog VALUES(?,?,?,?,NULL)",(g["grant_id"],sha,canon,utc()))
    return {"status":"registered","media_sha256":sha,"grant_id":g["grant_id"]}
def allowed(c,scope,fixtures=False):
    if scope not in SCOPES:raise ValueError("unknown scope")
    rows=c.execute("SELECT m.sha,m.nbytes,m.probe,g.record,g.revoked FROM media m JOIN grantlog g ON m.sha=g.sha ORDER BY m.sha,g.id")
    for sha,group in itertools.groupby(rows,key=lambda row:row[0]):
        grants=[(nbytes,p,json.loads(g),revoked) for _,nbytes,p,g,revoked in group]
        # Older registries can already contain conflicting identities. Do not
        # expose those asset bytes through any active alternative grant.
        if len({asset_identity(g) for _,_,g,_ in grants})!=1:continue
        for nbytes,p,g,revoked in grants:
            if revoked is not None:continue
            if g["expires_at"] is not None and parsed(g["expires_at"])<=parsed(utc()):continue
            if not g["scopes"][scope] or (not fixtures and g["dataset_class"]=="synthetic_fixture"):continue
            if scope=="train" and held_out(g):continue
            yield {"schema_version":VERSION,"grant_id":g["grant_id"],"source_id":g["source_id"],"family_key":g["family_key"],"dataset_class":g["dataset_class"],"asset_id":"sha256:"+sha,"source_bytes":nbytes,"scopes":g["scopes"],"expires_at":g["expires_at"],"technical":json.loads(p)}

def cli():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--db",required=True)
    s=a.add_subparsers(dest="action",required=True)
    x=s.add_parser("register");[x.add_argument("--"+name,required=True) for name in ("media","grant","evidence")]
    x=s.add_parser("batch");x.add_argument("manifest",help="private JSONL, one {media,grant,evidence} per line; paths relative to file")
    x=s.add_parser("list");x.add_argument("--scope",choices=SCOPES,required=True);x.add_argument("--include-fixtures",action="store_true")
    x=s.add_parser("revoke");x.add_argument("grant_id")
    v=a.parse_args()
    with connect(v.db) as c:
        if v.action=="register":print(json.dumps(register(c,v.media,v.grant,v.evidence)))
        if v.action=="list":
            for row in allowed(c,v.scope,v.include_fixtures):print(json.dumps(row,sort_keys=True))
        if v.action=="revoke":
            count=c.execute("UPDATE grantlog SET revoked=? WHERE id=? AND revoked IS NULL",(utc(),uid(v.grant_id))).rowcount
            if not count:raise ValueError("no active grant by that ID")
            print(json.dumps({"revoked":v.grant_id}))
        if v.action=="batch":
            # One atomic record at a time: safe to resume an invalid/interrupted batch.
            m=Path(v.manifest)
            for i,line in enumerate(m.open(),1):
                if not line.strip():continue
                try:
                    it=json.loads(line)
                    if set(it)!={"media","grant","evidence"}:raise ValueError("expected media, grant, evidence")
                    res=register(c,*(m.parent/it[k] for k in ("media","grant","evidence")))
                except Exception as exc:raise ValueError(f"batch row {i}: {exc}") from exc
                print(json.dumps(res))
if __name__=="__main__":
    try:cli()
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error,subprocess.SubprocessError) as exc:
        print("ingest:",exc,file=sys.stderr);sys.exit(2)
