#!/usr/bin/env python3
"""Candidate-only transfer of a reviewed TFT grid within a visually verified arena view."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import math
import sys

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from board_coordinates import (HEX_COLS, HexMap, benches, calibrate,
                               canvas_info, fit_homography, in_view, map_point,
                               pixel_anchor, project, require, rounded)


REGISTRATION_VERSION = "tft-arena-registration/0.1.0"
SCORE_FLOOR = .80
UNIQUE_MARGIN = .05


def read_image(path):
    b = Path(path).read_bytes()
    with Image.open(io.BytesIO(b)) as image:
        return hashlib.sha256(b).hexdigest(), image.convert("L")


def local_gray(image, viewport, output_size=None):
    w,h=image.size
    require(isinstance(viewport,(tuple,list)) and len(viewport)==4
            and all(type(x) is int for x in viewport)
            and 0<=viewport[0]<viewport[2]<=w and 0<=viewport[1]<viewport[3]<=h,
            "invalid explicit arena viewport")
    im=image.crop(tuple(viewport))
    if output_size is not None and im.size != output_size:
        im=im.resize(output_size,Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.float32)


def integral_sums(arr, dim):
    tab=np.pad(arr.astype(np.float64),((1,0),(1,0))).cumsum(0).cumsum(1)
    return tab[dim:,dim:] + tab[:-dim,:-dim] - tab[dim:,:-dim] - tab[:-dim,dim:]


@dataclass
class Landmark:
    key: str
    role: str
    ref_xy: np.ndarray
    search_radius: int
    patch: np.ndarray

@dataclass
class Reference:
    profile_sha: str
    frame_sha: str
    view: tuple
    shape: tuple
    grid: HexMap
    bench: list
    anchors: list


def load_reference(image, sha, calibration, landmarks):
    declared,dims,_=canvas_info(calibration)
    require(declared==sha and dims==list(image.size),"reference hash or raster mismatch")
    require(landmarks.get("source_sha256")==sha,"landmark template declarations do not match reference raster")
    raw_view=tuple(calibration.get("viewport_xyxy_px",[0,0,*dims]))
    require(all(type(x) is int for x in raw_view),"registration needs integer viewport")
    view=tuple(float(x) for x in raw_view)
    grid=calibrate(calibration["board"],view)
    bench=benches(calibration,view)
    gray=local_gray(image,raw_view)
    h,w=gray.shape
    used=[]
    keys=set()
    for v in landmarks["landmarks"]:
        key,role,xy,half,search=(v[k] for k in ("key","role","xy_px","patch_radius_px","search_radius_px"))
        require(type(key) is str and key and key not in keys and role in ("fit","check"),
                "duplicate landmark or unsupported role")
        require(len(xy)==2 and all(type(x) is int for x in xy) and
                type(half) is int and 5<=half<=40 and type(search) is int and 5<=search<=55,
                "unsupported landmark geometry")
        require(v["evidence"]=="reviewed_static_arena_landmark","landmark must be static world geometry")
        x,y=xy[0]-raw_view[0],xy[1]-raw_view[1]
        require(0<=x-half-search and x+half+search<w
                and 0<=y-half-search and y+half+search<h,
                "landmark search window not fully visible")
        patch=gray[y-half:y+half+1,x-half:x+half+1].copy()
        require(patch.std()>=4.,"landmark has too little texture")
        used.append(Landmark(key,role,np.array(xy,dtype=np.float64),search,patch))
        keys.add(key)
    require(sum(u.role=="fit" for u in used)>=6 and sum(u.role=="check" for u in used)>=4,
            "need six fit and four visibly separate check landmarks")
    psha=hashlib.sha256(json.dumps(calibration,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return Reference(psha,sha,view,(w,h),grid,bench,used)


def locate(query, anchor, reference_offset):
    """Local normalized cross correlation, excluding secondary peaks near the best match."""
    t=anchor.patch
    half=t.shape[0]//2
    x,y=(anchor.ref_xy-reference_offset).astype(int)
    seek=anchor.search_radius
    patch=query[y-half-seek:y+half+seek+1,x-half-seek:x+half+seek+1]
    denom0=float(np.sum((t-t.mean())**2))
    s=integral_sums(patch,t.shape[0])
    ss=integral_sums(patch**2,t.shape[0])
    denom=np.sqrt(np.maximum(0.0,denom0*(ss - s*s/t.size)))
    numerator=fftconvolve(patch,(t-t.mean())[::-1,::-1],mode="valid")
    sim=np.divide(numerator,denom,out=np.full_like(denom,-1.),where=denom>1e-8)
    sim=np.clip(sim,-1,1)
    iy,ix=np.unravel_index(np.argmax(sim),sim.shape)
    score=float(sim[iy,ix])
    iyx=np.indices(sim.shape)
    remaining=(iyx[0]-iy)**2+(iyx[1]-ix)**2>=max(5,half//3)**2
    second=float(sim[remaining].max()) if np.any(remaining) else -1.
    xy_rel=np.array([x+ix-seek,y+iy-seek],float)
    edge_peak=ix in (0,sim.shape[1]-1) or iy in (0,sim.shape[0]-1)
    threshold_ok=score>=SCORE_FLOOR and score-second>=UNIQUE_MARGIN and not edge_peak
    return dict(key=anchor.key,role=anchor.role,reference_xy_px=anchor.ref_xy.tolist(),
                normalized_query_xy=xy_rel.tolist(),ncc_score=score,
                second_peak_score=second,unique=(score-second>=UNIQUE_MARGIN),
                accepted=bool(threshold_ok),
                refusal=None if threshold_ok else "weak_ambiguous_or_boundary_template_match")


def _registry(reference, image, query_sha, query_view):
    w,h=reference.shape
    qw,qh=query_view[2]-query_view[0],query_view[3]-query_view[1]
    require(qw>=120 and qh>=90,"arena raster is too small")
    require(abs((qw/qh)/(w/h)-1)<.018,"active viewport aspect ratio does not match")
    gray=local_gray(image,query_view,reference.shape)
    source_offset=np.array(reference.view[:2])
    source_size=np.array(reference.shape)
    query_offset=np.array(query_view[:2])
    query_scale=np.array([qw/w,qh/h])
    denormalize=lambda points:(np.asarray(points)+.5)*query_scale-.5+query_offset

    results=[]
    for anchor in reference.anchors:
        hit=locate(gray,anchor,source_offset)
        hit["query_xy_px"]=rounded(denormalize(hit["normalized_query_xy"]))
        results.append(hit)
    vals=dict(reference_source_sha256=reference.frame_sha,reference_profile_sha256=reference.profile_sha,
              query_source_sha256=query_sha,frame_size=list(image.size),viewport_xyxy_px=list(query_view),
              registration_status="withheld",method="reviewed_static_arena_templates_local_ncc",
              geometry_status="unknown",geometry=None,reason=None,landmarks=results,
              coordinates="camera_near_to_far_left_to_right",
              owner_alignment="unknown",view="unknown",phase="unknown",
              unit_placement_status="not_inferred",match_id=None,frame_timestamp=None)
    try:
        fit=[a for a in results if a["role"]=="fit" and a["accepted"]]
        check=[a for a in results if a["role"]=="check" and a["accepted"]]
        require(len(fit)>=6 and len(check)>=4,
                "insufficient distinct confident fit and withheld scene landmarks")
        ref=lambda rows:np.asarray([a["reference_xy_px"] for a in rows])-source_offset
        dst=lambda rows:np.asarray([a["normalized_query_xy"] for a in rows])
        require(np.all(np.ptp(ref(fit),axis=0)/source_size >= [.37,.43]),
                "accepted fit landmarks do not span the target board")
        require(np.all(np.ptp(ref(check),axis=0)/source_size >= [.22,.30]),
                "accepted withheld landmarks do not cover the target board")
        warp=fit_homography(ref(fit),dst(fit))
        evaluate=lambda rows:np.linalg.norm(project(warp,ref(rows))-dst(rows),axis=1)
        e_fit,e_check=evaluate(fit),evaluate(check)
        allowed=max(2.,min(4.,h*.008))
        require(float(max(e_fit.max(),e_check.max()))<=allowed
                and float(np.sqrt(np.mean(e_check**2)))<=allowed*.72,
                "withheld camera landmarks disagree with the registered view")
        centers_rel=reference.grid.centers_px-source_offset
        pred_rel=project(warp,centers_rel)
        max_movement=float(np.linalg.norm(pred_rel-centers_rel,axis=1).max())
        require(max_movement<=h*.07,"extrapolated camera warp moves grid too far")
        # Project exact reviewed lattice and bench polygons into the new raster.
        t_reference=np.array([[1,0,-source_offset[0]],[0,1,-source_offset[1]],[0,0,1.]])
        t_query=np.array([[query_scale[0],0,query_offset[0]+.5*(query_scale[0]-1)],
                          [0,query_scale[1],query_offset[1]+.5*(query_scale[1]-1)],[0,0,1.]])
        src_to_query=t_query@warp@t_reference
        h_full=src_to_query@reference.grid.matrix
        center_query=project(h_full,reference.grid.centers_plane)
        # Transform the reviewed projection rather than approximating as axis-aligned boxes.
        polygons=project(src_to_query,reference.grid.polygons_px).reshape((-1,6,2))
        qgrid=HexMap(h_full,np.linalg.inv(h_full),reference.grid.centers_plane,center_query,polygons,
                     tuple(query_view),reference.grid.rows,reference.grid.fit_region,
                     e_fit*max(query_scale),e_check*max(query_scale),allowed*max(query_scale),
                     (reference.grid.safety_px+max(float(e_check.max()),1.))*max(query_scale))
        require(any(qgrid.contains_cell_support(r,c)
                    for r in range(qgrid.rows) for c in range(HEX_COLS)),
                "no geometrically supported cells in query viewport")
        qbench=[(r,c,project(src_to_query,poly)) for r,c,poly in reference.bench]
        qbench=[x for x in qbench if all(in_view(v,query_view) for v in x[2])]
        vals.update(registration_status="registered",geometry_status="registered_candidates_only",
                    geometry=dict(
                       fit_count=len(fit),withheld_count=len(check),
                       fit_rmse_reference_px=float(np.sqrt(np.mean(e_fit**2))),
                       withheld_rmse_reference_px=float(np.sqrt(np.mean(e_check**2))),
                       withheld_max_reference_px=float(e_check.max()),max_grid_shift_from_resize_reference_px=max_movement,
                       max_checked_error_reference_px=allowed,
                       query_image_from_board_h=h_full.tolist(),
                       query_image_from_reference_image_h=src_to_query.tolist(),
                       safety_margin_px=qgrid.safety_px,
                       cells=[dict(screen_row=r,screen_col=c,center_xy_px=rounded(center_query[r*HEX_COLS+c]),
                                   polygon_px=rounded(polygons[r*HEX_COLS+c]),inside_active_support=qgrid.contains_cell_support(r,c),
                                   occupancy_without_observation="unknown")
                              for r in range(qgrid.rows) for c in range(HEX_COLS)],
                       bench_geometry=[dict(region=r,screen_slot=c,polygon_px=rounded(poly),basis="registered_template_projection")
                                       for r,c,poly in qbench]))
        return vals,qgrid,qbench
    except (ValueError,np.linalg.LinAlgError) as exc:
        vals["reason"]=str(exc)
        return vals,None,[]


def register(reference, image, query_sha, query_view, observations=None):
    require(isinstance(query_sha,str) and len(query_sha)==64
            and all(x in "0123456789abcdef" for x in query_sha),"query raster digest required")
    vals,qgrid,qbench=_registry(reference,image,query_sha,query_view)
    vals.update(schema_version=REGISTRATION_VERSION,positions=[])
    # Calling code must never elevate an automatically registered grid to reviewed occupancy.
    seen=set()
    for o in observations or []:
        ident=o.get("observation_id")
        require(type(ident) is str and ident and ident not in seen, "duplicate or invalid observation ID")
        seen.add(ident)
        require(o.get("source_sha256",query_sha)==query_sha and
                list(o.get("frame_size",image.size))==list(image.size),
                "contact observations do not match query raster")
        row=map_point(o,pixel_anchor(o,image.size),qgrid,qbench,query_view,"unknown","unknown")
        if row["cell"] is not None:
            row.update(cell=None,status="candidate_only",reason="automatic_camera_registration_not_reviewed")
        row.update(deployment_rc=None,bench_owner_slot=None)
        vals["positions"].append(row)
    return vals


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference",type=Path,required=True)
    p.add_argument("--profile",type=Path,required=True)
    p.add_argument("--landmarks",type=Path,required=True)
    p.add_argument("--query",type=Path,required=True)
    p.add_argument("--query-viewport",nargs=4,type=int,required=True)
    p.add_argument("--reviewed-observations",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local:
        p.error("explicit --private-local required")
    src_sha,src=read_image(a.reference)
    qs,q=read_image(a.query)
    r=load_reference(src,src_sha,json.loads(a.profile.read_text()),json.loads(a.landmarks.read_text()))
    obs=[]
    if a.reviewed_observations:
        data=json.loads(a.reviewed_observations.read_text())
        require(data.get("source_sha256")==qs,"contact document does not match query raster")
        obs=data["observations"]
    result=register(r,q,qs,a.query_viewport,obs)
    with a.out.open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(dict(registration_status=result["registration_status"], schema_version=REGISTRATION_VERSION)))


if __name__=="__main__":
    main()
