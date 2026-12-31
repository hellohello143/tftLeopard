"""Deterministic local RGB template matching for opt-in icon localization.

Scores are 1 minus mean absolute RGB error / 255. Templates are resized to
the requested box with bilinear interpolation. Runtime is O(T (2r+1)^2 H W).
Block sums skip impossible matches without relaxing the margin or changing the winner.
"""
import numpy as np
from PIL import Image


def _blocks(region, h, w, radius):
    """Sum each colour over disjoint blocks for every possible placement."""
    ys = np.arange(min(h, 10)) * h // min(h, 10)
    xs = np.arange(min(w, 10)) * w // min(w, 10)
    offsets = np.arange(2 * radius + 1)
    integral = np.pad(region, ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)
    y = offsets[:, None] + np.append(ys, h)
    x = offsets[:, None] + np.append(xs, w)
    grid = integral[y[:, None, :, None], x[None, :, None, :]]
    return np.diff(np.diff(grid, axis=2), axis=3), ys, xs


def _best_placement(region, target, radius, bounds):
    """A block's absolute sum difference lower-bounds its pixelwise error."""
    h, w = target.shape[:2]
    costs = bounds.ravel()
    best_error = None
    ties = []
    for pos in np.argsort(costs):
        if best_error is not None and costs[pos] > best_error:
            break
        y, x = divmod(int(pos), 2 * radius + 1)
        patch = region[y:y+h, x:x+w]
        error = int(np.abs(patch - target).sum(dtype=np.int64))
        if best_error is None or error < best_error:
            best_error, ties = error, []
        if error == best_error:
            ties.append((x - radius, y - radius))
    dx, dy = min(ties, key=lambda p: (p[0]**2 + p[1]**2, p[1], p[0]))
    distant = any(abs(x-dx) >= w or abs(y-dy) >= h for x, y in ties)
    return (1. - best_error / (255 * h * w * 3), dx, dy), distant


def search_icon(image, box, templates, radius, min_score, min_margin):
    """Return (XYXY box, id or None, best score, abstention reason or None).

    On abstention the input box is retained. The margin compares the best
    scores of distinct IDs. Equally scoring spatially disjoint occurrences
    of the winning ID also cause abstention.
    """
    if not isinstance(radius, int) or isinstance(radius, bool) or not 1 <= radius <= 12:
        raise ValueError("radius must be an integer from 1 to 12")
    if len(box) != 4 or any(not isinstance(v, (int, np.integer)) for v in box):
        raise ValueError("box must contain four integer coordinates")
    x0, y0, x1, y1 = map(int, box)
    width, height = image.size
    if x1 <= x0 or y1 <= y0 or x0-radius < 0 or y0-radius < 0 or x1+radius > width or y1+radius > height:
        raise ValueError("expanded box must fit inside image")
    if not 0 <= min_score <= 1 or not 0 <= min_margin <= 1:
        raise ValueError("thresholds must be in [0, 1]")
    if image.mode != "RGB":
        raise ValueError("image must be RGB")
    # Crop once. Signed arithmetic prevents uint8 wraparound.
    region = np.asarray(image.crop((x0-radius, y0-radius, x1+radius, y1+radius)), dtype=np.int16)
    h, w = y1-y0, x1-x0
    seen = set()
    blocks, ys, xs = _blocks(region, h, w, radius)
    best_by_id = []
    best_score = 0.
    ranked = []
    for ident, template in templates:
        if ident in seen:
            raise ValueError("template IDs must be unique")
        seen.add(ident)
        if template.mode != "RGB":
            raise ValueError("templates must be RGB")
        target = np.asarray(template.resize((w, h), Image.Resampling.BILINEAR), dtype=np.int16)
        sums = np.add.reduceat(np.add.reduceat(target, ys, axis=0, dtype=np.int64), xs, axis=1)
        bounds = np.abs(blocks - sums).sum(axis=(2, 3, 4))
        # Even a runner-up can force abstention. Keep every possible tie.
        upper_score = 1. - int(bounds.min()) / (255 * h * w * 3)
        ranked.append((upper_score, ident, template, bounds))
    for upper_score, ident, template, bounds in sorted(ranked, key=lambda row: -row[0]):
        if upper_score < best_score - min_margin - 1e-12:
            break
        target = np.asarray(template.resize((w, h), Image.Resampling.BILINEAR), dtype=np.int16)
        best, distant_tie = _best_placement(region, target, radius, bounds)
        best_score = max(best_score, best[0])
        best_by_id.append((best, ident, distant_tie))
    if not best_by_id:
        return list(box), None, 0.0, "low_template_similarity"
    best_by_id.sort(key=lambda item: -item[0][0])
    (score, dx, dy), ident, distant_tie = best_by_id[0]
    if score < min_score:
        return list(box), None, score, "low_template_similarity"
    patch = region[dy+radius:dy+radius+h, dx+radius:dx+radius+w]
    flat = bool(np.all(patch == patch[0, 0]))
    if flat or distant_tie or (len(best_by_id) > 1 and
                       (score == best_by_id[1][0][0] or score-best_by_id[1][0][0] < min_margin)):
        return list(box), None, score, "ambiguous_templates"
    return [x0+dx, y0+dy, x1+dx, y1+dy], ident, score, None
