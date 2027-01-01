#!/usr/bin/env python3
"""Offline, partial catalog of public schema definitions (not match observations)."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = "public_definitions/1"
# Exact first-party schema files from TFT main d3dbb84fc9d57aa25a29c82bd01369eb8919506b.
SOURCES = {
    "field": ("workstreams/ontology/fields.json", 105771,
              "2268d9ede9ec0ca69d80668f8427e5cdf200de9367d9321f3ecfca8c30cd2200", 359, "field_id"),
    "item_event": ("workstreams/items/item_event_ontology.json", 8729,
                   "b961b35c622c0aa2ba8027bade0f52fb6456b5127533a8eaca79bc4c7c2ae13b", 32, "id"),
}
EXCLUDED = ["riot_item", "community_item", "recipe", "mutator", "balance_change",
            "static_entity", "external_video", "external_question"]


def load():
    result = []
    for corpus, (rel, count_bytes, digest, count, key) in SOURCES.items():
        path = ROOT / rel
        # Refuse local substitutions; read at most the pinned size plus one byte.
        if not path.is_file() or path.resolve() != path:
            raise ValueError(f"Missing or redirected public definition source: {rel}")
        with path.open("rb") as handle:
            raw = handle.read(count_bytes + 1)
        if len(raw) != count_bytes or hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"Public definition source differs from v1 pin: {rel}")
        decoded = json.loads(raw)
        entries = decoded if corpus == "field" else decoded["event_types"]
        if (len(entries) != count or len({entry[key] for entry in entries}) != count):
            raise ValueError(f"Unexpected {corpus} count or duplicate key")
        for entry in entries:
            result.append({"corpus": corpus, "key": entry[key], "source_path": rel,
                           "scope": "ontology_field" if corpus == "field" else "ontology_event",
                           "record": entry})
    return result


def tokens(value):
    return set(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))


def search(rows, query, corpus, limit):
    terms = tokens(query)
    if not (len(query) <= 256 and 1 <= len(terms) <= 16):
        raise ValueError("Search requires 1–16 distinct words, at most 256 characters")
    matched = []
    for row in rows:
        if corpus is not None and row["corpus"] != corpus:
            continue
        words = tokens(json.dumps(row["record"], ensure_ascii=False))
        if all(any(word.startswith(term) for word in words) for term in terms):
            exact_hits = len(terms & words)
            matched.append((-exact_hits, row["corpus"], row["key"], row))
    matched.sort(key=lambda item: item[:3])
    return [item[-1] for item in matched[:limit]], len(matched)


def output(rows, operation, selected, total):
    return {"schema": VERSION, "operation": operation,
            "coverage": {"complete_full_catalog": False,
                         "available_corpora": {c: sum(r["corpus"] == c for r in rows) for c in SOURCES},
                         "excluded_full_catalog_corpora": EXCLUDED,
                         "not_match_observations": True},
            "total_matches": total, "returned": len(selected),
            "truncated": len(selected) < total,
            "records": selected}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("describe")
    find = sub.add_parser("search", help="all word prefixes, exact-token hits first")
    find.add_argument("query")
    find.add_argument("--corpus", choices=list(SOURCES))
    find.add_argument("--limit", type=int, default=20)
    exact = sub.add_parser("get", help="exact corpus and key")
    exact.add_argument("corpus", choices=list(SOURCES))
    exact.add_argument("key")
    a = p.parse_args(argv)
    try:
        rows = load()
        if a.cmd == "search":
            if not 1 <= a.limit <= 100:
                raise ValueError("Limit must be between 1 and 100")
            selected, total = search(rows, a.query, a.corpus, a.limit)
        elif a.cmd == "get":
            selected = [r for r in rows if r["corpus"] == a.corpus and r["key"] == a.key]
            total = len(selected)
        else:
            selected, total = [], 0
        print(json.dumps(output(rows, a.cmd, selected, total),
                         ensure_ascii=False, sort_keys=True, allow_nan=False))
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
