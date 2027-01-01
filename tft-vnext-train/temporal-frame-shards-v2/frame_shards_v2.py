"""Bounded, source-bound draft shards and batched native frame review export."""
import argparse
import hashlib
import json
import sys
import tempfile
from contextlib import closing
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"temporal-native-frame-bridge-v2"))
import native_frame_bridge_v2 as b

VERSION="tftleopard-frame-shards/2"
BRIDGE_PIN="345060fc2ce1c2e3241bb37a0424c7bfdd796a10188d06ead33f64f528fdc278"
MAX_TOTAL=1_200_000
MAX_CHUNK=20_000
MAX_SHARDS=2000
MAX_SELECTIONS=64
MAX_REQUESTS=10_000
MAX_EXPORT_BYTES=8*1024**3


def req(ok,msg):
    if not ok:raise ValueError(msg)


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def locator_hash(rows):
    h=hashlib.sha256()
    for r in rows:h.update(canonical(b.fields(r,b.LOC))+b"\n")
    return h.hexdigest()


def base(g):
    req(b.digest(Path(b.__file__).read_bytes())==BRIDGE_PIN,"frozen bridge source differs")
    return {"schema_version":b.INDEX,"shard_version":VERSION,
            "asset_sha256":g["asset_id"][7:],"dataset_class":g["dataset_class"],
            "basis":"generated_fixture_pts" if g["dataset_class"]=="synthetic_fixture" else "reviewed_explicit_pts",
            "decoder":b.encoder_version(),"raster_encoding":"leopard-canonical-ppm-rgb24/1"}


def chunk_id(i):
    return f"chunk-{i:04d}"


def limits(chunk_frames,max_total):
    req(type(chunk_frames)is int and 1<=chunk_frames<=MAX_CHUNK and type(max_total)is int
        and 1<=max_total<=MAX_TOTAL,"frame limits invalid")


def build(media,registry,grant_id,out,*,include_fixtures=False,chunk_frames=MAX_CHUNK,max_total=MAX_TOTAL):
    limits(chunk_frames,max_total);req(not out.exists(),"output already exists")
    g=b.grant(registry,grant_id,include_fixtures)
    meta=base(g)
    with tempfile.TemporaryDirectory(prefix=".leopard-shards-",dir=out.parent) as td:
        temp=Path(td);save=temp/"indices";save.mkdir(mode=0o700)
        manifest={"schema_version":VERSION,"asset":meta,"chunk_frames":chunk_frames,
                  "scope":"complete_returned_decoder_stream_only","total_frames":0,"chunks":[]}
        rows=[]
        def flush():
            if not rows:return
            k=len(manifest["chunks"])
            req(k<MAX_SHARDS,"shard count limit exceeded")
            name=chunk_id(k);path=save/(name+".json")
            start=manifest["total_frames"];end=start+len(rows)
            index=dict(meta,chunk_id=name,first_ordinal=start,end_ordinal_exclusive=end,
                       timestamp_review_complete=False,rows=rows)
            b.output_json(path,index)
            entry={"chunk_id":name,"file":path.name,"first_ordinal":start,
                   "end_ordinal_exclusive":end,"draft_sha256":b.digest(path.read_bytes()),
                   "locator_sha256":locator_hash(rows)}
            manifest["chunks"].append(entry);manifest["total_frames"]=end
            rows.clear()
        with b.snapshot(media,g,temp) as local, closing(b.decoded(local,max_total)) as it:
            for row,_ in it:
                row.update(timestamp_reviewed=False,timestamp_reviewer_id=None,context={"reviewed":False})
                rows.append(row)
                if len(rows)==chunk_frames:flush()
        flush()
        req(manifest["chunks"],"no decoded frames")
        req(b.grant(registry,grant_id,include_fixtures)==g,"grant changed before draft installation")
        b.output_json(save/"manifest.json",manifest)
        # Exclusive new directory; master moved last so incomplete
        # installation never resembles a complete inventory.
        out.mkdir(mode=0o700)
        for e in manifest["chunks"]:(save/e["file"]).rename(out/e["file"])
        (save/"manifest.json").rename(out/"manifest.json")
    return manifest["total_frames"],len(manifest["chunks"])


