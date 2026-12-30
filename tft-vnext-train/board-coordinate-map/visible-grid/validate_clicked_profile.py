#!/usr/bin/env python3
"""Validate one clicked calibration profile against an exact local screenshot."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from board_coordinates import benches, calibrate, canvas_info, require
from detect_visible_grid import read_image


def validate_profile(raster,profile):
    sha,image=read_image(raster)
    expected,dims,viewport=canvas_info(profile)
    require(sha==expected and list(image.size)==dims,
            "clicked profile does not match exact raster")
    geometry=calibrate(profile["board"],viewport)
    reviewed_bench=benches(profile,viewport)
    cells=sum(geometry.contains_cell_support(r,c) for r in range(geometry.rows) for c in range(7))
    require(cells>0,"mapping has no cells fully inside its reviewed support")
    return dict(geometry_status="reviewed_anchor_profile_passed",
                rows=geometry.rows,cols=7,covered_cells=cells,reviewed_bench_slots=len(reviewed_bench),
                fit_centers=len(geometry.fit_error_px),withheld_centers=len(geometry.check_error_px),
                fit_rmse_px=float(np.sqrt(np.mean(geometry.fit_error_px**2))),
                withheld_rmse_px=float(np.sqrt(np.mean(geometry.check_error_px**2))),
                withheld_max_px=float(max(geometry.check_error_px)),tolerance_px=geometry.tolerance_px,
                phase_owner_and_occupancy_not_inferred=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raster",type=Path);p.add_argument("--profile",type=Path,required=True)
    p.add_argument("--private-local",action="store_true")
    a=p.parse_args()
    if not a.private_local:
        p.error("explicit --private-local required")
    try:
        d=validate_profile(a.raster,json.loads(a.profile.read_text()))
    except (ValueError,np.linalg.LinAlgError) as exc:
        print(json.dumps(dict(geometry_status="withheld",reason=str(exc))))
        raise SystemExit(2)
    print(json.dumps(d,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
