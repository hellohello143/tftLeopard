#!/usr/bin/env python3
"""Verify and replay predeclared private static-query registrations; publish aggregate only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time

import numpy as np

from arena_registration import read_image, load_reference, register


def pinned(root,d):
    sha,image=read_image(root/d["file"])
    if sha!=d["source_sha256"] or list(image.size)!=d["frame_size"]:
        raise ValueError("source mismatch")
    return sha,image


def one_case(c, manifest_root, rasters, iterations):
    sha,source=pinned(rasters,c["reference"])
    profile=json.loads((manifest_root/c["calibration_file"]).resolve().read_text())["profile"]
    ref=load_reference(source,sha,profile,c["declaration"])
    rows,priv=[],[]
    for s in c["queries"]:
        qsha,image=pinned(rasters,s)
        for _ in range(3):
            pred=register(ref,image,qsha,s["viewport_xyxy_px"])
        times=[]
        for _ in range(iterations):
            t=time.perf_counter_ns()
            pred=register(ref,image,qsha,s["viewport_xyxy_px"])
            times.append((time.perf_counter_ns()-t)/1e6)
        geom=pred["geometry"]
        assert pred["unit_placement_status"]=="not_inferred" and not pred["positions"]
        def score(field):return None if geom is None else geom[field]
        rows.append(dict(relation=s["relation"],frame_size=s["frame_size"],
                         status=pred["registration_status"],reason=pred["reason"],
                         matched_fit=sum(x["accepted"] and x["role"]=="fit" for x in pred["landmarks"]),
                         matched_withheld=sum(x["accepted"] and x["role"]=="check" for x in pred["landmarks"]),
                         projected_board_cells=0 if geom is None else sum(x["inside_active_support"] for x in geom["cells"]),
                         projected_bench=0 if geom is None else len(geom["bench_geometry"]),
                         withheld_rmse_reference_px=score("withheld_rmse_reference_px"),
                         max_grid_shift_from_resize_reference_px=score("max_grid_shift_from_resize_reference_px"),
                         warm_median_ms=float(np.median(times)),
                         warm_p95_ms=float(np.quantile(times,.95))))
        priv.append(dict(source_doc=s,result=pred))
    return dict(scope=c["scope"],diagnostics=rows),priv


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest",type=Path,required=True);p.add_argument("--rasters",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--private-out",type=Path,required=True)
    p.add_argument("--iterations",type=int,default=30)
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local or a.out.exists() or a.private_out.exists():
        p.error("explicit --private-local and fresh output paths required")
    manifests=json.loads(a.manifest.read_text())["cases"]
    diag,priv=[],[]
    for m in manifests:
        d,q=one_case(m,a.manifest.parent,a.rasters,a.iterations)
        diag.append(d);priv.extend(q)
    stats=Counter()
    for t in diag:
        for v in t["diagnostics"]:
            s=v["relation"] if "negative" in v["relation"] else "same_source_family"
            stats[f"{s}_count"]+=1
            if v["status"]=="registered":
                stats[f"{s}_registered"]+=1
    d=dict(schema_version="arena-registration-diagnostic/0.1.0",
           scope="predeclared source-local template registration only",
           positive_queries=stats["same_source_family_count"],
           positive_registered=stats["same_source_family_registered"],
           unrelated_negative_queries=stats["unrelated_arena_aspect_matched_negative_count"],
           unrelated_negative_registered=stats["unrelated_arena_aspect_matched_negative_registered"],
           position_claims_admitted=0, cases=diag,
           timing_boundary="warm CPU registration, normalized viewport resize, template matching, check fit and geometry assembly; excludes file read/decode, reference extraction/contact detection",
           timed_iterations_per_query=a.iterations,
           caveats=["Manually selected landmark templates from two separately calibrated reference images.",
                    "Query frames grouped by the same source and arena, not a held-out match or camera generalization test.",
                    "Withheld matching landmarks check the camera warp, not unshown target hex centers.",
                    "No lock-box Penguin images, timestamps, deployment or unit identity claims."])
    for path,x in ((a.out,d),(a.private_out,priv)):
        with path.open("x") as f:json.dump(x,f,indent=2,allow_nan=False);f.write("\n")
    print(json.dumps(d,indent=2))


if __name__=="__main__":main()
