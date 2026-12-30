# Atlas-to-temporal candidate packet integration

This bridge consumes the **existing Atlas normalized retrospective candidate release**, its original per-frame observations, and an optional `vision-experimental-candidate/1` OCR sidecar. It does **not** run the synthetic-trained models on actual pixels or claims. Like the generated sensor schema, output packets have source/episode, native PTS and rational time base, shot/view/subject/patch scope, per-field visibility/candidates/evidence, and cue list; however they carry the explicit distinct schema `atlas-temporal-candidate-packet/1`. Real media and Atlas fixture normalized claims are not converted into generated signal hashes. The toy model correctly rejects them. A validated real-media model must eventually consume this bridge under separate calibrated and reviewed scope.

The existing Atlas schema validator and acquisition registry's `allowed(..., "analyze_local")` are used (no new dependencies). This is local analysis only. It explicitly checks matching source SHA, grant partition/family, current grant scope, exact raw/normalized fact and evidence pointers, ROI bounds, PTS and time-base, normalized status and original raw score. It rechecks grant status after output assembly. A sidecar is matched on the original source SHA + PTS + rational time base + field + ROI + RGB hash. Model digests, original status, null probability, null player-time availability and retrospective review-only scope are mandatory. A future or promoted fact is rejected.

- Conflicting candidate values remain alternatives; **uncalibrated raw scores are never treated as probabilities or compared across methods**.
- Explicit hidden/occluded regions discard sidecars and yield no value. An unknown is never an empty inventory.
- Source, cut, calibration, raw scene/segment, long PTS gaps, unknown/nonplayer view, missing or conflicting field clear continuity. A normalized POV is retained but no HUD owner/phase is invented.
- Every emitted scalar `value` is null; all packet model eligibility is false and availability is null, since original Atlas normalization is retrospective-only. The audit can support future review, not publish observations or claim a player could know a value. No event inference or causal smoothing is done for these inputs.

## Run

From the parent `temporal-filter` directory:

```sh
cd integration
python -B -m unittest -v test_adapter
python -B atlas_adapter.py --atlas-root /path/to/tft-intelligence \
  --release /private/run/release.json --raw /private/run/observations.jsonl \
  --registry /private/registry.sqlite --grant-id REVIEWED_GRANT \
  --sidecar /private/run/experimental-ocr.jsonl --out /private/atlas-candidate-packets.jsonl
```

Omit sidecar if unavailable. Include `--fixtures` only for generated geometric fixtures. Do not relabel real media as synthetic or introduce unsupported training scope. Source originals and registry remain local; this adapter writes no pixels/audio and never modifies the Atlas release.

Tested on original Atlas generated, grant-gated geometric fixture: **7 source packets, 15 evidence-bound candidate field pointers, zero promoted scalar values or causal outputs**. The saved sample `sample-atlas-candidate-audit.jsonl` is generated fixture data only. Nine tests pass (exact joins, original unknown/hidden, contradictions, blocked hidden sidecars, future-prefix invariance, fixture permission and class segregation, mismatch refusal, actual typed generated sensor packet acceptance plus rejection of Atlas packet by toy model). No real media or real-game labels were evaluated.
