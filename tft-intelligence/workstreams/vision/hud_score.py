"""Score sampled HUD observations against reviewed labels without exporting pixels."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re


def timestamp(row):
    pts = row.get("pts")
    base = row.get("time_base")
    if type(pts) is not int or not isinstance(base, str) or not re.fullmatch(r"[0-9]+/[0-9]+", base):
        raise ValueError("Invalid timestamp")
    try:
        scale = Fraction(base)
    except ZeroDivisionError as exc:
        raise ValueError("Invalid time base") from exc
    if scale <= 0:
        raise ValueError("Invalid time base")
    return (pts, base), pts * scale


def indexed_rows(rows):
    previous = None
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Expected a sample object")
        key, time = timestamp(row)
        if previous is not None and time <= previous:
            raise ValueError("Timestamps must strictly increase")
        previous = time
        yield key, row


def score(rows, truth):
    asset = truth.get("asset_sha256")
    if not isinstance(asset, str) or not re.fullmatch("[0-9a-f]{64}", asset):
        raise ValueError("Invalid asset hash")
    fields = truth.get("fields")
    if (not isinstance(fields, list) or not fields or
            any(not isinstance(f, str) or not f.strip() for f in fields) or len(set(fields)) != len(fields)):
        raise ValueError("Invalid fields")
    samples = truth.get("samples")
    if not isinstance(samples, list) or not samples:
        raise ValueError("Invalid samples")
    labels = {}
    for key, sample in indexed_rows(samples):
        lab = sample.get("labels")
        if not isinstance(lab, dict) or set(lab) != set(fields):
            raise ValueError("Truth field coverage mismatch")
        for v in lab.values():
            if not ((isinstance(v, str) and v.strip()) or v is None or
                    (type(v) is dict and set(v) == {"unknown"} and v["unknown"] is True)):
                raise ValueError("Invalid truth label")
        labels[key] = lab
    counters = ("correct", "wrong", "withheld_readable", "hidden_false_accept", "hidden", "unreadable")
    counts = {f: dict.fromkeys(counters, 0) for f in fields}
    for key, row in indexed_rows(rows):
        if row.get("asset_sha256") != asset:
            raise ValueError("Asset hash mismatch")
        if key not in labels:
            raise ValueError("Unexpected or duplicate timestamp")
        observations = row.get("observations", [])
        if not isinstance(observations, list):
            raise ValueError("Invalid observations")
        by_field = {}
        for obs in observations:
            if not isinstance(obs, dict) or not isinstance(obs.get("field"), str):
                raise ValueError("Invalid observation")
            field = obs["field"]
            if field in by_field:
                raise ValueError("Duplicate observation")
            if field in counts:
                if obs.get("status") not in ("machine_candidate", "unknown"):
                    raise ValueError("Invalid observation status")
                if (obs["status"] == "machine_candidate") != (obs.get("value") is not None):
                    raise ValueError("Observation status/value mismatch")
            by_field[field] = obs.get("value")
        for field, label in labels.pop(key).items():
            value = by_field.get(field)
            c = counts[field]
            if label is None:
                c["hidden"] += 1
                if value is not None:
                    c["hidden_false_accept"] += 1
            elif isinstance(label, dict):
                c["unreadable"] += 1
            elif value is None:
                c["withheld_readable"] += 1
            elif value == label:
                c["correct"] += 1
            else:
                c["wrong"] += 1
    if labels:
        raise ValueError("Missing timestamps")
    totals = {k: sum(c[k] for c in counts.values()) for k in counters}
    for c in [*counts.values(), totals]:
        denominator = c["correct"] + c["wrong"] + c["withheld_readable"]
        c["accuracy"] = c["correct"] / denominator if denominator else None
    return {"totals": totals, "per_field": counts}


def score_files(observations, truth_file):
    truth_bytes = Path(truth_file).read_bytes()
    digest = hashlib.sha256()

    def rows():
        with Path(observations).open("rb") as stream:
            for line in stream:
                digest.update(line)
                yield json.loads(line)

    result = score(rows(), json.loads(truth_bytes))
    result["observations_sha256"] = digest.hexdigest()
    result["truth_sha256"] = hashlib.sha256(truth_bytes).hexdigest()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("observations", type=Path, help="observations.jsonl from the replay reader")
    parser.add_argument("truth", type=Path, help="reviewed truth JSON for exactly these timestamps")
    args = parser.parse_args()
    try:
        print(json.dumps(score_files(args.observations, args.truth), indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
