#!/usr/bin/env python3
"""Confidence-gated proposal for a visible 7×4 TFT placement lattice.

A rounded default-camera prior supplies topology and search bounds only.
On-raster blue/cyan strokes must support a coherent, distributed projected
hex lattice. Withhold overlays that do not meet that specific geometry.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.optimize import minimize

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from board_coordinates import HEX_VERTICES,grid_point,project,require

VERSION="tft-visible-placement-grid/0.1.0"
PIVOT=np.array([.50,.52])
BOUNDS=[(-.015,.015),(-.015,.015),(-.063,.063),(-.060,.060),
        (-.032,.032),(-.025,.025),(-.070,.070),(-.065,.065)]

def four_point_homography(a,b):
    rows=[]
    target=[]
    for (x,y),(u,v) in zip(a,b):
        rows.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
        target.extend([u,v])
    return np.r_[np.linalg.solve(rows,target),1.].reshape((3,3))

def prior():
    # Rounded, topology-only typical own camera box; no source template pixels
    # or per-source landmarks are used by the detector.
    opts=[(0,0),(0,6),(3,0),(3,6)]
    return four_point_homography([grid_point(r,c,0) for r,c in opts],
                                 [(.31,.625),(.70,.625),(.30,.415),(.66,.415)])

def warp(params):
    dx,dy,sx,sy,kx,ky,p,q=params
    rough=np.array([[1+sx,kx,dx],[ky,1+sy,dy],[p,q,1.]])
    to=np.array([[1,0,-PIVOT[0]],[0,1,-PIVOT[1]],[0,0,1.]])
    return np.linalg.inv(to)@rough@to

CENTERS=np.asarray([grid_point(r,c,0) for r in range(4) for c in range(7)],float)
POLYS=CENTERS[:,None,:]+HEX_VERTICES[None,:,:]

def segments():
    found={}
    for polygon in POLYS:
        for p,q in zip(polygon,np.roll(polygon,-1,axis=0)):
            k=tuple(sorted((tuple(np.round(p,6)),tuple(np.round(q,6)))))
            found[k]=[p,q]
    return np.asarray(list(found.values()),float)

EDGES=segments()
EDGE_MID=EDGES.mean(axis=1)
SAMPLE_POINTS=EDGES[:,0,None,:] * (1-np.linspace(.13,.87,7)[None,:,None]) + EDGES[:,1,None,:] * np.linspace(.13,.87,7)[None,:,None]


def checked_view(im,viewport):
    w,h=im.size
    require(isinstance(viewport,(tuple,list)) and len(viewport)==4 and all(type(x) is int for x in viewport)
            and 0<=viewport[0]<viewport[2]<=w and 0<=viewport[1]<viewport[3]<=h,"invalid source viewport")
    a,b,c,d=viewport
    require(c-a>=440 and d-b>=240 and 1.60 <= (c-a)/(d-b) <= 2.05,
            "active raster geometry outside default-camera coverage")
    return a,b,c,d


def lower_panel_support(image,view):
    """Separate, narrow contextual gate: a broad uniform dark low panel.
    This is not OCR and does not assert a drag/phase/owner for other modules.
    """
    a=np.asarray(image.crop(view).convert("RGB"),dtype=np.float32)
    h,w=a.shape[:2]
    crop=a[int(h*.873):int(h*.973),int(w*.195):int(w*.765)].reshape((-1,3))
    center=np.median(crop,axis=0)
    return float(np.mean(np.max(np.abs(crop-center),axis=1)<9.)),float(np.max(center))


def raw_feature(image,view):
    rgb=np.asarray(image.crop(view).convert("RGB"),np.float32)
    red,green,blue=rgb.transpose((2,0,1))
    chroma=np.minimum(green-red,blue-red)
    score=np.clip((chroma-8)/42,0,1)
    return gaussian_filter(score,.65,mode="nearest")


def sample_luma(m,xy):
    pt=np.asarray(xy).reshape((-1,2))
    return map_coordinates(m,[pt[:,1],pt[:,0]],order=1,mode="constant",cval=0.)


def geometrical_scores(image,view):
    feat=raw_feature(image,view)
    h,w=feat.shape
    pix_scale=np.array([w,h],float)
    init=prior()
    raw_pts=project(init,SAMPLE_POINTS).reshape((-1,7,2))
    raw_edges=project(init,EDGES).reshape((-1,2,2))
    norm_unit=max(.8,w/700)
    dist=distance_transform_edt(feat<.16) / norm_unit
    m=np.exp(-np.minimum(dist,14.)**2/9.0).astype(np.float32)
    # Completely textureless or distant color cannot seed a local lattice fit.
    neighborhood=sample_luma(m,raw_pts*pix_scale)
    if float(neighborhood.mean())<.08:
        return None,{"reason":"insufficient_blue_stroke_mass_near_default_pose"}

    far=.0072*w
    near=.0017*w
    def contrast_pose(params):
        im_h=warp(params)
        projected=project(im_h,raw_pts).reshape((-1,7,2))*pix_scale
        sides=project(im_h,raw_edges).reshape((-1,2,2))*pix_scale
        dirs=sides[:,1]-sides[:,0]
        n=np.column_stack((-dirs[:,1],dirs[:,0])) / np.linalg.norm(dirs,axis=1)[:,None]
        look=np.concatenate((projected,projected+n[:,None,:]*near,projected-n[:,None,:]*near,
                             projected+n[:,None,:]*far,projected-n[:,None,:]*far),axis=1)
        all_v=sample_luma(feat,look).reshape((-1,5,7))
        direct=np.amax(all_v[:,:3],axis=1)
        contrast=direct-np.mean(all_v[:,3:],axis=1)
        return projected,direct,contrast

    def strength(params):
        p,d,c=contrast_pose(params)
        # Relative blue stroke evidence protects strongly blue arenas or broad VFX
        # from masquerading as a discrete placement overlay.
        body=np.mean(np.clip(c,0,.58))
        absolute=np.mean(np.clip(d,0,.6))
        smooth=np.mean(sample_luma(m,p))
        regularization=.26*np.abs(params[0:2]).sum()+.123*np.abs(params[2:]).sum()
        return float(body+.12*absolute+.023*smooth-regularization)

    starts=np.zeros((25,8),float)
    for row,(x,y) in zip(starts,((x,y) for x in np.linspace(-.012,.012,5)
                                 for y in np.linspace(-.013,.013,5))):
        row[:2]=[x,y]
    coarse=sorted(((strength(p),p) for p in starts),key=lambda q:-q[0])
    best=(strength(np.zeros(8)),np.zeros(8))
    for score,p in coarse[:2]:
        if score>best[0]:best=(score,p)
        fitted=minimize(lambda z:-strength(z),p,method="Powell",bounds=BOUNDS,
                        options={"xtol":.00055,"ftol":.0005,"maxiter":7})
        s=strength(fitted.x)
        if s>best[0]:
            best=(s,fitted.x)
    overall,params=best
    camera=warp(params)@init
    _,direct,contrast=contrast_pose(params)
    edge_hit=(direct>=.17) & (contrast>=.11)
    qualified=edge_hit.sum(axis=1)>=4
    # Evidence is distributed across both axes, not just one color-rich strip.
    bal=EDGE_MID[:,0]>=np.median(EDGE_MID[:,0])
    adjacent_rows=EDGE_MID[:,1]>=np.median(EDGE_MID[:,1])
    portions=[np.mean(qualified[(bal==i)&(adjacent_rows==j)]) for i in (False,True) for j in (False,True)]
    diagnostics=dict(pose_support=overall,prior_support=strength(np.zeros(8)),
                     contrasted_edge_fraction=float(np.mean(qualified)),
                     weakest_quadrant_edge_fraction=float(min(portions)),
                     contrasted_sample_fraction=float(np.mean(edge_hit)),
                     edge_count=len(qualified),matched_contrast_edges=int(qualified.sum()),
                     prior_centers_px=(project(init,CENTERS)*pix_scale+view[:2]).tolist(),
                     inferred_centers_px=(project(camera,CENTERS)*pix_scale+view[:2]).tolist())
    return camera,diagnostics


def detect(image,sha,viewport):
    require(isinstance(sha,str) and len(sha)==64 and all(x in "0123456789abcdef" for x in sha),
            "source digest required")
    view=checked_view(image,viewport)
    uniform,middle=lower_panel_support(image,view)
    if uniform<.84 or middle>52.:
        warp_result=None
        d={"reason":"no_matching_broad_dark_lower_panel_context"}
    else:
        warp_result,d=geometrical_scores(image,view)
    d.update(lower_panel_uniform_support=uniform,lower_panel_dark_median_max_channel=middle)
    passed=warp_result is not None and d["pose_support"]>=.059 and d["contrasted_edge_fraction"]>=.103 and (
        d["weakest_quadrant_edge_fraction"]>=.058)
    if not passed:
        d.setdefault("reason","too_little_distributed_contrasted_perspective_grid_evidence")
    dx,dy,ex,ey=view
    h=np.diag([ex-dx,ey-dy,1.])
    h[:2,2]=[dx,dy]
    out=dict(schema_version=VERSION,source_sha256=sha,frame_size=list(image.size),viewport_xyxy_px=list(view),
             status="visible_grid_candidate" if passed else "withheld",reason=None if passed else d["reason"],
             camera_orientation="screen_near_to_far_left_to_right",
             owner_alignment="unknown",view="unknown",phase="unknown",timestamp=None,
             geometry=None,diagnostic=d)
    if passed:
        m=h@warp_result
        poly=project(m,POLYS).reshape((-1,6,2))
        centers=project(m,CENTERS)
        out["geometry"]={"candidate_image_from_board_h":m.tolist(),
                         "cells":[dict(screen_row=i//7,screen_col=i%7,center_xy_px=centers[i].tolist(),
                                       polygon_px=poly[i].tolist(),occupancy="unknown")
                                  for i in range(28)],"bench_geometry":[]}
    return out


def read_image(path):
    blob=Path(path).read_bytes()
    with Image.open(io.BytesIO(blob)) as img:
        return hashlib.sha256(blob).hexdigest(),img.convert("RGB")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raster",type=Path)
    p.add_argument("--viewport",nargs=4,type=int,required=True)
    p.add_argument("--private-output",type=Path,required=True)
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local:
        p.error("explicit --private-local required")
    h,im=read_image(a.raster)
    start=time.perf_counter()
    result=detect(im,h,a.viewport)
    with a.private_output.open("x") as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(dict(status=result["status"],reason=result["reason"],
                          elapsed_ms=1e3*(time.perf_counter()-start))))


if __name__=="__main__":
    main()
