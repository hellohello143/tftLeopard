"""Project manually calibrated board cells into normalized viewport rectangles."""
import math
import re

import numpy as np


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _projection(corners):
    if (not isinstance(corners, (list, tuple)) or len(corners) != 4
            or any(not isinstance(p, (list, tuple)) or len(p) != 2
                   or not all(_number(v) and 0 <= v <= 1 for v in p)
                   for p in corners)):
        raise ValueError("Expected four normalized board corners")
    dst = np.asarray(corners, dtype=float)
    # In screen coordinates TL, TR, BR, BL has positive cross products.
    for i in range(4):
        a = dst[(i + 1) % 4] - dst[i]
        b = dst[(i + 2) % 4] - dst[(i + 1) % 4]
        if a[0] * b[1] - a[1] * b[0] <= 1e-10:
            raise ValueError("Board corners must form a convex clockwise screen quadrilateral")
    A, B = [], []
    for (x, y), (u, v) in zip(((0, 0), (1, 0), (1, 1), (0, 1)), dst):
        A.extend(([x, y, 1, 0, 0, 0, -u*x, -u*y],
                  [0, 0, 0, x, y, 1, -v*x, -v*y]))
        B.extend((u, v))
    try:
        if np.linalg.cond(A) > 1e12:
            raise ValueError("Ill-conditioned board calibration")
        M = np.r_[np.linalg.solve(A, B), 1].reshape(3, 3)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Singular board calibration") from exc
    # The projective denominator is linear over the board.
    if any((M @ [x, y, 1])[2] <= 1e-9 for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))):
        raise ValueError("Folded board projection")
    return M


def board_fields(spec):
    """Expand a board_grid spec into vision fields. Cell dimensions are cell fractions.

    extractor, when present, is a standard template field configuration (kind
    may be omitted). Geometry alone produces region fields with unknown values.
    """
    if not isinstance(spec, dict):
        raise ValueError("Expected board grid specification")
    prefix = spec.get("prefix")
    if not isinstance(prefix, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,95}", prefix):
        raise ValueError("Invalid board field prefix")
    rows, cols = spec.get("rows", 4), spec.get("cols", 7)
    if (type(rows) is not int or type(cols) is not int or rows < 1 or cols < 1
            or rows > 32 or cols > 32 or rows * cols > 256):
        raise ValueError("Invalid or oversized board grid")
    stagger = spec.get("stagger", .5)
    if not _number(stagger) or not 0 <= stagger <= 1:
        raise ValueError("Stagger must be between zero and one")
    size = spec.get("cell_size", [.7, .7])
    if (not isinstance(size, (list, tuple)) or len(size) != 2
            or not all(_number(v) and 0 < v <= 1 for v in size)):
        raise ValueError("Cell size must contain two fractions in (0, 1]")
    extractor = spec.get("extractor")
    if extractor is None:
        base = {"kind": "region"}
    else:
        if (not isinstance(extractor, dict) or extractor.get("kind", "template") != "template"
                or not isinstance(extractor.get("templates"), dict) or not extractor["templates"]
                or "field" in extractor or "rect" in extractor):
            raise ValueError("Expected a template extractor configuration")
        base = dict(extractor, kind="template")
    M = _projection(spec.get("corners"))
    result = []
    for row in range(rows):
        for col in range(cols):
            cx = (col + .5 + (row % 2) * stagger) / (cols + stagger)
            cy = (row + .5) / rows
            dx, dy = size[0] / (2 * (cols + stagger)), size[1] / (2 * rows)
            points = []
            for x, y in ((cx-dx, cy-dy), (cx+dx, cy-dy),
                         (cx+dx, cy+dy), (cx-dx, cy+dy)):
                p = M @ [x, y, 1]
                points.append(p[:2] / p[2])
            points = np.asarray(points)
            rect = [float(points[:, 0].min()), float(points[:, 1].min()),
                    float(points[:, 0].max()), float(points[:, 1].max())]
            if (not np.isfinite(rect).all() or min(rect[:2]) < -1e-10
                    or max(rect[2:]) > 1 + 1e-10):
                raise ValueError("Cell projects outside viewport")
            rect = [min(1., max(0., v)) for v in rect]
            if rect[2] <= rect[0] or rect[3] <= rect[1]:
                raise ValueError("Empty projected cell")
            result.append(dict(base, field=f"{prefix}.r{row}.c{col}", rect=rect))
    return result
