"""Opt-in board export content identity; preserves legacy evidence identifiers."""
from copy import deepcopy
from hashlib import sha256
import json
from export_positions import VERSION, export_position_records
from still_contract import validate

def require(ok,msg):
    if not ok: raise ValueError(msg)

def bind_content(doc,atlas):
    """Link complete emitted position and Atlas payloads; no new source validation."""
    idx=validate(atlas)
    require(type(doc) is dict and set(doc)=={"frame","slots","body_observations","panel_body_interface"},"position document shape")
    frame=doc["frame"]
    require(type(frame) is dict and frame.get("schema_version")==VERSION and frame.get("record_type")=="still_position_frame","position frame version")
    require(frame.get("atlas_release_id")==atlas["release_id"],"cross-release link mismatch")
    sid=frame.get("still_id"); source=frame.get("atlas_source_id"); sh=frame.get("source_sha256")
    require(set(idx["stills"])=={sid} and set(idx["sources"])=={source},"one exact source and still required")
    s=idx["stills"][sid]
    require(s["source_id"]==source and idx["sources"][source]["sha256"]==sh and [s["width"],s["height"]]==frame.get("frame_size") and s["viewport_xyxy_px"]==frame.get("viewport_xyxy_px"),"frame/source coordinates mismatch")
    require(type(doc["panel_body_interface"]) is dict and set(doc["panel_body_interface"])=={"frame","geometry","review_records"},"panel bridge shape")
    for key in ("frame","geometry"):
        p=doc["panel_body_interface"][key]
        require(type(p) is dict and p.get("source_sha256")==sh and p.get("frame_size")==frame["frame_size"],"panel bridge source mismatch")
    require(frame.get("match_id") is None and frame.get("frame_timestamp") is None,"unexpected temporal scope")
    for key,record_type,target,link in (
        ("slots","slot_position","claims","atlas_claim_id"),
        ("body_observations","body_observation","evidence","atlas_evidence_id")):
        require(type(doc[key]) is list,"position collection shape")
        for r in doc[key]:
            require(type(r) is dict and r.get("record_type")==record_type and r.get("source_sha256")==sh and r.get("still_id")==sid,"position row source mismatch")
            ref=r.get(link); sub=r.get("atlas_subject_id")
            require(ref in idx[target] and sub in idx["subjects"] and idx[target][ref]["still_id"]==sid and idx["subjects"][sub]["still_id"]==sid,"broken position evidence link")
            if key=="slots":
                c=idx["claims"][ref]
                require(c["subject_id"]==sub and c["field"]=="slot.occupied","slot claim link mismatch")
    p,a=deepcopy(doc),deepcopy(atlas)
    del p["frame"]["atlas_release_id"]; del a["release_id"]
    body={"schema":"tft-position-content-binding/1","position":p,"atlas":a}
    digest=sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")).hexdigest()
    rid="release_"+digest[:24]
    p["frame"]["atlas_release_id"]=a["release_id"]=rid
    validate(a)
    return p,a,{"schema":body["schema"],"release_id":rid,"payload_sha256":digest}

def export_content_bound(*args,**kwargs):
    return bind_content(*export_position_records(*args,**kwargs))
