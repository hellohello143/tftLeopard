"""Offline review of changes between sparse, adjudicated visible HUD readings."""
import argparse
import bisect
import hashlib
import json
import re
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

SCHEMA = "tftleopard-temporal-review-brackets/1"
INDEX = "tftleopard-timed-inference-scheduler/1.0"
FIELDS = ("phase.round_raw", "lobby.level", "economy.gold")
MAX_BYTES = 64 * 1024 * 1024


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def isdigest(x):
    return isinstance(x, str) and re.fullmatch("[0-9a-f]{64}", x) is not None


def key(x):
    return isinstance(x, str) and 0 < len(x.strip()) <= 256 and x.strip().lower() not in {"unknown", "unresolved"}


def strict(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_BYTES, "invalid or excessive JSON bytes")
    def unique(pairs):
        out = {}
        for k, v in pairs:
            require(k not in out, "duplicate JSON key")
            out[k] = v
        return out
    def invalid(_):
        raise ValueError("non-finite JSON number")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def exact(t):
    return [t.numerator, t.denominator]


def value_ok(field, value):
    if field == FIELDS[0]:
        return isinstance(value, str) and re.fullmatch(r"[1-9][0-9]?-[1-9][0-9]?", value) is not None
    return type(value) is int and (1 <= value <= 20 if field == FIELDS[1] else 0 <= value <= 999999)


def context(row):
    ctx = row.get("context") or {}
    vals = tuple(ctx.get(k) for k in ("segment_id", "camera_id", "view", "phase"))
    if (ctx.get("reviewed") is True and key(ctx.get("reviewer_id")) and
            all(key(v) for v in vals) and vals[2] == "own"):
        return vals
    return None


def safe_join(left, right):
    interval = right.get("interval") or {}
    return (interval.get("previous_frame_id") == left["frame_id"] and
            interval.get("previous_source_sha256") == left["source_sha256"] and
            interval.get("reviewed") is True and key(interval.get("reviewer_id")) and
            interval.get("state") == "clear" and interval.get("camera_cut") is False and
            left.get("frame_size") == right.get("frame_size"))