def load_manifest(path,meta):
    raw=b.read(path);m=b.strict(raw)
    req(isinstance(m,dict) and m.get("schema_version")==VERSION and b.equal(m.get("asset"),meta)
        and m.get("scope")=="complete_returned_decoder_stream_only","master source/decoder mismatch")
    size=m.get("chunk_frames");total=m.get("total_frames");limits(size,total)
    chunks=m.get("chunks")
    req(isinstance(chunks,list) and 1<=len(chunks)<=MAX_SHARDS,"invalid chunk inventory")
    pos=0
    for i,e in enumerate(chunks):
        req(isinstance(e,dict),"invalid chunk")
        name=chunk_id(i);end=e.get("end_ordinal_exclusive")
        req(e.get("chunk_id")==name and e.get("file")==name+".json"
            and type(e.get("first_ordinal"))is int and e["first_ordinal"]==pos and type(end)is int
            and 1<=end-pos<=size and (i==len(chunks)-1 or end-pos==size)
            and b.isdigest(e.get("draft_sha256")) and b.isdigest(e.get("locator_sha256")),"invalid chunk span/reference")
        pos=end
    req(pos==total,"manifest count mismatch")
    return raw,m


def validate_index(index,entry,meta,*,reviewed):
    req(isinstance(index,dict) and all(k in index and b.equal(index[k],v) for k,v in meta.items())
        and all(k in index and b.equal(index[k],entry[k]) for k in ("chunk_id","first_ordinal","end_ordinal_exclusive")),
        "index source/chunk mismatch")
    req(index.get("timestamp_review_complete") is reviewed,"index review state mismatch")
    rows=index.get("rows")
    start=entry["first_ordinal"];end=entry["end_ordinal_exclusive"]
    req(isinstance(rows,list) and len(rows)==end-start,"chunk row count mismatch")
    for i,r in enumerate(rows,start):
        l=b.fields(r,b.LOC);name=f"f{i:08d}"
        req(l["frame_id"]==name and l["file"]==f"frames/{name}.ppm" and r.get("timestamp_reviewed") is reviewed,
            "wrong frame locator or unreviewed timestamp")
        if reviewed:
            req(isinstance(r.get("timestamp_reviewer_id"),str) and bool(r["timestamp_reviewer_id"].strip()),
                "timestamp reviewer required")
    req(locator_hash(rows)==entry["locator_sha256"],"reviewed or draft locators differ from master")
    return rows


def requests(pairs,chunks,meta):
    req(isinstance(pairs,list) and 1<=len(pairs)<=MAX_SELECTIONS,"invalid batch selection size")
    found={};audit=[];selected=set();by_chunk={c["chunk_id"]:c for c in chunks}
    for index_path,queue_path in pairs:
        ri=b.read(index_path);rq=b.read(queue_path);idx=b.strict(ri);q=b.strict(rq)
        name=idx.get("chunk_id") if isinstance(idx,dict) else None
        req(isinstance(name,str) and name in by_chunk and name not in selected,"unknown/duplicate selected chunk")
        rows=validate_index(idx,by_chunk[name],meta,reviewed=True)
        mapping={r["frame_id"]:r for r in rows}
        req(isinstance(q,dict) and q.get("schema_version")==b.SCHEMA and q.get("kind")=="review_requests"
            and q.get("index_sha256")==b.digest(ri) and q.get("asset_sha256")==meta["asset_sha256"]
            and q.get("purpose")==("generated_fixture" if meta["dataset_class"]=="synthetic_fixture" else "authorized_development")
            and b.isdigest(q.get("review_sha256")),"queue not bound to selected reviewed chunk")
        rr=q.get("requests")
        req(isinstance(rr,list) and 1<=len(rr)<=MAX_REQUESTS-len(found),"invalid request count")
        for r in rr:
            loc=b.fields(r,b.QL);f=loc["frame_id"]
            req(isinstance(f,str) and f in mapping and f not in found and b.equal(loc,b.fields(mapping[f],b.QL)),
                "unknown or duplicated request locator")
            found[f]=loc
        audit.append({"chunk_id":name,"reviewed_index_sha256":b.digest(ri),"queue_sha256":b.digest(rq)})
        selected.add(name)
    return found,audit


