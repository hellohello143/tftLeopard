# Exact archived provider ID/version change census

This tool compares adjacent **generic Data Dragon CDN coordinates** 16.1.1 through
16.24.1 for champion, item and trait in **en_US only**. It is not a gameplay patch
diff, version alias map, live availability check, identity transfer across
different IDs, or model benchmark. The previous readiness tool checked source
metadata, not typed row membership/changes.

It reuses 69 exact source snapshots in the read-only historical database plus
three separately archived derived tables at 16.24.1. The database, manifests and
tables must match exact local SHA-256 pins; a nonempty WAL is refused. Historical
row hashes and source URLs/counts are checked against the saved source records.
The current champion/trait source declarations include expected counts and
provider/source metadata. The current item manifest pins the derived table count,
not the original source's per-version row count. The current item builder maps
the provider data into derived fields. **Presence/absence claims are only about
the locally archived rows**, especially the derived 16.24.1 item table; no claim
is made that a raw remote provider row or playable entity was actually removed.

Each comparison counts exact unambiguous provider ID intersections, IDs present
only on one side, ambiguous/invalid ID rows, and observed typed field changes.
Provider dictionary key and display name are compared separately, not substituted
for provider ID; champion tier and cost are compared as integers. Missing, null,
invalid type/value and missing snapshot remain distinct from no change. IDs
cannot be declared absent when the relevant namespace contains invalid IDs.
No fuzzy name joins, aliases or cross-locale comparisons are used. Images,
descriptions, item stats, traits mechanics and other fields are outside this
strict common-field scope.

The actual local census covers **32,566 archived rows, 72 endpoint snapshots,
69 per-kind adjacent comparisons**. The largest discontinuity is 16.22.1 →
16.23.1: no shared exact champion or trait IDs (344→94 and 355→50 rows),
and 124 shared item IDs (1,188→171 rows), with 123 of those shared IDs changing
dictionary key. Do not infer that ordinary patches removed entire rosters:
provider identifier and export scope change can explain discontinuities.

16.23.1 → 16.24.1 is much narrower: 94/94 champion IDs unchanged in compared
fields; 50/50 trait IDs unchanged; 170 exact shared item IDs (169 fully known
equal, one changed display name) and one additional ID in the older archive.
No exact live TFT patch/build/region/queue or post-hotfix linkage is established.

From this package on the approved private local archive:
```sh
python -B diff.py
python -B -m unittest -v
```
The included JSON is aggregate-only. No individual IDs/names/rows, source gameplay
media, or private databases are copied into this package. Six tests pass,
including one actual corpus regression plus generated unknown/missing/ambiguous
ID/changed-key cases. Inputs remain local and are not automatically fetched.
