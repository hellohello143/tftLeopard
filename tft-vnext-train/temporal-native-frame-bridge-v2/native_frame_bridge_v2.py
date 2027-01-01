"""Grant-bound offline decoder adapter; draft index and exact local review rasters."""
import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import contextmanager, closing
from fractions import Fraction
from pathlib import Path

REAL_ROOT = Path(__file__).resolve().parents[2] / "tft-intelligence" / "workstreams"
FROZEN_DECODER = Path(__file__).resolve().with_name("frozen_vision_v020.py")
sys.path.insert(0, str(REAL_ROOT / "acquisition"))
from ingest import allowed
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "temporal-review-brackets"))
from review_brackets import strict, INDEX, SCHEMA, digest, isdigest

VERSION = "tftleopard-native-frame-bridge/2"
MAX_INDEX = 64 * 1024 * 1024
MAX_FRAMES = 120000
MAX_BYTES = 20 * 1024**3
# Frozen vision v0.2.0 samples selects by t-prev_selected_t >= step - 1e-7.
# 1e-9 makes the threshold negative so no nondecreasing PTS is
# intentionally dropped. Strict increasing returned PTS is mandatory.
DENSE_STEP = 1e-9
DECODER_PIN = "4f3972bdc3c134ac351d01d3d85bb287d25a8e2a7104934f83e7847f292199ac"
REGISTRY_PIN = "745e8beae2091ec221cce7246b5c4ae2ed31c8f85c668a863d390ed93e9599ff"


def decoder_source():
    source = FROZEN_DECODER.read_bytes()
    req(digest(source) == DECODER_PIN, "frozen decoder/registry dependency differs")
    return source


def decoder_contract():
    decoder_source()
    req(digest((REAL_ROOT/"acquisition"/"ingest.py").read_bytes())==REGISTRY_PIN,
        "frozen decoder/registry dependency differs")
    return DECODER_PIN


def req(ok, reason):
    if not ok:
        raise ValueError(reason)


def encoder_version():
    result=subprocess.check_output(["ffmpeg","-version"],timeout=10)
    return {"version":result.decode("utf-8").splitlines()[0],"build_report_sha256":digest(result),
            "decoder_source_sha256":decoder_contract()}


def grant(registry, grant_id, fixtures):
    p = registry.resolve()
    req(p.is_file(), "existing registry required")
    with sqlite3.connect(p.as_uri()+"?mode=ro", uri=True) as conn:
        gs = [g for g in allowed(conn, "analyze_local", fixtures) if g["grant_id"] == grant_id]
    req(len(gs)==1, "no permitted active grant")
    g = gs[0]
    req(g["dataset_class"] in ("real","synthetic_fixture") and
        isdigest(g["asset_id"].removeprefix("sha256:")) and g["asset_id"].startswith("sha256:"),
        "invalid grant metadata")
    return g


@contextmanager
def snapshot(media, g, private_parent):
    # Decoder only ever sees a hash-verified private temporary snapshot;
    # rejects a different or concurrently mutated source instead of
    # trusting a before/after hash of a live path. No copy retained.
    req(media.is_file() and media.suffix.lower() in (".mp4",".mkv",".mov",".webm"),"local video required")
    expected = g["source_bytes"]
    req(type(expected) is int and 0 < expected <= MAX_BYTES, "source size limit")
    with tempfile.TemporaryDirectory(prefix=".leopard-source-", dir=private_parent) as td:
        dst = Path(td)/("source"+media.suffix.lower())
        h = hashlib.sha256()
        n = 0
        with media.open("rb") as src, dst.open("xb") as out:
            while block := src.read(1024*1024):
                n += len(block)
                req(n <= expected, "source exceeds registered length")
                h.update(block)
                out.write(block)
        req(n == expected and g["asset_id"] == "sha256:"+h.hexdigest(), "source bytes differ from grant")
        dst.chmod(0o400)
        yield dst


def ppm(im):
    req(im.mode=="RGB", "expected native RGB")
    return f"P6\n{im.width} {im.height}\n255\n".encode("ascii")+im.tobytes()