def plan(index_bytes, review_bytes, *, budget=16, max_adjacent_ms=300):
    """Return a label-free review queue and separate restricted audit, never event truth."""
    require(type(budget) is int and 0 < budget <= 10000, "invalid review budget")
    require(type(max_adjacent_ms) is int and 0 < max_adjacent_ms <= 1000, "invalid gap")
    idx, rv = strict(index_bytes), strict(review_bytes)
    require(isinstance(idx, dict) and isinstance(rv, dict), "expected JSON objects")
    asset = idx.get("asset_sha256")
    index_sha = digest(index_bytes)
    require(idx.get("schema_version") == INDEX and isdigest(asset), "invalid timestamp index")
    require(rv.get("schema_version") == SCHEMA and rv.get("asset_sha256") == asset and
            rv.get("index_sha256") == index_sha, "receipt not bound to exact asset and index")
    tier = rv.get("purpose")
    require((idx.get("basis"), tier) in {("generated_fixture_pts", "generated_fixture"),
            ("reviewed_explicit_pts", "authorized_development")}, "unapproved purpose or timestamp basis")
    require(rv.get("single_game_single_own_pov_reviewed") is True and key(rv.get("reviewer_id"))
            and key(rv.get("game_id")) and key(rv.get("own_pov_id"))
            and rv.get("development_only_not_held_out") is True and rv.get("local_review_permitted") is True,
            "missing caller-reviewed same-game/own-POV/development scope")
    rows = idx.get("rows")
    require(isinstance(rows, list) and 0 < len(rows) <= 500000, "invalid frame list")
    times, locations, regions = [], {}, []
    prior_ctx = None
    group = 0
    for i, r in enumerate(rows):
        require(isinstance(r, dict), "invalid frame row")
        f, tb, pts, size = r.get("frame_id"), r.get("time_base"), r.get("pts"), r.get("frame_size")
        require(key(f) and f not in locations and isdigest(r.get("source_sha256")) and
                r.get("timestamp_reviewed") is True and key(r.get("timestamp_reviewer_id")), "invalid frame key")
        require(type(pts) is int and -(2**63) <= pts < 2**63 and isinstance(tb, list) and len(tb) == 2 and
                all(type(v) is int and 0 < v < 2**32 for v in tb), "invalid PTS")
        require(isinstance(size,list) and len(size)==2 and all(type(v) is int and v>0 for v in size),
                "invalid native dimensions")
        t = pts * Fraction(*tb)
        require(not times or times[-1] < t, "non-increasing presentation time")
        ctx = context(r)
        if not i or ctx is None or ctx != prior_ctx or not safe_join(rows[i-1], r) or (t - times[-1])*1000 > max_adjacent_ms:
            group += 1
        regions.append(group if ctx is not None else None)
        times.append(t)
        locations[f] = i
        prior_ctx = ctx

    labels = rv.get("readings")
    require(isinstance(labels, list) and len(labels) <= len(rows)*len(FIELDS), "invalid readings")
    by = defaultdict(list)
    seen = set()
    for l in labels:
        require(isinstance(l,dict), "invalid reading")
        f, field = l.get("frame_id"), l.get("field")
        require(key(f) and f in locations and field in FIELDS and (f,field) not in seen, "invalid or duplicate reading")
        j = locations[f]
        seen.add((f,field))
        require(l.get("source_sha256") == rows[j]["source_sha256"] and l.get("reviewed_by_human") is True and
                key(l.get("reviewer_id")), "unbound or unreviewed reading")
        status = l.get("status")
        require(status in ("visible", "hidden", "ambiguous") and "value" in l, "invalid status")
        require(value_ok(field,l["value"]) if status=="visible" else l["value"] is None, "invalid reviewed value")
        if regions[j] is not None:
            by[(regions[j],field)].append((j,status,l["value"]))

    def locator(i):
        r = rows[i]
        return {k:r[k] for k in ("frame_id","source_sha256","pts","time_base")}

    audits, pending = [], defaultdict(list)
    for (_,field), items in sorted(by.items()):
        prev = None
        for i,status,v in sorted(items):
            if status != "visible":
                prev = None  # never join across explicit unreadable evidence
                continue
            if prev is not None and v != prev[1]:
                left = prev[0]
                duration = times[i]-times[left]
                audit = {"field":field, "left":locator(left), "right":locator(i),
                         "left_value":prev[1], "right_value":v,
                         "presentation_window":"(left,right]", "width_seconds":exact(duration),
                         "exact_event_time":None,"action":None,"event_count":None}
                if i>left+1:
                    midpoint = (times[left]+times[i])/2
                    k = bisect.bisect_left(times, midpoint,left+1,i)
                    candidates = [n for n in (k-1,k) if left<n<i]
                    target = min(candidates,key=lambda j:(abs(times[j]-midpoint),j))
                    worst = max(times[target]-times[left],times[i]-times[target])
                    gain = duration-worst
                    audit.update(proposed_frame_id=rows[target]["frame_id"],
                                 max_subwindow_seconds_if_readable=exact(worst))
                    pending[target].append((field, gain))
                else:
                    audit.update(proposed_frame_id=None,max_subwindow_seconds_if_readable=None)
                audits.append(audit)
            prev = (i,v)
    # Probe all fields requesting the same frame together. Gain is a geometric
    # bound conditional on a readable review, not an information-gain estimate.
    order = sorted(pending,key=lambda j:(-sum(g for _,g in pending[j]),-len(pending[j]),j))[:budget]
    requests = [dict(**locator(j), fields=sorted(f for f,_ in pending[j])) for j in order]
    receipt = {"schema_version":SCHEMA, "asset_sha256":asset, "index_sha256":index_sha,
               "review_sha256":digest(review_bytes), "purpose":tier,
               "max_adjacent_ms":max_adjacent_ms,"budget":budget}
    return (dict(receipt,kind="review_requests",requests=requests),
            dict(receipt,kind="restricted_audit",windows=audits,frame_requests_before_budget=len(pending)))


def read(path):
    with path.open("rb") as stream:
        data=stream.read(MAX_BYTES+1)
    require(len(data)<=MAX_BYTES, "input exceeds size limit")
    return data


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("index",type=Path)
    cli.add_argument("reviews",type=Path)
    cli.add_argument("--budget",type=int,default=16)
    cli.add_argument("--max-adjacent-ms",type=int,default=300)
    cli.add_argument("--audit",action="store_true",help="emit separate restricted endpoint audit instead of review queue")
    args=cli.parse_args()
    result=plan(read(args.index),read(args.reviews),budget=args.budget,max_adjacent_ms=args.max_adjacent_ms)
    print(json.dumps(result[int(args.audit)],sort_keys=True,allow_nan=False))


if __name__ == "__main__":
    main()
