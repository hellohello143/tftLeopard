# Current archived static relationship readiness

This tool audits exact local provider relationship availability, separately from
semantic equality and version/locale work. It verifies the ten pinned local
files, Data Dragon 16.24.1 endpoint/version, a separately archived
CommunityDragon tft/19.2 champion source (source Set 19 claim only), and
the generic CommunityDragon 16.24 item archive. Nothing is downloaded. This is
not an independent live patch/build or gameplay verification.

Actual publisher champion and trait records (94/50) provide no explicit
unit–trait or reciprocal relationship fields. All 170 derived publisher item
records lack direct recipe/component relationship fields. The absence from a
derived table does not establish absence in raw publisher item data (not loaded
by this audit); missing relationships are **unknown**, not empty.

The separate champion export has 94 exact matching provider IDs and names.
Its `cost` is equal to the publisher `tier` for 94/94; its `price` equals
publisher `cost` for 94/94. Comparing cost to cost disagrees for 4/94.
This verifies observed equality/difference, not interchangeable semantic
definitions. Its 192 source trait key occurrences uniquely resolve under the
existing explicit normalize/remove-19/key convention, with 47 distinct
publisher trait IDs and zero collision/dangling counts. None of the 192 source
keys is a literal publisher trait ID. The independently loaded derived trait
catalog agrees with all 50 candidate association lists. These are normalized
external candidates, not direct publisher relationships.

The generic external item archive has 1,917 definitions, 199 recipe records
with no dangling refs, 124 one-to-one exact-string publisher ID candidates,
and 39 archived recipe outputs among those candidates. There are 35 archived
mutator listings and no Set 19 listing at that exact external coordinate.
Thus those links are not a live/current recipe bridge. Existing item tools
already handle recipe/mutator integrity; this audit adds the explicit publisher
absence boundary and typed cross-source field relationship census.

From this directory with the approved private local archive:
```sh
python -B relationships.py
python -B -m unittest -v
```
The opt-in local `--query` accepts JSON via stdin with `scope:"DataDragon"`,
`version:"16.24.1"`, `locale:"en_US"`, `kind:"champion"|"item"`, and
an exact `provider_id`. It always leaves publisher relationships null when
unsupported; an optional separately typed **external candidate** can expose
normalized candidate IDs for champions or count of exact ID and external recipe
candidates for items. It does not expose component IDs, fuzzy match names,
guess joins across locale/version, or return a verified gameplay relationship.
Unknown or ambiguous IDs remain unknown. Inputs and any query result are local
reference data; no raw provider records are included in this package.

Six tests pass (actual pinned archive plus generated wrong scope, null/missing,
type-invalid, duplicate ID/key, ambiguous/dangling candidate cases). Aggregate
JSON has no per-entity IDs/names, raw sources, media or rights claims.
