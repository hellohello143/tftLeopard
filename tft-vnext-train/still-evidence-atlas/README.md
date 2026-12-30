# Atlas still evidence sidecar

A source-bound, retrospective supplement to the Atlas match schema. Stores
reviewed screenshot fields and geometry alongside frozen model candidates.
A screenshot is not a match timeline; this format does not invent timestamps,
a game identifier, player-time availability or an exact capture patch.

## Try it

Run from this directory using Python 3.12 and the repository's existing
`tft-intelligence/workstreams/schema` package.

```sh
python -m unittest -v test_still_evidence.py
python still_store.py validate generated-fixture.json
python still_store.py build generated-fixture.json example.sqlite
python still_store.py counts example.sqlite
python still_store.py export example.sqlite example.jsonl
```

The generated example has no game pixels. The default JSONL export gives the
claim plus its exact local source and evidence, ranked alternatives, reference
catalog, and run metadata. Use `--table claims` for plain claims. Use
`python still_store.py evidence example.sqlite CLAIM_ID` to trace one record.
The database is sealed against accidental updates and read-time canonical
hash validation detects modified content. This is an integrity check, not an
authentication or access-control mechanism.

## Real diagnostic smoke test

Verified locally: 38 distinct still hashes across 17 source-family groups,
94 reference catalog entries, 46 manually reviewed body geometries, 28
manual known HUD fields, 83 manually hidden HUD fields, 54 machine HUD
predictions (50 unknown; four unpromoted candidates). In total 258 claim
records passed JSON Schema, SQLite integrity/foreign-key checks, complete
roundtrip, JSONL export, and evidence lookup. No machine claim is admitted as
a known fact. Three same-hash competing group declarations and fourteen
unbound item records were flagged, not silently joined.

This is an integration smoke test, not an independent accuracy benchmark.
No exact capture dates or patches are independently established in this
import. The published aggregate excludes source rows and pixels; real
diagnostic files remain local. No personal or game timeline is inferred.
