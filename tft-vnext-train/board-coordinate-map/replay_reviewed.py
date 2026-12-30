#!/usr/bin/env python3
"""Replay privately reviewed exact-raster position diagnostics; publish aggregate only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image

from board_coordinates import calibrate, grid_point, map_frame, project


def validate_raster(raster, profile):
    h = hashlib.sha256(raster.read_bytes()).hexdigest()
    if h != profile["source_sha256"]:
        raise ValueError("raster hash mismatch")
    with Image.open(raster) as image:
        dims = list(image.size)
        image.verify()
    if dims != profile["frame_size"]:
        raise ValueError("raster dimensions mismatch")
    return h, dims


def pos_score(result, obs):
    d = Counter()
    outcomes = []
    for x, truth in zip(result["positions"], obs):
        expected = truth["reviewed_expected"]
        actual = x["cell"]
        if expected is None:
            correct_withhold = actual is None and x["deployment_rc"] is None
            d["explicit_no_deployment"] += 1
            d["correct_no_deployment" if correct_withhold else "incorrect_no_deployment"] += 1
            status = "correctly withheld" if correct_withhold else "wrongly admitted"
        else:
            d["reviewed_position_contacts"] += 1
            d[expected["region"]+"_contacts"] += 1
            good = actual is not None and all(actual.get(k)==v for k,v in expected.items())
            if actual is None:
                d["abstained"] += 1
                status = "withheld"
            else:
                d["correct" if good else "wrong"] += 1
                if good:
                    d[expected["region"]+"_correct"] += 1
                status = "matched" if good else "mismatch"
        outcomes.append(dict(position=x, reviewed_expected=expected, outcome=status))
    return d, outcomes


def diag_case(private, raster, repeats):
    profile = private["profile"]
    sha, dims = validate_raster(raster,profile)
    obs_doc = private["observations"]
    if obs_doc["source_sha256"] != sha:
        raise ValueError("contact set bound to different source")
    obs = obs_doc["observations"]
    for _ in range(5):
        result = map_frame(profile,sha,dims,obs)
    if result["calibration_status"] != "accepted":
        raise ValueError("diagnostic calibration withheld: " + str(result["calibration_reason"]))
    timing = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        result = map_frame(profile,sha,dims,obs)
        timing.append((time.perf_counter_ns()-start) / 1e6)
    cal = result["calibration"]
    grid = calibrate(profile["board"],profile["viewport_xyxy_px"])
    parity = profile["board"]["shifted_parity"]
    fit = [x for x in profile["board"]["anchors"] if x["role"]=="fit"]
    held = [x for x in profile["board"]["anchors"] if x["role"]=="check"]
    transform = lambda rows: np.array([grid_point(x["row"],x["col"],parity) for x in rows])
    pixels = lambda rows: np.array([x["px"] for x in rows])
    fit_matrix = np.column_stack((transform(fit),np.ones(len(fit))))
    affine = np.linalg.lstsq(fit_matrix,pixels(fit),rcond=None)[0]
    affine_err = np.linalg.norm(np.column_stack((transform(held),np.ones(len(held))))@affine-pixels(held),axis=1)
    near = np.linalg.norm(project(grid.inverse,pixels(held))[:,None,:] - grid.centers_plane[None,:,:],axis=2).argmin(axis=1)
    nearest = sum((x["row"],x["col"]) == divmod(int(j),7) for x,j in zip(held,near))
    counts, records = pos_score(result,obs)
    # This is deliberately not a model generalization or independent relabeling measure.
    sample = dict(source_context=private["diagnostic_class"], frame_size=dims,
                  fit_centers=len(fit),withheld_centers=len(held),withheld_nearest_cell_correct=nearest,
                  projective_withheld_rmse_px=cal["withheld_rmse_px"],
                  projective_withheld_max_px=cal["withheld_max_px"],
                  affine_withheld_rmse_px=float(np.sqrt(np.mean(affine_err**2))),
                  covered_board_cells=sum(x["inside_reviewed_support"] for x in cal["cells"]),
                  reviewed_bench_polygons=len(result["bench_geometry"]),
                  position_counts=dict(counts),
                  cpu_warm_sample_count=repeats,cpu_warm_median_ms=float(np.median(timing)),
                  cpu_warm_p95_ms=float(np.quantile(timing,.95)))
    return sample,dict(mapping=result,review_outcomes=records)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case",action="append",type=Path,required=True)
    p.add_argument("--raster-dir",type=Path,required=True)
    p.add_argument("--aggregate-out",type=Path,required=True)
    p.add_argument("--private-out",type=Path)
    p.add_argument("--repeats",type=int,default=100)
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local or not 10 <= a.repeats <= 3000:
        p.error("explicit --private-local and 10–3000 repetitions required")
    if a.aggregate_out.exists():
        p.error("choose a new aggregate path")
    output, totals=[],Counter()
    cases_seen=set()
    for path in a.case:
        private=json.loads(path.read_text())
        source=private["profile"]["source_name"]
        if source != Path(source).name or source in cases_seen:
            raise ValueError("duplicate or nonlocal raster name")
        cases_seen.add(source)
        metrics, data=diag_case(private,a.raster_dir/source,a.repeats)
        output.append(metrics)
        totals.update(metrics["position_counts"])
        if a.private_out:
            with (a.private_out/(path.stem+"-predictions.json")).open("x") as stream:
                json.dump(data,stream,indent=2,allow_nan=False)
                stream.write("\n")
    fields=("reviewed_position_contacts","board_contacts","near_bench_contacts","correct","board_correct",
            "near_bench_correct","abstained","wrong","explicit_no_deployment",
            "correct_no_deployment","incorrect_no_deployment")
    d=dict(schema_version="board-coordinate-diagnostic/0.1.0",
           scope="two manually calibrated exact-source previews; held-back centers, no automatic fitting claim",
           source_groups=len(output),
           withheld_centers=sum(x["withheld_centers"] for x in output),
           withheld_nearest_cell_correct=sum(x["withheld_nearest_cell_correct"] for x in output),
           position_totals={x:totals[x] for x in fields},cases=output,
           timing_boundary="map_frame CPU: includes projective fit, held-back validation, bench checks and all contacts; excludes raster read/decode, fingerprint, anchor review, contact detection and serialization",
           exclusions=["No native 1280x720 grid-visible gameplay here.",
                       "One real gameplay web-rendered preview and one official staged letterboxed preview.",
                       "Single-review diagnostic; no independent rater, automatic contact extraction, or held-out match claims.",
                       "No tuning or scoring of locked later Penguin screenshots.",
                       "No raw images, annotations, names, IDs or time series in this aggregate."])
    with a.aggregate_out.open("x") as stream:
        json.dump(d,stream,indent=2,allow_nan=False)
        stream.write("\n")
    print(json.dumps({k:d[k] for k in ("source_groups","withheld_centers",
                    "withheld_nearest_cell_correct","position_totals")},indent=2))


if __name__=="__main__":
    main()
