#!/usr/bin/env python3
"""Map reviewed, exact-source TFT raster geometry to a perspective hex lattice."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np


VERSION = "tft-board-coordinates/0.1.0"
ROW_STEP = math.sqrt(3) / 2
HEX_NORMALS = np.array([(math.cos(i * math.pi / 3), math.sin(i * math.pi / 3))
                        for i in range(6)])
HEX_VERTICES = np.array([(math.cos(math.pi / 6 + i * math.pi / 3) / math.sqrt(3),
                          math.sin(math.pi / 6 + i * math.pi / 3) / math.sqrt(3))
                         for i in range(6)])
HEX_RADIUS = .5
HEX_COLS = 7
BENCH_COLS = 9
VIEW_KINDS = {"own", "scouted", "spectator", "unknown"}
PHASE_KINDS = {"planning", "combat", "transition", "unknown"}
ALIGNMENTS = {"unknown", "near_same_as_screen", "far_rotated_180"}
POINT_KINDS = {"reviewed_contact", "reviewed_occupied_hex_center",
               "bbox_bottom_center", "machine_foot_candidate"}
REVIEWED_POINTS = {"reviewed_contact", "reviewed_occupied_hex_center"}
REGION_HINTS = {"unknown", "board", "near_bench", "far_bench"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def real(value):
    return type(value) in (int, float) and math.isfinite(value)


def shape_vector(value, n):
    return isinstance(value, (tuple, list)) and len(value) == n and all(real(x) for x in value)


def valid_digest(value):
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def canvas_info(profile):
    """Validate source-pixel geometry. Right/bottom viewport boundaries are exclusive."""
    key, dims = profile.get("source_sha256"), profile.get("frame_size")
    require(valid_digest(key), "source_sha256 must be canonical SHA-256")
    require(isinstance(dims, (tuple, list)) and len(dims) == 2
            and all(type(x) is int and 0 < x <= 16384 for x in dims),
            "frame_size must contain encoded width and height")
    viewport = profile.get("viewport_xyxy_px", [0, 0, *dims])
    require(shape_vector(viewport, 4) and 0 <= viewport[0] < viewport[2] <= dims[0]
            and 0 <= viewport[1] < viewport[3] <= dims[1], "invalid viewport")
    return key, list(dims), tuple(float(v) for v in viewport)


def in_view(point, viewport, radius=0):
    x, y = point
    l, t, r, b = viewport
    return l <= x - radius and x + radius < r and t <= y - radius and y + radius < b


def project(matrix, points):
    pts = np.asarray(points, dtype=float).reshape((-1, 2))
    hom = np.column_stack((pts, np.ones(len(pts)))) @ matrix.T
    require(np.isfinite(hom).all() and np.all(np.abs(hom[:, 2]) > 1e-10),
            "projection at or beyond horizon")
    return hom[:, :2] / hom[:, 2, None]


def normalize(points):
    loc = points.mean(axis=0)
    dev = float(np.linalg.norm(points - loc, axis=1).mean())
    require(dev > 1e-8, "coincident calibration points")
    s = math.sqrt(2) / dev
    transform = np.array([[s, 0, -s * loc[0]], [0, s, -s * loc[1]], [0, 0, 1.]])
    return transform, project(transform, points)


def fit_homography(plane, pixels):
    """Normalized overdetermined DLT. Reject collinear and near-degenerate anchors."""
    ta, src = normalize(np.asarray(plane, dtype=float))
    tb, dst = normalize(np.asarray(pixels, dtype=float))
    eq = []
    for (x, y), (u, v) in zip(src, dst):
        eq.extend(((-x, -y, -1, 0, 0, 0, u * x, u * y, u),
                   (0, 0, 0, -x, -y, -1, v * x, v * y, v)))
    _, singular, vh = np.linalg.svd(eq, full_matrices=False)
    require(len(singular) >= 9 and singular[-2] / singular[0] > .015,
            "insufficient well-conditioned planar anchors")
    matrix = np.linalg.inv(tb) @ vh[-1].reshape((3, 3)) @ ta
    return matrix / np.linalg.norm(matrix)


def grid_point(row, col, shifted_parity):
    return col + .5 * (row % 2 == shifted_parity), row * ROW_STEP


@dataclass
class HexMap:
    matrix: np.ndarray
    inverse: np.ndarray
    centers_plane: np.ndarray
    centers_px: np.ndarray
    polygons_px: np.ndarray
    viewport: tuple
    rows: int
    fit_region: tuple
    fit_error_px: np.ndarray
    check_error_px: np.ndarray
    tolerance_px: float
    safety_px: float

    def contains_cell_support(self, row, col):
        rr, rr2, cc, cc2 = self.fit_region
        i = row * HEX_COLS + col
        return rr <= row <= rr2 and cc <= col <= cc2 and all(
            in_view(p, self.viewport) for p in self.polygons_px[i]
        )

    def inverse_uncertainty(self, pixel, uncertainty_px):
        """Local upper bound for inverse projective movement over a screen disk."""
        p = self.inverse @ np.array([*pixel, 1.])
        if abs(p[2]) < 1e-10:
            return None, None
        nominal = p[:2] / p[2]
        bottom = abs(p[2]) - uncertainty_px * np.linalg.norm(self.inverse[2, :2])
        if bottom <= 1e-10:
            return None, None
        derivative = self.inverse[:2, :2] - np.outer(nominal, self.inverse[2, :2])
        radius_plane = uncertainty_px * np.linalg.norm(derivative, ord=2) / bottom
        if not math.isfinite(radius_plane):
            return None, None
        return nominal, float(radius_plane)


def calibrate(board, viewport):
    require(isinstance(board, dict), "malformed board profile")
    rows, parity = board.get("rows"), board.get("shifted_parity")
    require(type(rows) is int and rows in (4, 8),
            "reviewed board topology must be 7×4 or 7×8")
    require(type(parity) is int and parity in (0, 1),
            "identify shifted row parity from visible geometry")
    anchors = board.get("anchors")
    require(isinstance(anchors, list), "anchors are required")
    fit, check, seen = [], [], set()
    for anchor in anchors:
        require(isinstance(anchor, dict), "invalid anchor")
        row, col = anchor.get("row"), anchor.get("col")
        px, role, evidence = anchor.get("px"), anchor.get("role"), anchor.get("evidence")
        require(type(row) is int and 0 <= row < rows
                and type(col) is int and 0 <= col < HEX_COLS, "anchor cell outside board")
        require((row, col) not in seen, "fit and withheld anchors must be disjoint")
        require(shape_vector(px, 2) and in_view(px, viewport), "anchor outside visible viewport")
        require(evidence == "reviewed_hex_center", "calibration requires a visible reviewed hex center")
        require(role in ("fit", "check"), "anchor must be fit or check")
        seen.add((row, col))
        (fit if role == "fit" else check).append((row, col, px))
    require(len(fit) >= 6 and len(check) >= 4, "need 6+ fit and 4+ withheld center anchors")
    fr, fc = [x[0] for x in fit], [x[1] for x in fit]
    cr, cc = [x[0] for x in check], [x[1] for x in check]
    require(max(fr) - min(fr) >= (3 if rows == 4 else 5)
            and max(fc) - min(fc) >= 5 and len(set(fr)) >= 3,
            "fit anchors do not span the viewed grid")
    require(len(set(cr)) >= 2 and max(cc) - min(cc) >= 3,
            "withheld anchors do not independently sample the grid")
    to_plane = lambda batch: [grid_point(r, c, parity) for r, c, _ in batch]
    to_pixels = lambda batch: np.asarray([p for _, _, p in batch], float)
    matrix = fit_homography(to_plane(fit), to_pixels(fit))
    inv = np.linalg.inv(matrix)
    rc = [(r, c) for r in range(rows) for c in range(HEX_COLS)]
    centers = np.asarray(to_plane((r, c, None) for r, c in rc))
    corners = centers[:, None] + HEX_VERTICES[None, :]
    h = np.column_stack((corners.reshape((-1, 2)), np.ones(len(centers) * 6))) @ matrix[2]
    require(np.all(h > 1e-10) or np.all(h < -1e-10), "projection crosses board horizon")
    projected = project(matrix, centers)
    pixels = projected.reshape((rows, HEX_COLS, 2))
    require(np.all(np.diff(pixels[:, :, 0], axis=1) > 1)
            and np.all(np.diff(pixels[:, :, 1], axis=0) < -1),
            "orientation disagrees with screen near-to-far rows and left-to-right columns")
    horizontal = np.linalg.norm(np.diff(pixels, axis=1), axis=2)
    vertical = np.linalg.norm(np.diff(pixels, axis=0), axis=2)
    spacing = float(min(horizontal.min(), vertical.min()))
    tol = min(8., max(2.5, min(viewport[2]-viewport[0], viewport[3]-viewport[1]) * .014),
              .21 * spacing)
    require(tol >= 1.5, "projected hex grid too small")
    error = lambda batch: np.linalg.norm(project(matrix, to_plane(batch)) - to_pixels(batch), axis=1)
    e_fit, e_check = error(fit), error(check)
    require(float(max(e_fit.max(), e_check.max())) <= tol,
            f"calibration withheld or fit anchor exceeds tolerance: {max(e_fit.max(), e_check.max()):.2f}px > {tol:.2f}px")
    require(np.sqrt(np.mean(e_check ** 2)) <= tol * .78,
            "withheld reprojection RMSE is too high")
    return HexMap(matrix, inv, centers, projected, project(matrix, corners).reshape((-1, 6, 2)),
                  viewport, rows, (min(fr), max(fr), min(fc), max(fc)),
                  e_fit, e_check, tol, max(1., float(e_check.max()), float(e_fit.max())))


def polygon_edges(poly):
    return np.roll(poly, -1, axis=0) - poly


def _bench_margin_geometry(poly):
    edges = polygon_edges(poly)
    dirs = np.roll(edges, -1, axis=0)
    turns = edges[:, 0] * dirs[:, 1] - edges[:, 1] * dirs[:, 0]
    norms = np.linalg.norm(edges, axis=1)
    require(np.all(turns > 0) or np.all(turns < 0), "bench polygon must be strictly convex")
    return edges, norms, np.sign(turns[0])


def _margin_from_geometry(poly, point, geometry):
    edges, norms, sign = geometry
    dif = point - poly
    return float(np.min(sign * (edges[:, 0] * dif[:, 1] - edges[:, 1] * dif[:, 0]) / norms))


def polygon_margin(poly, point):
    return _margin_from_geometry(poly, point, _bench_margin_geometry(poly))


def benches(profile, viewport):
    samples, seen = [], set()
    for entry in profile.get("bench_slots", []):
        region, slot = entry.get("region"), entry.get("screen_slot")
        require(region in ("near_bench", "far_bench") and type(slot) is int
                and 0 <= slot < BENCH_COLS and (region, slot) not in seen,
                "invalid or duplicate bench slot")
        require(entry.get("evidence") == "reviewed_bench_polygon",
                "bench polygons require independent reviewed pixel evidence")
        points = entry.get("polygon_px")
        require(isinstance(points, list) and 3 <= len(points) <= 8
                and all(shape_vector(p, 2) and in_view(p, viewport) for p in points),
                "invalid visible bench polygon")
        poly = np.asarray(points, float)
        geometry = _bench_margin_geometry(poly)
        edges, _, sign = geometry
        # A consistent local turn does not rule out a self-intersecting star.
        # Every non-edge vertex must lie strictly inside every oriented edge.
        for i, edge in enumerate(edges):
            others = np.delete(poly, (i, (i + 1) % len(poly)), axis=0) - poly[i]
            side = sign * (edge[0] * others[:, 1] - edge[1] * others[:, 0])
            require(np.all(side > 0), "bench polygon must be simple strictly convex")
        require(_margin_from_geometry(poly, poly.mean(axis=0), geometry) >= 1.,
                "unusable bench polygon")
        samples.append((region, slot, poly))
        seen.add((region, slot))
    for region in ("near_bench", "far_bench"):
        xs = sorted((slot, poly.mean(axis=0)[0]) for r, slot, poly in samples if r == region)
        require(all(a[1] < b[1] for a, b in zip(xs, xs[1:])), "bench slot orientation conflict")
    return samples


def pixel_anchor(obj, dims):
    bbox = obj.get("bbox_xyxy_px")
    if bbox is not None:
        require(shape_vector(bbox, 4) and 0 <= bbox[0] < bbox[2] <= dims[0]
                and 0 <= bbox[1] < bbox[3] <= dims[1], "invalid half-open source bbox")
    anchor_kind = obj.get("anchor_kind")
    if anchor_kind == "bbox_heuristic_unverified":
        anchor_kind = "bbox_bottom_center"
    require(anchor_kind is None or anchor_kind in POINT_KINDS, "unknown anchor kind")
    point = obj.get("point_xy_px")
    if anchor_kind == "bbox_bottom_center" and point is None and bbox:
        point = [(bbox[0] + bbox[2]) / 2, max(bbox[1], bbox[3] - 1)]
    if anchor_kind is None or point is None:
        return bbox, None, None, None
    require(shape_vector(point, 2) and 0 <= point[0] < dims[0] and 0 <= point[1] < dims[1],
            "invalid source point")
    u = obj.get("uncertainty_px")
    require(u is None or (real(u) and 0 < u <= max(dims)), "invalid pixel uncertainty")
    if anchor_kind in REVIEWED_POINTS:
        require(u is not None, "reviewed point requires explicit uncertainty_px")
    if anchor_kind == "bbox_bottom_center":
        require(bbox is not None, "bbox-derived contact needs bbox evidence")
        require(np.linalg.norm(np.asarray(point) - [(bbox[0] + bbox[2]) / 2, max(bbox[1], bbox[3] - 1)]) <= 2.0,
                "bbox-derived point does not match bottom-center convention")
        u = max(u or 0., 3., .20 * (bbox[3] - bbox[1]), .12 * (bbox[2] - bbox[0]))
    if anchor_kind == "machine_foot_candidate":
        require(u is not None, "machine point requires explicit uncertainty_px")
        u = max(u, 3.)
    return bbox, list(point), anchor_kind, float(u)


def rounded(points):
    return np.round(points, 6).tolist()


def map_point(obj, point_info, grid, bench, viewport, phase, owner, *, bench_geometry=None):
    bbox, point, anchor_kind, uncertainty = point_info
    verified = anchor_kind in REVIEWED_POINTS
    raw = dict(observation_id=obj["observation_id"], bbox_xyxy_px=bbox, point_xy_px=point,
               anchor_kind=anchor_kind, uncertainty_px=uncertainty,
               point_status="reviewed_source_pixel" if verified else
               "inferred_source_pixel" if point is not None else "unknown",
               status="unknown", reason=None, candidates=[], board_plane_xy=None,
               cell=None, deployment_rc=None, bench_owner_slot=None)
    region = obj.get("region_hint", "unknown")
    require(region in REGION_HINTS, "unsupported region hint")
    motion = obj.get("motion_state", "unknown")
    require(motion in ("stationary", "moving", "dragged", "airborne", "unknown"),
            "unknown motion state")
    ground = obj.get("contact_visible", "unknown")
    require(ground in ("yes", "no", "unknown"), "invalid contact visibility")
    if point is None or ground == "no":
        raw["reason"] = "contact_unavailable"
        return raw
    if motion in ("dragged", "airborne"):
        raw["reason"] = "no_ground_contact_while_in_motion_state"
        return raw
    if not in_view(point, viewport):
        raw["reason"] = "outside_active_viewport"
        return raw
    best = []
    if grid is not None and region in ("board", "unknown"):
        plane, rad = grid.inverse_uncertainty(point, uncertainty + grid.safety_px)
        if plane is not None:
            delta = plane - grid.centers_plane
            margins = HEX_RADIUS - (delta @ HEX_NORMALS.T).max(axis=1)
            closest = int(np.argmax(margins))
            if margins[closest] + rad >= 0:
                raw["board_plane_xy"] = rounded(plane)
                raw["board_plane_error_bound"] = round(rad, 6)
            for i in np.flatnonzero(margins + rad >= 0):
                row, col = divmod(int(i), HEX_COLS)
                candidate = dict(region="board", screen_row=row, screen_col=col,
                                 basis="projected_hex", projected_center_xy_px=rounded(grid.centers_px[i]))
                support = grid.contains_cell_support(row, col)
                if support:
                    best.append((float(margins[i]), float(rad), candidate))
    if region != "board":
        for kind, slot, poly in bench:
            if region not in ("unknown", kind):
                continue
            precomputed = bench_geometry.get((kind, slot)) if bench_geometry is not None else None
            margin = (polygon_margin(poly, np.asarray(point)) if precomputed is None
                      else _margin_from_geometry(poly, np.asarray(point), precomputed))
            radius = uncertainty + 1.
            if margin + radius >= 0:
                best.append((margin, radius, dict(region=kind, screen_slot=slot,
                            basis="reviewed_bench_polygon", projected_center_xy_px=rounded(poly.mean(axis=0)))))
    # Keep positional candidates also when uncertainty crosses a boundary. No greedy assignment.
    best.sort(key=lambda row: (row[0] <= row[1], -(row[0] / row[1]), str(row[2])))
    raw["candidates"] = [c for _, _, c in best]
    if not best:
        raw["reason"] = "outside_reviewed_geometry_or_unsupported_region"
        return raw
    raw["status"] = "candidate_only"
    if not verified or ground != "yes":
        raw["reason"] = "unverified_contact"
        return raw
    if not in_view(point, viewport, uncertainty):
        raw["reason"] = "contact_uncertainty_crosses_viewport"
        return raw
    if len(best) != 1 or best[0][0] <= best[0][1]:
        raw["reason"] = "contact_uncertainty_overlaps_boundary"
        return raw
    c = best[0][2]
    raw.update(cell=c, status="reviewed_point_mapped_under_calibration")
    if c["region"] == "board":
        r, column = c["screen_row"], c["screen_col"]
        # Only a reviewed stationary unit belonging to the designated perspective
        # can supply deployment data; a combat position is never a deployment.
        if (phase == "planning" and motion == "stationary" and obj.get("actor_kind") == "unit"
                and obj.get("actor_is_viewed_owner_unit") is True):
            if owner == "near_same_as_screen" and r < 4:
                raw["deployment_rc"] = [r, column]
            elif owner == "far_rotated_180" and grid.rows == 8 and r >= 4:
                raw["deployment_rc"] = [7-r, 6-column]
    elif (phase == "planning" and motion == "stationary" and obj.get("actor_kind") == "unit"
          and obj.get("actor_is_viewed_owner_unit") is True):
        if c["region"] == "near_bench" and owner == "near_same_as_screen":
            raw["bench_owner_slot"] = c["screen_slot"]
        if c["region"] == "far_bench" and owner == "far_rotated_180":
            raw["bench_owner_slot"] = 8-c["screen_slot"]
    return raw



def observations_from_detector_hints(document, source_sha256, frame_size):
    """Bridge geometry-only full-board detector hints without promoting them."""
    require(document.get("coordinates") == "source_pixel_xyxy_half_open",
            "unknown detector coordinate convention")
    require(document.get("source_sha256") == source_sha256
            and document.get("frame_size") == list(frame_size),
            "detector hints do not match source raster")
    require(isinstance(document.get("candidates"), list), "detector candidates required")
    out = []
    for entry in document["candidates"]:
        require(isinstance(entry, dict) and entry.get("anchor_kind")=="bbox_bottom_center"
                and entry.get("foot_contact_observed") is False,
                "detector hints cannot supply reviewed contacts")
        out.append(dict(observation_id=entry.get("candidate_id"),
                        source_sha256=source_sha256, frame_size=list(frame_size),
                        bbox_xyxy_px=entry.get("bbox_xyxy_px"),
                        point_xy_px=entry.get("point_xy_px"),
                        uncertainty_px=entry.get("uncertainty_px"),
                        anchor_kind="bbox_bottom_center",
                        contact_visible="no" if entry.get("edge_clipped") is True else "unknown",
                        motion_state="unknown", region_hint="unknown",
                        actor_kind="unknown", actor_is_viewed_owner_unit=None))
    return out


def map_frame(profile, source_sha256, frame_size, observations, *, cache_bench_geometry=False):
    """Core entry point, used after caller verifies raster bytes and decoded size."""
    sha, dims, viewport = canvas_info(profile)
    require(sha == source_sha256 and dims == list(frame_size), "calibration does not match source bytes and raster")
    require(isinstance(observations, list), "observations must be a list")
    phase, view = profile.get("phase", "unknown"), profile.get("view", "unknown")
    alignment = profile.get("owner_alignment", "unknown")
    require(phase in PHASE_KINDS and view in VIEW_KINDS and alignment in ALIGNMENTS,
            "malformed reviewed context")
    if alignment != "unknown":
        require(view != "unknown" and profile.get("orientation_reviewed") is True,
                "owner alignment requires manual orientation review")
    grid = None
    reason = None
    if profile.get("board") is not None:
        try:
            grid = calibrate(profile["board"], viewport)
        except (ValueError, np.linalg.LinAlgError) as exc:
            reason = str(exc)
    else:
        reason = "no_reviewed_board_anchors"
    bench = benches(profile, viewport)
    bench_geometry = ({(r, c): _bench_margin_geometry(poly) for r, c, poly in bench}
                      if cache_bench_geometry and len(observations) > 1 else None)
    ids, values = set(), []
    for x in observations:
        require(isinstance(x, dict), "malformed observation record")
        require(x.get("source_sha256", sha) == sha and list(x.get("frame_size", dims)) == dims,
                "observation belongs to another source raster")
        k = x.get("observation_id")
        require(type(k) is str and k and k not in ids, "observation_id must be unique")
        ids.add(k)
        values.append(map_point(x, pixel_anchor(x, dims), grid, bench, viewport, phase, alignment,
                                bench_geometry=bench_geometry))
    # Multiple distinct observations cannot both establish occupancy of one precombat slot.
    groups = {}
    for row in values:
        loc = row["deployment_rc"] if row["deployment_rc"] is not None else (
            [row["bench_owner_slot"]] if row["bench_owner_slot"] is not None else None)
        if loc is not None:
            groups.setdefault(tuple(loc), []).append(row)
    for entries in groups.values():
        if len(entries) > 1:
            for row in entries:
                row.update(status="candidate_only", reason="conflicting_static_occupancy",
                           deployment_rc=None, bench_owner_slot=None)
    fit = None if grid is None else dict(
        coordinate_system="camera_near_to_far_left_to_right", rows=grid.rows, cols=HEX_COLS,
        fit_count=len(grid.fit_error_px), withheld_count=len(grid.check_error_px),
        fit_rmse_px=float(np.sqrt(np.mean(grid.fit_error_px**2))),
        withheld_rmse_px=float(np.sqrt(np.mean(grid.check_error_px**2))),
        withheld_max_px=float(max(grid.check_error_px)), tolerance_px=grid.tolerance_px,
        safety_margin_px=grid.safety_px,
        image_from_board_h=grid.matrix.tolist(), board_from_image_h=grid.inverse.tolist(),
        cells=[dict(screen_row=r, screen_col=c, center_xy_px=rounded(grid.centers_px[r*HEX_COLS+c]),
                    polygon_px=rounded(grid.polygons_px[r*HEX_COLS+c]),
                    inside_reviewed_support=grid.contains_cell_support(r, c),
                    occupancy_without_observation="unknown")
               for r in range(grid.rows) for c in range(HEX_COLS)])
    return dict(schema_version=VERSION, source_sha256=sha, frame_size=dims,
                viewport_xyxy_px=list(viewport), view=view, phase=phase,
                owner_alignment=alignment, calibration_status="accepted" if grid else "withheld",
                calibration_reason=reason, calibration=fit,
                bench_geometry=[dict(region=r, screen_slot=c, polygon_px=rounded(poly))
                                for r, c, poly in bench],
                positions=values, match_id=None, frame_timestamp=None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raster", type=Path, help="existing local screenshot; no download")
    p.add_argument("--profile", type=Path, required=True)
    inputs = p.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--observations", type=Path)
    inputs.add_argument("--detector-hints", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--private-local", action="store_true",
                   help="required for source-local real-image geometry")
    a = p.parse_args()
    from PIL import Image
    sha = hashlib.sha256(a.raster.read_bytes()).hexdigest()
    with Image.open(a.raster) as im:
        size = im.size
        im.verify()
    profile = json.loads(a.profile.read_text())
    require(a.private_local or profile.get("scope") == "synthetic",
            "pass --private-local for non-synthetic sources")
    if a.detector_hints:
        obs = observations_from_detector_hints(json.loads(a.detector_hints.read_text()), sha, size)
    else:
        doc = json.loads(a.observations.read_text())
        require(doc.get("source_sha256") == sha, "observations belong to a different raster")
        obs = doc["observations"]
    result = map_frame(profile, sha, size, obs)
    with a.out.open("x") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")
    print(json.dumps(dict(calibration_status=result["calibration_status"],
                          records=len(result["positions"]), schema_version=VERSION)))


if __name__ == "__main__":
    main()
