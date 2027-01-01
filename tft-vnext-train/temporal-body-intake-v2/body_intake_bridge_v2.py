"""Private exact native PPM→body-editor PNG intake; no rights/labels granted."""
import argparse
import hashlib
import io
import json
import os
import re
import sqlite3
import struct
import sys
import tempfile
import zlib
from fractions import Fraction
from pathlib import Path
from PIL import Image,__version__ as PIL_VERSION

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"temporal-native-frame-bridge-v2"))
import native_frame_bridge_v2 as b
sys.path.insert(0,str(ROOT/"entity-localization"/"body-training-contract-v2"))
import intake
import contract

VERSION="tftleopard-temporal-body-intake/2"
SHARD_VERSION="tftleopard-frame-shards/2"
PINS={"temporal-native-frame-bridge-v2/native_frame_bridge_v2.py":"345060fc2ce1c2e3241bb37a0424c7bfdd796a10188d06ead33f64f528fdc278",
      "entity-localization/body-training-contract-v2/intake.py":"0086ed8ffeb5c6d35df6422a75ee44f1e33b6e0c61ecc06ed2a3018716afb45a",
      "entity-localization/body-training-contract-v2/contract.py":"7441aabe6c7dbccaaee445850321588247e13e340f5315af07a520e33c579d8f"}
MAX_OCCURRENCES=10_000
MAX_TOTAL_BYTES=8*1024**3
MAX_PIXELS=16*1024**2
MAX_RASTER_BYTES=64*1024**2


def req(ok,msg):
    if not ok:raise ValueError(msg)


def pins():
    for name,expected in PINS.items():
        req(b.digest((ROOT/name).read_bytes())==expected,"immutable dependency differs: "+name)


def grant_evidence(registry,grant_id,fixtures):
    g=b.grant(registry,grant_id,fixtures)
    p=registry.resolve()
    with sqlite3.connect(p.as_uri()+"?mode=ro",uri=True) as conn:
        rec=conn.execute("SELECT record,revoked FROM grantlog WHERE id=?",(grant_id,)).fetchall()
    req(len(rec)==1 and rec[0][1] is None,"missing or revoked source grant")
    raw=rec[0][0].encode("utf-8");d=b.strict(raw)
    req(isinstance(d,dict) and d.get("grant_id")==grant_id and d.get("media_sha256")==g["asset_id"][7:]
        and d.get("dataset_class")==g["dataset_class"] and d.get("scopes")==g["scopes"] and
        d.get("source_id")==g["source_id"] and d.get("family_key")==g["family_key"],"grant evidence mismatch")
    return g,{"grant_id":grant_id,"record_sha256":b.digest(raw),"source_id":g["source_id"],
              "family_key":g["family_key"],"dataset_class":g["dataset_class"],
              "asset_sha256":g["asset_id"][7:],"evidence_reference":d.get("evidence_ref"),
              "evidence_sha256":d.get("evidence_sha256"),"local_analysis_scope_checked":True,
              "not_body_training_authorization":True}


