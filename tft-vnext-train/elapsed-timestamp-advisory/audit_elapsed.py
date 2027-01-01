"""Compare legacy and exact elapsed clocks offline. Advisory only; no calibration changes."""
import argparse
from bisect import bisect_right
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

VISION_SCHEMA = "tft-vision/0.3.1"
VISION_BLOB = "82a20ec34340f0767e5cac265b1eeea490a46cb2"
AUDIT_SCHEMA = "tft-elapsed-advisory/1"

def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result

def _invalid(_):
    raise ValueError("Invalid JSON constant")

def _load(text):
    result = json.loads(text, object_pairs_hook=_object, parse_constant=_invalid)
    if not isinstance(result, dict):
        raise ValueError("Expected JSON object")
    return result

def _integer(value):
    return type(value) is int

def audit(lines, profile_bytes):
    """Consume an ordinal-0-based legacy stream; return aggregate counts only."""
    profile = _load(profile_bytes)
    digest = sha256(profile_bytes).hexdigest()
    asset = profile.get("asset_sha256")
    if not isinstance(asset, str) or not re.fullmatch(r"[0-9a-f]{64}", asset):
        raise ValueError("Invalid asset digest")
    if profile.get("source_class") not in ("synthetic_fixture", "authorized_gameplay"):
        raise ValueError("Unsupported source class")
    starts, ends = [], []
    if not isinstance(profile.get("segments"), list):
        raise ValueError("Missing segments")
    for seg in profile["segments"]:
        if not isinstance(seg, dict):
            raise ValueError("Invalid segment")
        start, end = seg.get("start_us"), seg.get("end_us")
        if not (_integer(start) and _integer(end) and 0 <= start < end
                and (not ends or start >= ends[-1])):
            raise ValueError("Expected ordered non-overlapping integer boundaries")
        starts.append(start)
        ends.append(end)
    def segment(elapsed):
        i = bisect_right(starts, elapsed) - 1
        return i if i >= 0 and elapsed < ends[i] else None
    n = changed = disagreements = max_delta = 0
    origin = previous = None
    for line in lines:
        row = _load(line)
        if (row.get("schema_version") != VISION_SCHEMA
                or row.get("asset_sha256") != asset
                or row.get("calibration_sha256") != digest
                or row.get("source_class") != profile["source_class"]):
            raise ValueError("Row schema or provenance mismatch")
        if not _integer(row.get("sample_index")) or row["sample_index"] != n:
            raise ValueError("Expected unbroken ordinal sequence starting at zero")
        pts, tb = row.get("pts"), row.get("time_base")
        if not _integer(pts) or not isinstance(tb, str) or not re.fullmatch(r"[1-9][0-9]*(?:/[1-9][0-9]*)?", tb):
            raise ValueError("Invalid native timestamp")
        absolute = pts * Fraction(tb) * 1_000_000
        t = round(absolute)
        if previous is not None and t <= previous:
            raise ValueError("Non-increasing rounded source time")
        if origin is None:
            origin = absolute
        legacy = t - round(origin)
        exact = round(absolute - origin)
        if (not _integer(row.get("source_time_us")) or row["source_time_us"] != t
                or not _integer(row.get("elapsed_us")) or row["elapsed_us"] != legacy):
            raise ValueError("Row is inconsistent with legacy clock")
        changed += legacy != exact
        disagreements += segment(legacy) != segment(exact)
        max_delta = max(max_delta, abs(legacy - exact))
        previous = t
        n += 1
    if not n:
        raise ValueError("Empty observation stream")
    return {"schema_version": AUDIT_SCHEMA, "source_vision_blob": VISION_BLOB,
            "samples": n, "elapsed_disagreements": changed,
            "profile_interval_disagreements": disagreements,
            "max_abs_elapsed_delta_us": max_delta}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy_jsonl", type=Path)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    try:
        with args.legacy_jsonl.open(encoding="utf-8") as lines:
            result = audit(lines, args.profile.read_bytes())
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True, allow_nan=False))

if __name__ == "__main__":
    main()
