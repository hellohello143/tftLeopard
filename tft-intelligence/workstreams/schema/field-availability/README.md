# Exact-scope Atlas field availability (local research)

The existing Atlas `inspect` command has release-wide coverage by mode/access/status; `evidence` retrieves individual claims, source locators and rights notes. This additive command answers a narrower question: does an authorized local release contain assertions about these named fields **for one exact patch, one exact run, one dataset class, and one split**, and what type of assertions/evidence links are present? It returns no fact values, individual observations, confidence, source locators, rights notes, pointers, entity/game IDs or raw rows.

Python 3.9+ / SQLite 3.37+, standard library only. Provide an existing trusted local Atlas 1.0.0 database and one UTF-8 JSON object on stdin:
```sh
python availability.py /local/authorized-atlas.sqlite < /local/scoped_request.json
```
The exact request contains all of these fields:
```json
{
  "release_payload_sha256": "<64 lowercase hex characters from verified release>",
  "patch_id": "<exact internal patch>",
  "set_id": "<exact set>",
  "game_version": "<exact stored version>",
  "queue": "<exact queue>",
  "locale": "<exact locale>",
  "run_id": "<exact run>",
  "run_config_sha256": "<64 lowercase hex characters>",
  "dataset_class": "real",
  "split": "train",
  "fields": ["economy.gold", "shop.slot.champion"]
}
```
Replace placeholders with actual exact stored values, not guessed aliases, and confirm rights/split locally first. Token fields are 1–128 identifier characters (alphanumeric, underscore, dash, dot, colon); only supported token form is accepted. Class `real` or `synthetic`; split `train`, `validation`, `test`, `unsplit`. No default/wildcard/case-fold or fallback. Fields are distinct exact tokens (1–16), request ≤8 KiB. Schema, release-declared payload digest, whole patch tuple and run/config must match. A wrong identity fails; an empty scope yields zero games/claims; no automatic widen. The metadata digest is **not recomputed** from values or the DB, so use an independently verified and trusted local release. This is neither a replacement for the full Atlas verify command nor a security sandbox for arbitrary SQLite files.

## What counts mean
- `games_in_patch_class_split`: game records in the scope. The run may not have processed them all; no denominator for observation completeness is implied.
- `assertion_count`: stored claims, not distinct observations or subjects, independent games or labels. `mode_status_access_counts` retains exact schema terms.
- `disposition_counts`: known observed, annotated, API-reported, inferred candidate or derived-not-observed counts separately; explicit unknown, not visible, not applicable, withheld/redacted and ambiguous counts separately. These preserve existing status/mode, not an independent judgment or promotion to a canonical field value. Known observed is the recorded mode/status, not proof of correctness.
- `availability:no_assertion_recorded` is distinct from explicit unknown or zero and cannot prove the field was unobserved in a game.
- `evidence_link_counts`: direct evidence links, lineage edge without direct link, or neither. An edge alone does not prove ancestors are valid nor confirm truth. No lineage values are traversed. In-scope dangling direct links or incompatible game/class associations fail.
- `direct_source_counts`: distinct claims with a linked source of each source-kind/declared-rights pair. A claim can have multiple source categories; do not sum as unique claims. Direct links only. No raw data or actual license text; declarations are not verified rights.
- Research-only: `pov` and retrospective claims remain separate. `pov` is a recorded access mode, not proof the fact is available at a particular cutoff. Use the existing cutoff-bound state adapter, not this retrospective summary, for appropriately authorized decision analyses.

The command is read-only, executes one saved snapshot transaction, validates ordinary table shape, uses fixed parameterized SQL, selects count aggregates only, and denies fact values, source locator/rights notes, evidence pointers, other raw fields, writes and attach through an authorizer. Its SQLite progress budget is approximately 10M VM operations / 3s, with no partial results on timeout or invalid metadata. Root file access and trusted local execution remain the operator's responsibility. Aggregate counts and field names can still reveal sensitive dataset characteristics: keep outputs local and out of held-out decision contexts, and independently review permission before any publication.

## Verification

Run `python -m unittest -v test_availability` in this directory. Seven tests use only the deliberately generated Atlas example copy and adversarial mutations (exact run/patch mismatch, class/split isolation, unknown/redacted/absent separation, same-source deduplication, invalid source links, query privacy and schema/input rejection). The saved `GENERATED-CHECK.json` is a metadata-only read of the existing example; five requested fields, six assertions, one field without an assertion, zero assertion values returned. Not a gameplay or accuracy benchmark; no real evidence DB inspected in this release.