def receipt_info(raw,expected,g):
    req(b.isdigest(expected) and b.digest(raw)==expected,"export receipt SHA mismatch")
    r=b.strict(raw)
    req(isinstance(r,dict) and r.get("private_local_only") is True and r.get("gameplay_labels_produced") is False,
        "expected exact private original frame export receipt")
    ver=r.get("schema_version")
    if ver==b.VERSION:
        asset=r.get("asset_sha256");cls=r.get("dataset_class")
        req(b.isdigest(r.get("index_sha256")) and b.isdigest(r.get("queue_sha256")),"missing export binding")
    elif ver==SHARD_VERSION:
        meta=r.get("asset") or {};asset=meta.get("asset_sha256");cls=meta.get("dataset_class")
        req(b.isdigest(r.get("draft_manifest_sha256")) and isinstance(r.get("selections"),list) and r["selections"]
            and r.get("scope")=="complete_returned_decoder_stream_only","missing shard export binding")
        for x in r["selections"]:
            req(isinstance(x,dict) and b.isdigest(x.get("reviewed_index_sha256")) and b.isdigest(x.get("queue_sha256")),
                "invalid shard review binding")
    else:raise ValueError("unsupported original export receipt")
    req(asset==g["asset_id"][7:] and cls==g["dataset_class"],"receipt/grant source or dataset class mismatch")
    frames=r.get("frames");n=r.get("frame_count_verified")
    req(isinstance(frames,list) and 0<len(frames)<=MAX_OCCURRENCES and type(n)is int and n>=len(frames),"invalid verified frame counts")
    prev=None;prev_id=-1;seen=set()
    for row in frames:
        l=b.fields(row,b.LOC);f=l["frame_id"];pts=l["pts"];tb=l["time_base"];size=l["frame_size"]
        req(isinstance(f,str) and re.fullmatch("f[0-9]{8}",f) and f not in seen and int(f[1:])>prev_id
            and int(f[1:])<n and l["file"]==f"frames/{f}.ppm" and b.isdigest(l["source_sha256"]),"invalid frame locator")
        req(type(pts)is int and -(2**63)<=pts<2**63 and isinstance(tb,list) and len(tb)==2
            and all(type(v)is int and 0<v<2**32 for v in tb),"invalid explicit PTS/time base")
        t=pts*Fraction(*tb);req(prev is None or prev<t,"non-increasing frame PTS")
        req(isinstance(size,list) and len(size)==2 and all(type(v)is int and v>0 for v in size)
            and size[0]*size[1]<=MAX_PIXELS,"native dimension limit")
        prev=t;prev_id=int(f[1:]);seen.add(f)
    return r,frames


def ppm_pixels(root,row):
    path=root/row["file"]
    req(path.is_file() and not path.is_symlink() and not (root/"frames").is_symlink()
        and path.resolve().is_relative_to(root.resolve()),"frame missing or path outside export")
    raw=contract.read_bounded(path,MAX_RASTER_BYTES)
    req(b.digest(raw)==row["source_sha256"],"PPM encoded bytes differ from receipt")
    w,h=row["frame_size"];header=f"P6\n{w} {h}\n255\n".encode("ascii")
    req(raw.startswith(header) and len(raw)==len(header)+3*w*h,"not exact canonical PPM raster")
    return raw[len(header):],len(raw)


def png_bytes(rgb,size):
    im=Image.frombytes("RGB",tuple(size),rgb);sink=io.BytesIO()
    im.save(sink,format="PNG",optimize=False,compress_level=6)
    raw=sink.getvalue()
    # Check this encoder did not add orientation, metadata, color profile,
    # transparency, animation, extra trailing bytes or altered RGB.
    req(raw.startswith(b"\x89PNG\r\n\x1a\n"),"invalid PNG signature")
    chunks=[];i=8
    while i<len(raw):
        req(i+12<=len(raw),"truncated PNG")
        n=struct.unpack(">I",raw[i:i+4])[0];name=raw[i+4:i+8];j=i+12+n
        req(j<=len(raw) and name in (b"IHDR",b"IDAT",b"IEND"),"unexpected PNG chunk")
        content=raw[i+8:i+8+n];crc=struct.unpack(">I",raw[i+8+n:j])[0]
        req(zlib.crc32(name+content)==crc,"PNG CRC mismatch")
        if name==b"IHDR":req(n==13 and struct.unpack(">IIBBBBB",content)==(*size,8,2,0,0,0),"PNG not native static RGB24")
        chunks.append(name);i=j
        if name==b"IEND":req(n==0 and i==len(raw),"trailing PNG bytes");break
    req(chunks and chunks[0]==b"IHDR" and chunks[-1]==b"IEND" and all(x==b"IDAT" for x in chunks[1:-1])
        and len(chunks)>=3,"invalid metadata-free PNG structure")
    with Image.open(io.BytesIO(raw)) as check:
        req(check.mode=="RGB" and list(check.size)==size and getattr(check,"n_frames",1)==1 and check.tobytes()==rgb,
            "lossless native pixel verification failed")
    return raw