def decoded(video, max_frames):
    # Compile the verified bytes, not a module found on sys.path or a .pyc.
    decoder = {"__name__": "leopard_frozen_vision_v020", "__file__": str(FROZEN_DECODER)}
    exec(compile(decoder_source(), str(FROZEN_DECODER), "exec"), decoder)
    prev = None
    for i, (pts,tb,im) in enumerate(decoder["samples"](video,DENSE_STEP)):
        req(i<max_frames, "frame budget exceeded; no partial release")
        t = pts*tb
        req(type(pts) is int and tb>0 and (prev is None or prev<t), "non-increasing or invalid display PTS")
        prev=t
        # The PPM header is intentionally canonical; different PNG or
        # PPM encoders are not assumed to reproduce the same encoded SHA.
        raw=ppm(im)
        yield {
            "frame_id":f"f{i:08d}", "source_sha256":digest(raw),
            "file":f"frames/f{i:08d}.ppm", "pts":pts,
            "time_base":[tb.numerator,tb.denominator],
            "frame_size":[im.width,im.height]}, raw


def output_json(path, obj):
    raw=json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n"
    req(len(raw)<=MAX_INDEX, "index byte budget exceeded")
    with path.open("xb") as f:
        os.fchmod(f.fileno(),0o600)
        f.write(raw)


def build_index(media, registry, grant_id, out, *, include_fixtures=False, max_frames=MAX_FRAMES):
    req(type(max_frames) is int and 0<max_frames<=MAX_FRAMES and not out.exists(), "output exists or invalid frame budget")
    g=grant(registry,grant_id,include_fixtures)
    draft={"schema_version":INDEX,"bridge_version":VERSION,
           "asset_sha256":g["asset_id"][7:],"basis":"generated_fixture_pts" if g["dataset_class"]=="synthetic_fixture" else "reviewed_explicit_pts",
           "dataset_class":g["dataset_class"],"timestamp_review_complete":False,
           "decoder":encoder_version(),"raster_encoding":"leopard-canonical-ppm-rgb24/1",
           "rows":[]}
    with tempfile.TemporaryDirectory(prefix=".leopard-index-",dir=out.parent) as td:
        temp=Path(td)
        with snapshot(media,g,temp) as local:
            with closing(decoded(local,max_frames)) as frames:
                for row,_ in frames:
                    # Nobody has reviewed the timestamps, camera, view or
                    # safe continuity yet. Do not feed this draft to inference.
                    row["timestamp_reviewed"]=False
                    row["timestamp_reviewer_id"]=None
                    row["context"]={"reviewed":False}
                    draft["rows"].append(row)
        req(draft["rows"], "no decoded frames")
        g2=grant(registry,grant_id,include_fixtures)
        req(g2==g,"grant changed before index publication")
        staged=temp/"index.json";output_json(staged,draft)
        # hard link is atomic create-if-absent, no replacement of user files
        os.link(staged,out)
    return len(draft["rows"])


def read(path):
    with path.open("rb") as f:
        b=f.read(MAX_INDEX+1)
    req(len(b)<=MAX_INDEX,"oversize JSON")
    return b


LOC=("frame_id","source_sha256","file","pts","time_base","frame_size")
QL=("frame_id","source_sha256","pts","time_base")


def fields(row, names):
    req(isinstance(row,dict) and all(n in row for n in names),"missing frame locator")
    return {k:row[k] for k in names}


def equal(a,b):
    # JSON canonical representation distinguishes booleans from integers.
    return json.dumps(a,sort_keys=True,separators=(",",":")) == json.dumps(b,sort_keys=True,separators=(",",":"))


