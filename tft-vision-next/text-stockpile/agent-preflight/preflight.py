"""Metadata-only planner for local historical terminal-field coverage. No network."""
import argparse
import contextlib
import json
from pathlib import Path
import re
import sqlite3
import sys

STOCKPILE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(STOCKPILE))
from query_v2 import CORPORA, SCHEMA, digest

ENUMS = {
    "grain": ("terminal_variant", "unique_match", "frame", "event", "unit_instance"),
    "purpose": ("retrospective_local_coverage", "decision_time", "model_training", "redistribution"),
}
KNOWN_FIELDS = frozenset(f for cap in CORPORA.values() for f in cap["fields"])
OPTIONAL = {"patch", "region", "publisher_revision", "complete_only", "limit"}
META = {
    "corpora": {"corpus", "version", "sha256", "metadata_sha256", "license_declared"},
    "completed_corpora": {"corpus"},
}
FACETS = {
    "patch": ({"source_reported", "filename_build", "verified_game_patch"}, r"[0-9]+(?:\.[0-9]+){1,3}[a-zA-Z]?"),
    "region": ({"filename_region", "publisher_scope", "verified_match_region"}, r"[a-zA-Z][a-zA-Z0-9]{1,9}"),
}

def parse_request(q):
    if type(q) is not dict or not {"grain", "purpose", "fields"} <= q.keys() or q.keys() - (ENUMS.keys() | OPTIONAL | {"fields"}):
        raise ValueError("invalid request keys")
    if any(q[k] not in values for k, values in ENUMS.items()):
        raise ValueError("invalid grain or purpose")
    fs = q["fields"]
    if type(fs) is not list or not 1 <= len(fs) <= 12 or any(type(f) is not str or f not in KNOWN_FIELDS for f in fs) or len(set(fs)) != len(fs):
        raise ValueError("fields must be distinct supported top-level fields (1..12)")
    for k, (modes, pattern) in FACETS.items():
        if k in q:
            v = q[k]
            if type(v) is not dict or set(v) != {"mode","value"} or type(v["mode"]) is not str or v["mode"] not in modes or type(v["value"]) is not str or len(v["value"]) > 32 or not re.fullmatch(pattern, v["value"]):
                raise ValueError("invalid typed facet")
    for k, default, hi in (("publisher_revision", 1, 100000), ("limit", 100, 50000)):
        n = q.get(k, default)
        if type(n) is not int or not 1 <= n <= hi:
            raise ValueError("integer request bound exceeded")
    if type(q.get("complete_only", True)) is not bool:
        raise ValueError("invalid complete_only")
    return q

def allow_metadata(action, table, col, db, trigger):
    if action == sqlite3.SQLITE_PRAGMA and db == "main" and trigger is None and (
        (table == "table_list" and col is None) or (table == "table_xinfo" and col in SCHEMA)
    ):
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_READ and db == "main" and trigger is None and col in META.get(table, set()):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY

def metadata(root, corpus):
    p = root / CORPORA[corpus]["file"]
    if not p.is_file():
        return None, "local_export_missing"
    # No immutable=1: improperly ignoring a live WAL may expose stale catalog state.
    try:
        with contextlib.closing(sqlite3.connect(p.resolve().as_uri()+"?mode=ro", uri=True, timeout=1)) as c:
            c.execute("PRAGMA trusted_schema=OFF")
            c.execute("PRAGMA query_only=ON")
            c.execute("BEGIN")  # Keep all schema/metadata checks in one read transaction.
            c.set_authorizer(allow_metadata)
            kinds = {r[1]: r[2] for r in c.execute("PRAGMA main.table_list")}
            if any(kinds.get(t) != "table" for t in SCHEMA):
                return None, "invalid_export_schema"
            for table, columns in SCHEMA.items():
                ordinary = {r[1] for r in c.execute(f"PRAGMA main.table_xinfo({table})") if r[6] == 0}
                if not columns <= ordinary:
                    return None, "invalid_export_schema"
            # Both membership and metadata belong to this single read snapshot.
            rows = c.execute("""SELECT m.version,m.sha256,m.metadata_sha256,
                    CASE WHEN m.license_declared IS NULL OR m.license_declared='' THEN 0 ELSE 1 END
                FROM corpora m JOIN completed_corpora d ON m.corpus=d.corpus
                WHERE m.corpus=? LIMIT 2""", (corpus,)).fetchall()
        if len(rows) != 1:
            return None, "missing_incomplete_or_ambiguous_metadata"
        v, archive, publisher, lic = rows[0]
        if type(v) is not int or not 1 <= v <= 100000 or not digest(archive) or not digest(publisher):
            return None, "invalid_metadata"
        return {"publisher_revision": v, "archive_sha256": archive, "publisher_metadata_sha256": publisher,
                "license_declaration_present": bool(lic), "rights_verified": False}, None
    except (OSError, sqlite3.Error):
        return None, "metadata_unavailable"

def plan(root, request):
    q = parse_request(request)
    out = []
    for corpus, cap in CORPORA.items():
        meta, error = metadata(Path(root), corpus)
        reasons = [error] if error else []
        if q["purpose"] != "retrospective_local_coverage":
            reasons.append("retrospective_local_coverage_only")
        if q["grain"] != "terminal_variant":
            reasons.append("terminal_variant_grain_only")
        missing = sorted(set(q["fields"]) - set(cap["fields"]))
        if missing:
            reasons.append("field_adapter_unavailable")
        if meta and "publisher_revision" in q and q["publisher_revision"] != meta["publisher_revision"]:
            reasons.append("publisher_revision_mismatch")
        args = []
        if "patch" in q:
            mode, value = q["patch"]["mode"], q["patch"]["value"]
            if mode == "source_reported" and cap["patch_field"]:
                args += ["--patch", value]
            elif mode == "filename_build" and cap["build_field"]:
                args += ["--build", value]
            else:
                reasons.append("patch_evidence_strength_unsupported")
        if "region" in q:
            mode, value = q["region"]["mode"], q["region"]["value"]
            if mode == "filename_region" and cap["region_mode"] == "source_filename_raw":
                args += ["--region", value]
            elif mode == "publisher_scope" and cap["region_mode"] == "publisher_declared_euw_scope_only" and value.casefold() == "euw":
                args += ["--region", value]
            else:
                reasons.append("region_evidence_strength_or_value_unsupported")
        row = {"corpus": corpus, "status": "unsupported" if reasons else "queryable_if_authorized",
               "reasons": reasons, "unsupported_fields": missing, "source": meta}
        if not reasons:
            row["query_v2_subcommand_argv"] = ["coverage", corpus, "--revision", str(meta["publisher_revision"]),
                "--limit", str(q.get("limit",100))] + (["--complete-only"] if q.get("complete_only",True) else []) + args + [
                arg for f in q["fields"] for arg in ("--field", f)]
        out.append(row)
    return {"version": 1, "verified_matching_rows": None, "terminal_payloads_read": 0, "candidates": out}

def read_request(stream):
    raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("request too large")
    def pairs(v):
        d = dict(v)
        if len(d) != len(v):
            raise ValueError("duplicate JSON key")
        return d
    return json.loads(raw, object_pairs_hook=pairs)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=STOCKPILE)
    a = p.parse_args()
    try:
        print(json.dumps(plan(a.root, read_request(sys.stdin.buffer)), indent=2, allow_nan=False))
    except (ValueError, UnicodeError, RecursionError):
        p.exit(2, "invalid preflight request; see README\n")