def create(receipt,expected_receipt_sha,registry,grant_id,out,*,creator,match,duplicate_family,include_fixtures=False):
    pins()
    req(not out.exists() and all(contract.text(x) for x in (creator,match,duplicate_family)),"new output and explicit group assertions required")
    req(receipt.is_file() and not receipt.is_symlink() and receipt.name=="receipt.json","exact frame export receipt required")
    g,ge=grant_evidence(registry,grant_id,include_fixtures)
    raw=b.read(receipt);r,frames=receipt_info(raw,expected_receipt_sha,g)
    parent=receipt.parent
    with tempfile.TemporaryDirectory(prefix=".leopard-body-intake-",dir=out.parent) as td:
        temp=Path(td);stage=temp/"result";stage.mkdir(mode=0o700);(stage/"images").mkdir(mode=0o700)
        unique={};links=[];used=0;written=0
        for row in frames:
            rgb,n=ppm_pixels(parent,row);used+=n;req(used<=MAX_TOTAL_BYTES,"input raster budget exceeded")
            data=png_bytes(rgb,row["frame_size"])
            req(len(data)<=MAX_RASTER_BYTES,"encoded PNG exceeds body intake bound")
            ppmsha=row["source_sha256"];pngsha=b.digest(data);rgbsha=b.digest(rgb)
            name=f"images/{pngsha}.png"
            previous=unique.get(ppmsha)
            if previous:
                req(previous==(name,pngsha,rgbsha) and (stage/name).read_bytes()==data,"repeated raster differs")
            else:
                req(not (stage/name).exists(),"distinct original raster mapped to duplicate PNG")
                written+=len(data);req(written<=MAX_TOTAL_BYTES,"output raster budget exceeded")
                with (stage/name).open("xb") as f:os.fchmod(f.fileno(),0o600);f.write(data)
                unique[ppmsha]=(name,pngsha,rgbsha)
            links.append({"original":b.fields(row,b.LOC),"native_rgb24_sha256":rgbsha,"png_sha256":pngsha,"png_file":name})
        doc=intake.draft(stage,[x[0] for x in unique.values()],creator=creator,
            recording="video-sha256-"+g["asset_id"][7:],match=match,duplicate_family=duplicate_family,
            partition="diagnostic_only")
        by_sha={z["sha256"]:z for z in doc["sources"]}
        for link in links:
            src=by_sha[link["png_sha256"]]
            req(src["partition"]=="diagnostic_only" and src["rights"]["training_allowed"] is False
                and src["rights"]["redistribute_allowed"] is False and src["review_status"]=="unreviewed",
                "existing intake helper granted unexpected scope")
            link["intake_source_id"]=src["id"]
        b.output_json(stage/"intake.json",doc)
        with (stage/"source-export-receipt.json").open("xb") as f:os.fchmod(f.fileno(),0o600);f.write(raw)
        req(grant_evidence(registry,grant_id,include_fixtures)==(g,ge),"source grant changed before intake output")
        b.output_json(stage/"link-receipt.json",{"schema_version":VERSION,"source_export_sha256":expected_receipt_sha,
            "source_export_schema":r["schema_version"],"source_export_copy":"source-export-receipt.json",
            "source_grant_evidence":ge,"same_grant_as_original_export_asserted":False,
            "intake_file":"intake.json","intake_sha256":b.digest((stage/"intake.json").read_bytes()),
            "encoder":{"pillow":PIL_VERSION,"zlib_runtime":zlib.ZLIB_RUNTIME_VERSION,
                       "format":"PNG RGB24 no metadata, optimize=false, compress_level=6"},
            "occurrence_count":len(links),"unique_raster_count":len(unique),"links":links,
            "private_local_only":True,"training_admitted":0,"human_review_produced":False})
        out.mkdir(mode=0o700)
        for item in ("images","intake.json","source-export-receipt.json","link-receipt.json"):
            (stage/item).rename(out/item)
    return {"occurrences":len(links),"diagnostic_unique_rasters":len(unique),"training_admitted":0}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ("receipt","registry","out"):cli.add_argument("--"+k,type=Path,required=True)
    for k in ("receipt-sha256","grant-id","creator","match","duplicate-family"):cli.add_argument("--"+k,required=True)
    cli.add_argument("--include-fixtures",action="store_true");a=cli.parse_args()
    print(json.dumps(create(a.receipt,a.receipt_sha256,a.registry,a.grant_id,a.out,creator=a.creator,
        match=a.match,duplicate_family=a.duplicate_family,include_fixtures=a.include_fixtures)))


if __name__=="__main__":main()
