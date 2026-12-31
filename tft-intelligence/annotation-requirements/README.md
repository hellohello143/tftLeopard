# Annotation acquisition requirements planner

The ontology describes 359 potential fields; it is not a populated dataset. Existing Atlas field availability summarizes actual stored claims in one scoped release, and the static catalog/agent-task definitions describe semantics. Neither gives an acquisition checklist that asks what evidence needs to be collected before a specific field could become a usable annotation. This additive, local planning tool covers **56 curated minimum-bundle fields in 9 packs**: core UI, economy, board geometry, bench, shop, items, combat, actions and terminal results. It does not exhaustively curate all ontology fields or infer values.

`packs.json` pins the exact ontology dictionary and each selected field's method, role and grain; drift, forbidden fields or API/visual source mismatch reject on load. For each curated field it specifies permissible source kinds, exact review/visibility prerequisites, and practical annotation instructions. A single still is not enough for a persistent instance track, verified shop revision, action timing, item lifecycle or combat event. Terminal API fields are distinct from contemporaneous HUD/board state. Explicit hidden/ambiguous/no-assertion must stay different from observed empty or zero. All tasks are offline completed-game planning only.

## Input and run

From this directory, Python 3.9+ (standard library):
```sh
python planner.py < /local/typed_plan_request.json
```
Minimal request to generate a collection checklist without any receipts:
```json
{
  "scope":{"set_id":"fixture","game_version":"fixture.1","queue":"fixture","locale":"en_US","hud_layout":"fixture640","dataset_class":"synthetic"},
  "purpose":"offline_annotation_planning",
  "packs":["core_ui","board","bench","shop","items","economy","combat","actions","terminal"],
  "fields":["unobservable.prng_seed"],
  "receipts":[]
}
```
Use real exact locally confirmed scope labels when planning a real source. Scope is caller-declared, not verified by this tool. Requests accept up to nine exact pack names and 64 explicit stable field tokens (96 total selected fields); unknown/known-but-uncurated/intentionally unobservable fields are separate no-recipe outcomes. No aliases or inferred fields. Up to 256 receipt metadata records, total request max 128 KiB.

An optional receipt describes **metadata about coverage**, not a raw observation. Exact keys:
- `field_id`, `scope` (same keys as above), `source_kind` (`still`, `video`, `terminal_api`, `static_catalog`), `source_sha256` (lowercase 64 hex), `local_analysis_authorized_declared` (boolean).
- `stage`: `source_only` means source metadata was declared and `review:null`. It is not a downloaded source or a label.
- `reviewed_metadata` requires `review` keys `annotation_receipt_sha256`, `independent_human_review_declared:true`, `visible_known`, `explicit_unavailable`, `independent_groups` with nonnegative bounded integer counts, at least one reviewed example/group, group count no more than the example count. These are independently supplied declarations, not source verification.
- `conditions`: distinct exact prerequisite tokens from the recipe/condition vocabulary. Visual metadata must exactly match declared set/version/queue/locale/layout/class, and appropriate source kind/conditions. Terminal API/static records have no HUD surface; use explicit `not_applicable` locale/layout and still match exact set/version/queue/class. Terminal is accepted only for the terminal pack. Do not infer verified patch/queue/geometry from a publisher revision, population or a filename. A source linked by a caller never upgrades its rights.

Output is a bounded per-field readiness checklist. `compatible_positive_review_metadata_attested` means the supplied review metadata shape, scope and conditions passed, not that actual evidence was validated. Other states distinguish compatible source without labels, reviewed unavailable-only, missing positive review conditions, incompatible scope/source/authorization, or no source metadata. `receipt_metadata_counts` counts supplied metadata receipts, not unique games or sources; duplicate field/source digest is rejected to avoid simplistic inflation. It deliberately does not pool label counts or estimate unique coverage. Source/review hashes and actual row values never appear in the result. Required acquisition steps remain explicit even when metadata suggests coverage: independent actual source/hash/perspective/annotation, split and rights review still must happen through the existing project tools. No actual evidence validated, no source rows read, no rights or model capability verified. Even metadata aggregates may be private; review before sharing.

## Validation

Seven generated metadata tests passed: exact ontology pin and field lint, forbidden/unconfigured/unknown distinction, terminal vs visual/temporal separation, scope/class/authorization mismatch, unavailable/source-only/missing conditions versus positive metadata, no raw digest echo and bounded/duplicate/unattested receipt rejection. Run `python -m unittest -v test_planner`. The saved `GENERATED-CHECK.json` uses six fictional metadata receipts and all nine packs: 57 requested fields including one forbidden example. It is a checklist software test, not an actual acquisition run, data coverage estimate or gameplay model benchmark.