def export(media,registry,grant_id,manifest_path,pairs,out,*,include_fixtures=False):
    req(not out.exists(),"output exists")
    g=b.grant(registry,grant_id,include_fixtures);meta=base(g)
    raw,m=load_manifest(manifest_path,meta);chunks=m["chunks"]
    pending,audit=requests(pairs,chunks,meta)
    with tempfile.TemporaryDirectory(prefix=".leopard-shard-export-",dir=out.parent) as td:
        temp=Path(td);dest=temp/"result";dest.mkdir(mode=0o700);(dest/"frames").mkdir(mode=0o700)
        found=[];used=0;n=0
        with b.snapshot(media,g,temp) as local,closing(b.decoded(local,m["total_frames"])) as it:
            for e in chunks:
                path=manifest_path.parent/e["file"]
                # Draft names are derived by ordinal; refuse symlink redirection.
                req(not path.is_symlink() and path.is_file(),"missing exact draft")
                dr=b.read(path)
                req(b.digest(dr)==e["draft_sha256"],"draft hash differs from master")
                rows=validate_index(b.strict(dr),e,meta,reviewed=False)
                for expected in rows:
                    result=next(it,None)
                    req(result is not None,"decode ended before master")
                    row,pixels=result
                    req(b.equal(row,b.fields(expected,b.LOC)),"source replay differs from draft locator")
                    n+=1;f=row["frame_id"]
                    if f in pending:
                        req(b.equal(pending[f],b.fields(row,b.QL)),"requested locator changed")
                        used+=len(pixels);req(used<=MAX_EXPORT_BYTES,"private export byte limit exceeded")
                        (dest/row["file"]).write_bytes(pixels);found.append(row)
            req(next(it,None) is None and n==m["total_frames"] and len(found)==len(pending),
                "full returned stream/request count mismatch")
        req(b.grant(registry,grant_id,include_fixtures)==g,"grant changed before export")
        b.output_json(dest/"receipt.json",{"schema_version":VERSION,"asset":meta,
            "draft_manifest_sha256":b.digest(raw),"scope":"complete_returned_decoder_stream_only",
            "frame_count_verified":n,"selections":audit,"frames":found,
            "private_local_only":True,"gameplay_labels_produced":False})
        out.mkdir(mode=0o700)
        (dest/"frames").rename(out/"frames");(dest/"receipt.json").rename(out/"receipt.json")
    return len(found)


def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for name in ("draft-shards","batch-export"):
        a=s.add_parser(name)
        for k in ("media","registry","out"):a.add_argument("--"+k,type=Path,required=True)
        a.add_argument("--grant-id",required=True);a.add_argument("--include-fixtures",action="store_true")
        if name=="draft-shards":
            a.add_argument("--chunk-frames",type=int,default=MAX_CHUNK);a.add_argument("--max-total",type=int,default=MAX_TOTAL)
        else:
            a.add_argument("--manifest",type=Path,required=True)
            a.add_argument("--pair",action="append",nargs=2,metavar=("REVIEWED_INDEX","QUEUE"),type=Path,required=True)
    a=p.parse_args();common=(a.media,a.registry,a.grant_id)
    kwargs={"include_fixtures":a.include_fixtures}
    if a.cmd=="draft-shards":
        n,k=build(*common,a.out,chunk_frames=a.chunk_frames,max_total=a.max_total,**kwargs)
        result={"frames":n,"draft_chunks":k}
    else:result={"requested_frames_exported":export(*common,a.manifest,a.pair,a.out,**kwargs)}
    print(json.dumps(dict(result,private_local_only=True)))


if __name__=="__main__":main()