def extract(media,registry,grant_id,index,queue,out,*,include_fixtures=False,max_frames=MAX_FRAMES):
    req(type(max_frames) is int and 0<max_frames<=MAX_FRAMES and not out.exists(),"output exists or invalid frame budget")
    g=grant(registry,grant_id,include_fixtures)
    index_raw=read(index);queue_raw=read(queue)
    di,q=strict(index_raw),strict(queue_raw)
    req(isinstance(di,dict) and isinstance(q,dict),"expected JSON objects")
    fixture=g["dataset_class"]=="synthetic_fixture"
    req(di.get("schema_version")==INDEX and di.get("bridge_version")==VERSION and
        di.get("dataset_class")==g["dataset_class"] and di.get("asset_sha256")==g["asset_id"][7:]
        and di.get("decoder")==encoder_version() and di.get("basis")==("generated_fixture_pts" if fixture else "reviewed_explicit_pts")
        and di.get("timestamp_review_complete") is True
        and di.get("raster_encoding")=="leopard-canonical-ppm-rgb24/1","index not bound to exact grant, decoder or review")
    req(q.get("schema_version")==SCHEMA and q.get("kind")=="review_requests"
        and q.get("index_sha256")==digest(index_raw) and q.get("asset_sha256")==di["asset_sha256"]
        and q.get("purpose")==("generated_fixture" if fixture else "authorized_development")
        and isdigest(q.get("review_sha256")),"queue not bound to reviewed index")
    rows=di.get("rows")
    req(isinstance(rows,list) and 0<len(rows)<=max_frames,"invalid index rows")
    requested=q.get("requests")
    req(isinstance(requested,list) and 0<len(requested)<=10000,"invalid/empty request")
    pending={}
    by_id={}
    for i,r in enumerate(rows):
        f=f"f{i:08d}"
        req(isinstance(r,dict) and r.get("frame_id")==f and r.get("file")==f"frames/{f}.ppm"
            and r.get("timestamp_reviewed") is True and isinstance(r.get("timestamp_reviewer_id"),str)
            and bool(r["timestamp_reviewer_id"].strip()), "not a complete reviewed draft index")
        by_id[f]=r
    for r in requested:
        l=fields(r,QL);f=l["frame_id"]
        req(isinstance(f,str) and f in by_id and f not in pending
            and equal(l,fields(by_id[f],QL)),"aliased, missing or mismatched exact request")
        pending[f]=l
    with tempfile.TemporaryDirectory(prefix=".leopard-export-",dir=out.parent) as td:
        temp=Path(td);dest=temp/"result";dest.mkdir(mode=0o700);(dest/"frames").mkdir(mode=0o700)
        n=0;found=[]
        with snapshot(media,g,temp) as local:
            with closing(decoded(local,max_frames)) as frames:
                for row,raw in frames:
                    req(n<len(rows) and equal(row,fields(rows[n],LOC)),"decoded frame/index mismatch; reject whole export")
                    n+=1;f=row["frame_id"]
                    if f in pending:
                        target=dest/row["file"]
                        target.write_bytes(raw)
                        found.append(row)
        req(n==len(rows) and len(found)==len(pending),"frame count/request mismatch")
        req(grant(registry,grant_id,include_fixtures)==g,"grant changed before export")
        output_json(dest/"receipt.json",{"schema_version":VERSION,"asset_sha256":di["asset_sha256"],
            "index_sha256":digest(index_raw),"queue_sha256":digest(queue_raw),"decoder":di["decoder"],
            "dataset_class":g["dataset_class"],"frame_count_verified":n,
            "frames":found,"pixel_format":"rgb24 native","private_local_only":True,
            "gameplay_labels_produced":False})
        # Exclusively reserve the output directory only after all decoding
        # has validated. Existing user paths are never overwritten.
        out.mkdir(mode=0o700)
        # Receipt moved last: a partial filesystem failure cannot look
        # like a complete export. It contains no original media copy.
        (dest/"frames").rename(out/"frames")
        (dest/"receipt.json").rename(out/"receipt.json")
    return len(found)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for cmd in ("draft-index","export"):
        z=sub.add_parser(cmd)
        for k in ("media","registry","out"):z.add_argument("--"+k,type=Path,required=True)
        z.add_argument("--grant-id",required=True)
        z.add_argument("--include-fixtures",action="store_true")
        z.add_argument("--max-frames",type=int,default=MAX_FRAMES)
        if cmd=="export":
            for k in ("index","queue"):z.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    common=(a.media,a.registry,a.grant_id)
    kw={"include_fixtures":a.include_fixtures,"max_frames":a.max_frames}
    n=build_index(*common,a.out,**kw) if a.command=="draft-index" else extract(*common,a.index,a.queue,a.out,**kw)
    print(json.dumps({"operation":a.command,"count":n,"private_local_only":True}))


if __name__=="__main__":
    main()
