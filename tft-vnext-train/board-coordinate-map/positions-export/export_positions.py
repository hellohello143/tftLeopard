#!/usr/bin/env python3
"""Offline source-bound TFT positional JSON/JSONL and Atlas still evidence export."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys

from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/"arena-registration"),
              str(HERE.parents[1]/"still-evidence-atlas")]
from board_coordinates import (ALIGNMENTS, PHASE_KINDS, VIEW_KINDS, map_frame,
                               observations_from_detector_hints, require, valid_digest)
from arena_registration import load_reference, read_image, register
from occupancy_view import occupancy_view
from still_builder import Builder, ident
from still_store import build


VERSION="tft-position-evidence-export/0.1.0"
REVIEW="reviewed_exact_source_pixels"


def canon(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)


def hashed(value):
    return hashlib.sha256(canon(value).encode()).hexdigest()


def decode_raster(path):
    data=Path(path).read_bytes()
    with Image.open(io.BytesIO(data)) as img:
        return hashlib.sha256(data).hexdigest(),img.convert("RGB")


def bind(doc,sha,dims,name):
    require(isinstance(doc,dict) and doc.get("source_sha256")==sha
            and doc.get("frame_size")==list(dims),f"{name} is not bound to exact source raster")


def box(raw,dims):
    require(isinstance(raw,(list,tuple)) and len(raw)==4 and all(type(x) is int for x in raw)
            and 0<=raw[0]<raw[2]<=dims[0] and 0<=raw[1]<raw[3]<=dims[1],
            "invalid integer half-open source evidence ROI")
    return list(raw)


def envelope(poly,dims):
    if not poly:
        return None
    x,y=zip(*poly)
    m=[max(0,math.floor(min(x))),max(0,math.floor(min(y))),
       min(dims[0],math.ceil(max(x))),min(dims[1],math.ceil(max(y)))]
    return m if m[0]<m[2] and m[1]<m[3] else None


def roi(img,shape,expected=None):
    b=box(shape,img.size)
    h=hashlib.sha256(img.crop(tuple(b)).tobytes()).hexdigest()
    require(expected is None or expected==h,"recorded source ROI digest mismatch")
    return b,h


def scene_context(image,sha,doc):
    state={"view":"unknown","phase":"unknown","owner_alignment":"unknown",
           "viewed_owner_id":None}
    if doc is None:
        return state,{}
    bind(doc,sha,image.size,"scene evidence")
    fields=doc.get("fields")
    require(isinstance(fields,dict) and set(fields)<=set(state),"invalid scene fields")
    evidence={}
    for field,row in sorted(fields.items()):
        value=row.get("value")
        allowed={"view":VIEW_KINDS,"phase":PHASE_KINDS,"owner_alignment":ALIGNMENTS}.get(field)
        require(isinstance(value,str) and value and (allowed is None or value in allowed),
                "invalid scene field value")
        require(row.get("review_status")==REVIEW and isinstance(row.get("reviewer_id"),str)
                and row["reviewer_id"] and isinstance(row.get("note"),str) and row["note"],
                "scene value requires local review and visible source evidence")
        b,h=roi(image,row.get("bbox_xyxy_px"),row.get("roi_rgb_sha256"))
        state[field]=value
        evidence[field]=dict(bbox_xyxy_px=b,roi_rgb_sha256=h,reviewer_id=row["reviewer_id"],
                             note=row["note"],value=value)
    if state["owner_alignment"]!="unknown":
        require(state["view"]!="unknown","owner orientation cannot come from geometry alone")
    if state["viewed_owner_id"] is not None:
        require(state["view"]!="unknown","owner reference requires reviewed view")
    return state,evidence


def reviewed_contacts(image,sha,doc):
    if doc is None:
        return [],{}
    bind(doc,sha,image.size,"reviewed contact document")
    require(isinstance(doc.get("observations"),list),"review documents need observations")
    out=[]
    reviewed={}
    for x in doc["observations"]:
        require(isinstance(x,dict) and x.get("review_status")==REVIEW
                and isinstance(x.get("reviewer_id"),str) and x["reviewer_id"],
                "contact needs direct local review")
        k=x.get("observation_id")
        require(isinstance(k,str) and k and k not in reviewed,"duplicate or empty reviewed observation ID")
        require(x.get("anchor_kind") in ("reviewed_contact","reviewed_occupied_hex_center"),
                "body-box geometry cannot be labelled reviewed contact")
        b,h=roi(image,x.get("evidence_bbox_xyxy_px"),x.get("roi_rgb_sha256"))
        point=x.get("point_xy_px")
        require(isinstance(point,(list,tuple)) and len(point)==2 and b[0]<=point[0]<b[2]
                and b[1]<=point[1]<b[3], "contact point outside reviewed source ROI")
        require(x.get("contact_visible")!="yes" or x.get("body_visible_verified") is True,
                "visible contact requires reviewed visible body")
        y={key:x[key] for key in ("observation_id","point_xy_px","uncertainty_px","anchor_kind",
           "contact_visible","motion_state","region_hint","actor_kind","actor_is_viewed_owner_unit",
           "bbox_xyxy_px") if key in x}
        if "bbox_xyxy_px" in y:
            box(y["bbox_xyxy_px"],image.size)
        y.update(source_sha256=sha,frame_size=list(image.size))
        out.append(y)
        reviewed[k]=dict(bbox_xyxy_px=b,roi_rgb_sha256=h,reviewer_id=x["reviewer_id"],
                         body_visible_verified=x.get("body_visible_verified") is True)
    return out, reviewed


def export_position_records(image,sha,*,profile=None,reference=None,query_viewport=None,
                            hints,scene=None,review=None,source_family,private=True):
    """Programmatic exact-raster export; raster SHA must be verified by the caller."""
    require(valid_digest(sha) and isinstance(source_family,str) and bool(source_family.strip()),
            "source-family key and SHA are required")
    require((profile is None)!=(reference is None),"select manual or registered geometry")
    dims=list(image.size)
    ctx,ctx_ev=scene_context(image,sha,scene)
    observations=observations_from_detector_hints(hints,sha,dims)
    manual,manual_proof=reviewed_contacts(image,sha,review)
    obs=observations+manual
    require(len({x["observation_id"] for x in obs})==len(obs),"detector/review observation IDs collide")
    if profile is not None:
        # A geometric calibration does not authorize copying its scene/owner flags.
        geometry=map_frame(dict(profile,view=ctx["view"],phase=ctx["phase"],
                        owner_alignment=ctx["owner_alignment"],
                        orientation_reviewed=ctx["owner_alignment"]!="unknown"),sha,dims,obs)
        base=geometry
        support=geometry.get("calibration")
        benches=geometry["bench_geometry"]
        mode="reviewed_source_calibration"
        digest=hashed(profile)
    else:
        geometry=register(reference,image.convert("L"),sha,query_viewport,obs)
        support=geometry.get("geometry")
        benches=support["bench_geometry"] if support else []
        mode="automatic_reference_registration"
        digest=reference.profile_sha
        base={"source_sha256":sha,"frame_size":dims,"view":ctx["view"],"phase":ctx["phase"],
              "owner_alignment":"unknown","calibration_status":geometry["geometry_status"],
              "positions":geometry["positions"]}
    occ=occupancy_view(geometry)
    cfg=hashed(dict(version=VERSION,mode=mode,calibration_sha256=digest,context=ctx,scene=ctx_ev,
                    observation_ids=[x["observation_id"] for x in obs],hints_hash=hashed(hints),
                    reviewed_hash=hashed(review) if review is not None else None))
    a=Builder(private,"Still-local positional evidence "+sha[:16]+"/"+cfg[:16])
    require(all(float(x).is_integer() for x in geometry["viewport_xyxy_px"]),
            "Atlas export requires integer raster viewport boundaries")
    viewport=[int(x) for x in geometry["viewport_xyxy_px"]]
    atlas_view={"own":"own","scouted":"scout","spectator":"observer","unknown":"unknown"}[ctx["view"]]
    still=a.still(sha=sha,locator="sha256:"+sha,group_key=source_family,
                  width=dims[0],height=dims[1],viewport=viewport,verified=True,
                  view_role=atlas_view,view_status=("verified_visible_context" if atlas_view!="unknown" else "unknown"),
                  view_box=ctx_ev["view"]["bbox_xyxy_px"] if atlas_view!="unknown" else None,
                  note="Only retrospective still-local pixel evidence; no match, exact capture patch or clock supplied.")
    sid=a.idx["stills"][still]["source_id"]
    context_ids={}
    for fld,x in ctx_ev.items():
        context_ids[fld]=a.evidence(still,"visible_pixels","scene:"+fld,x["note"],
                                   x["bbox_xyxy_px"],x["roi_rgb_sha256"],"raw_rgb")
        if fld=="view" and atlas_view!="unknown":
            a.metadata(still,"view_role",context_ids[fld])
    calibration_ev=a.evidence(still,"geometry_reference","calibration-sha256:"+digest,
                              "Local calibrated geometry only; no identity or occupancy from geometry alone.")
    run=a.run("board-position-geometry",VERSION,cfg)
    prim_reviewer=ident("reviewer","board-position-evidence-review")
    pos=[]
    by_proof={}
    body_reviews={}
    for x in geometry["positions"]:
        k=x["observation_id"]
        proof=manual_proof.get(k)
        subject=a.subject(still,"unit_body","position-observation:"+k)
        if proof:
            ev=a.evidence(still,"visible_pixels","contact:"+k,"Direct local reviewed point evidence.",
                          proof["bbox_xyxy_px"],proof["roi_rgb_sha256"],"raw_rgb")
            body_reviews[k]=dict(source_sha256=sha,body_review_verified=proof["body_visible_verified"],
                                 body_review_id=ev,visible=proof["body_visible_verified"],
                                 owner_id=ctx["viewed_owner_id"] if next(y for y in manual if y["observation_id"]==k).get("actor_is_viewed_owner_unit") is True else None)
        elif x["bbox_xyxy_px"] is not None:
            b=envelope([(x["bbox_xyxy_px"][0],x["bbox_xyxy_px"][1]),
                        (x["bbox_xyxy_px"][2],x["bbox_xyxy_px"][3])],dims)
            b,rh=roi(image,b)
            ev=a.evidence(still,"geometry_reference","detector:"+k,
                          "Unreviewed detector XYXY and approximate bottom-center; expressly not verified foot.",
                          b,rh,"raw_rgb")
            a.claim(still,subject,"geometry.body","machine_prediction","ambiguous","machine_only",
                    run=run,evidence=[ev],candidates=[dict(value=b,score_kind="rank_only")])
        else:
            ev=a.evidence(still,"review_note","observation:"+k,"No visible supported detector footprint.")
        by_proof[k]=ev
        pos.append(dict(record_type="body_observation",source_sha256=sha,still_id=still,
                        atlas_subject_id=subject,atlas_evidence_id=ev,**x))

    polygons={}
    for q in support["cells"] if support else []:
        polygons[("board",q["screen_row"],q["screen_col"])]=q["polygon_px"]
    for q in benches:
        polygons[(q["region"],q["screen_slot"])]=q["polygon_px"]
    cells=[]
    for row in occ["board"]+occ["bench"]:
        key=(row["region"],*row["screen_rc"]) if row["region"]=="board" else (row["region"],row["screen_slot"])
        name=":".join(map(str,key))
        region_kind="board_region" if key[0]=="board" else "bench_region"
        sub=a.subject(still,region_kind,name)
        polygon=polygons[key]
        b=envelope(polygon,dims)
        b,rh=roi(image,b) if b else (None,None)
        tile=a.evidence(still,"geometry_reference","tile:"+name,
                        "Candidate or reviewed projected tile footprint; footprint alone never implies occupancy.",
                        b,rh,"raw_rgb" if rh else None)
        certain=row["planning_occupancy_observation_ids"]
        status="possible" if row["occupancy"]!="unknown" else "unknown"
        evidence=[tile,calibration_ev]
        evidence.extend(by_proof[k] for k in row["candidate_observation_ids"] if k in by_proof)
        if certain and profile is not None:
            require(len(certain)==1 and ctx["phase"]=="planning" and ctx["owner_alignment"]!="unknown"
                    and all(k in context_ids for k in ("phase","view","owner_alignment"))
                    and certain[0] in manual_proof,
                    "confirmation requires exact-source contact, reviewed phase and owner evidence")
            evidence.extend([by_proof[certain[0]],*context_ids.values()])
            status="confirmed"
            rkey=ident("reviewer",manual_proof[certain[0]]["reviewer_id"])
            claim=a.claim(still,sub,"slot.occupied","manual_label","known","visible_pixels",
                          value=True,reviewer=rkey,evidence=list(dict.fromkeys(evidence)),
                          note="Local reviewed stationary observed contact mapped under exact-source calibration and separately reviewed scene/owner orientation.")
        elif status=="possible":
            claim=a.claim(still,sub,"slot.occupied","machine_prediction","ambiguous","machine_only",
                          run=run,evidence=list(dict.fromkeys(evidence)),
                          candidates=[dict(value=True,score_kind="rank_only")],
                          note="Possible contact under the cited geometry; not a known occupant, owner, identity or empty cell.")
        else:
            claim=a.claim(still,sub,"slot.occupied","source_context","unknown","source_context",
                          reviewer=prim_reviewer,evidence=list(dict.fromkeys(evidence)),
                          note="No verified occupancy. Unknown is not empty.")
        cells.append(dict(record_type="slot_position",source_sha256=sha,still_id=still,
                          status=status,occupied=True if status=="confirmed" else None,
                          atlas_claim_id=claim,atlas_subject_id=sub,polygon_px=polygon,**row))
    atlas=a.finish()
    frame=dict(record_type="still_position_frame",schema_version=VERSION,source_sha256=sha,
               frame_size=dims,viewport_xyxy_px=viewport,still_id=still,atlas_source_id=sid,
               atlas_release_id=atlas["release_id"],geometry_method=mode,geometry_profile_sha256=digest,
               geometry_status=base["calibration_status"],scene=ctx,scene_evidence_ids=context_ids,
               calibration_evidence_id=calibration_ev,match_id=None,frame_timestamp=None)
    pf=dict(source_sha256=sha,frame_size=dims,view=ctx["view"],phase=ctx["phase"],
            context_verified=False,viewed_owner_id=ctx["viewed_owner_id"],
            context_evidence_id=context_ids.get("view"),patch=None,patch_verified=False,
            asset_sha256=None,pts=None,time_base=None,temporal_provenance_verified=False)
    doc=dict(frame=frame,slots=cells,body_observations=pos,
             panel_body_interface=dict(frame=pf,geometry=base,review_records=body_reviews))
    return doc,atlas


def aggregate(doc,atlas):
    rows=doc["slots"]
    counts=Counter((r["region"],r["status"]) for r in rows)
    return dict(position_slots=len(rows),position_observations=len(doc["body_observations"]),
                confirmed_slots=sum(r["status"]=="confirmed" for r in rows),
                possible_slots=sum(r["status"]=="possible" for r in rows),
                unknown_slots=sum(r["status"]=="unknown" for r in rows),
                counts=[dict(region=r,status=s,count=v) for (r,s),v in sorted(counts.items())],
                atlas_claims=len(atlas["claims"]),atlas_evidence=len(atlas["evidence"]),
                admitted_machine_facts=sum(x["origin"]=="machine_prediction" and x["status"]=="known" for x in atlas["claims"]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raster",type=Path)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--profile",type=Path)
    g.add_argument("--registration-reference",type=Path)
    p.add_argument("--registration-profile",type=Path)
    p.add_argument("--registration-landmarks",type=Path)
    p.add_argument("--query-viewport",nargs=4,type=int)
    p.add_argument("--body-candidates",type=Path,required=True)
    p.add_argument("--scene-evidence",type=Path)
    p.add_argument("--reviewed-contacts",type=Path)
    p.add_argument("--source-family",required=True)
    p.add_argument("--position-json",type=Path,required=True)
    p.add_argument("--position-jsonl",type=Path,required=True)
    p.add_argument("--atlas-json",type=Path,required=True)
    p.add_argument("--atlas-sqlite",type=Path)
    p.add_argument("--private-local",action="store_true")
    args=p.parse_args()
    out=[args.position_json,args.position_jsonl,args.atlas_json]+([args.atlas_sqlite] if args.atlas_sqlite else [])
    if not args.private_local or len(set(x.resolve() for x in out))!=len(out) or any(x.exists() for x in out):
        p.error("explicit --private-local and distinct unused local output paths required")
    if bool(args.registration_reference)!=all((args.registration_profile,args.registration_landmarks,args.query_viewport)):
        p.error("registration mode also needs reference profile, landmark manifest and query viewport")
    read=lambda x:json.loads(x.read_text()) if x else None
    sha,img=decode_raster(args.raster)
    ref=None
    if args.registration_reference:
        sh,raster=read_image(args.registration_reference)
        ref=load_reference(raster,sh,read(args.registration_profile),read(args.registration_landmarks))
    doc,atlas=export_position_records(img,sha,profile=read(args.profile),reference=ref,
                              query_viewport=args.query_viewport,hints=read(args.body_candidates),
                              scene=read(args.scene_evidence),review=read(args.reviewed_contacts),
                              source_family=args.source_family)
    for dst,body in ((args.position_json,doc),(args.atlas_json,atlas)):
        with dst.open("x",encoding="utf-8") as f:
            os.fchmod(f.fileno(),0o600)
            json.dump(body,f,indent=2,allow_nan=False)
            f.write("\n")
    with args.position_jsonl.open("x",encoding="utf-8") as f:
        os.fchmod(f.fileno(),0o600)
        for row in [doc["frame"],*doc["slots"],*doc["body_observations"]]:
            f.write(canon(row)+"\n")
    if args.atlas_sqlite:
        build(atlas,args.atlas_sqlite,private=True)
    print(canon(aggregate(doc,atlas)))


if __name__=="__main__":
    main()
