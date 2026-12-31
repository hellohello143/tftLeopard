# Immutable scalar benchmark revision audit

This is a narrow exact **scalar-opportunity** revision audit, not an object
detection/IoU, OCR char-error, temporal, or model benchmark. It compares two
already frozen local revision receipts without running any inference, opening
raw media, editing labels/predictions, changing defaults, or publishing source
rows. It preserves the exact scoring distinction used by the existing HUD
contract: correct/visible-wrong/readable-abstain are separate; a candidate
on hidden/unreadable/ambiguous/unknown evidence is a candidate, not a verified
wrong or empty state. A typed observable zero/false is a real value. Represent
an explicitly observed empty category as a readable declared string only when
that is the field's actual typed label; null is never that category.

## Input contract

All receipts are UTF-8 JSON with unique keys, local relative paths, bounded
size and trusted SHA-256 pins. The owner supplies an approved private root
and **exact externally frozen old/new descriptor hashes**. Private scope
is `authorized_private_diagnostic`, or use `generated_contract_fixture`
with generated-only splits. No right, actual reviewer independence, split
independence or live patch is established by this software.

- Membership: schema `scalar_benchmark_membership_v1`, scope, exact
  `opportunities` list. Each occurrence defines `source_sha256`,
  `occurrence_id`, `field`, `value_type` (string/integer/boolean),
  `group_id`, `split`, and `opportunity_id`. The latter is SHA-256 of
  canonical sorted compact JSON of source SHA, occurrence, field and type:
  use `opportunity_id(...)`. Source and occurrence are explicit, never
  inferred from timestamps. An evidence ROI/label revision must not change
  the opportunity ID. Group/split metadata cannot migrate across the compared
  memberships or prediction universes. Exact same source hash cannot be
  assigned to multiple groups.
- Labels: schema `scalar_benchmark_labels_v1`, scope, exact membership SHA,
  and complete rows `opportunity_id,status,value,evidence_sha256`.
  Readable typed literal requires evidence digest; hidden, occluded,
  unreadable, ambiguous, unknown, not_applicable retain null value and
  optional evidence digest. The audit does not open evidence bytes, so the
  digest does not independently prove the ground truth.
- Raw predictions: schema `scalar_benchmark_predictions_v1`, scope,
  `prediction_universe_sha256`, immutable `prediction_run_id`, and rows
  `opportunity_id,status,value` with status candidate/abstain/unavailable.
  A candidate must be exactly typed; abstain/unavailable null. Missing rows
  are explicit in scoring, not silently imputed or ignored. The universe is a
  separate pinned membership receipt declaring what the raw run was tasked
  with scoring, never derived from ground truth labels.
- Revision: schema `scalar_benchmark_revision_v1`, scope, revision_id,
  parent_revision_sha256, change_kind, change_reason, evaluator_sha256
  (exact current fixed `evaluator.py`), and four artifact pins
  (`membership`, `labels`, `prediction_universe`, `predictions`) as
  `{path,sha256}` objects. A baseline uses null parent; each subsequent
  descriptor must directly name the old descriptor SHA. A
  `label_or_membership_revision` **must reuse identical raw prediction and
  universe bytes**. A `prediction_run_revision` must preserve membership/
  labels, and use a distinct immutable run ID. Explicit `combined_revision`
  permits both axes changed; each axis is still independently pinned. Different
  scoring evaluator bytes require a separate audited metric revision, not a
  silent comparison. The audit covers a direct parent-child edge only, not
  external evidence verification or a recursively verified revision history.

Generated examples are in `test_audit.py::fixture`; no real private records
are included.

## Report and denominator semantics

Run with an owner-only private output folder (0700):
```sh
python -B audit.py --root /approved/private-receipts \
  --old rev-one.json --old-sha EXACT_OLD_DESCRIPTOR_SHA \
  --new rev-two.json --new-sha EXACT_NEW_DESCRIPTOR_SHA \
  --out /approved/private-output/revision-audit.json --confirm-private-revision-audit
```
The 0600 report is written once with an exclusive filename. It retains input
and evaluator digests, not individual source IDs, values, labels or prediction
rows. Full own-revision readable counts, added/removed opportunities, status
and evidence digest changes, and exact typed literal revisions are explicit.

The four paired cells (old/new reference label × old/new pinned predictions)
are scored on common stable membership, and again on **both-readable common**
to expose denominator changes. Per-axis outcome transition counts report how
the same predictions scored under revised truth or the same truth under a new
run. No improvement is attributed to a label-only change. In-universe readable
abstentions/unavailable/missing predictions remain misses. Readable opportunities
outside the declared prediction universe are explicitly out of scope: the
full-readable accuracy is null, and only the reduced in-run denominator is
reported separately. Nonreadable prediction states stay separate, with no
assertion of correctness. Empty common intersection yields counts and null
accuracy, not fabricated zero accuracy.

Eight generated contract tests pass, exercising exact literal type, label
visibility/membership changes, missing/unavailable/out-of-run states, immutable
prediction run ID and descriptor ancestry, tamper/evaluator pin refusal,
stable opportunity and group/split checks, and exclusive reports. The included
`GENERATED-CHECK.json` captures two deterministic fixture audits: label-only
with 6→6 opportunities, 5 common and 3 both-readable, and prediction-only with
identical reference membership/labels. No machine-learning prediction or
real gameplay was used. Synthetic 20% or 100% values in the fixture are
contract demonstrations only, not model accuracies or qualification results.
