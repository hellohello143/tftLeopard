# Independent round-token checks and bounded OCR input width

Two lightweight round readers can confidently agree on the same wrong token.
V3.6 therefore checks a fast round candidate against an architecturally
different recognizer. If it cannot corroborate the complete stage, the result
is unknown. It never promotes an alternative solely because the check
disagreed. The shop, level and currency rules remain unchanged from V3.5.

## Stage evidence

- Previous live development sources: 8/8 readable stage fields unchanged,
  one visibility dispute excluded. Prior staged: 6/6 readable and 10/10
  hidden unchanged. These are development results.
- On 8 recompressed versions of the readable live sources, V3.5 produced
  five correct, one wrong, and two abstentions; V3.6 withheld the wrong
  result while keeping the five correct. 40 generated similar-digit variants
  had 34 correct and six withheld in both models. Both withheld all eight
  partly erased stage controls. Modified images are not independent sources.
- Across the wider 213-region diagnostic, eight wrong *region proposals* from
  the fast family did not receive independent support. This is not eight
  incorrect frame predictions. The all-region evidence audit is not the
  operational production route and was excluded from performance timing.
- One new creator-described patch 19.2b screenshot collected after freeze:
  two blind manual agent reviews agree on each of three visible fields.
  Both V3.5 and V3.6 read stage, level and gold exactly; p95 125.8 and 136.7ms
  respectively on 20 repeats of this one decoded frame. New video, previously
  seen creator, no hidden fields; do not infer a representative accuracy rate.

## Cost control

The existing pinned ONNX recognizer accepts a dynamic input width. V3.7
retains the same weights, complete token and V3.6 policy, but pads short
crops to a 32-pixel bucket with at least 32 extra unused columns (minimum
128, maximum 320). It does not fall below the token width. This changes
network input shape; numerical or downstream output parity outside the
tested sources is **not guaranteed**. Only initialize the alternate reader
inside a dedicated single-policy worker. Never hot-swap a running service.

In paired single-thread CPU worker tests: prior 9 live-dev sources remained
12/12 readable HUD fields, 14 hidden withheld; prior 16 staged remained
18/18, 30 hidden withheld. Twenty-four correlated stage controls also had
unchanged outcomes. Warm end-to-end decoded-frame p50/p95 went from
65.6/129.1 to 55.4/105.2 ms on live dev and 46.1/183.2 to 39.8/120.3 ms on
staged. These are not a 95% or sub-100-ms independent pass. File decoding,
process-startup and transport were excluded.

## Run and dependencies

    python -m unittest -v test_stage_compact_regression.py

The eight generated tests need project Python source and standard runtime
dependencies; no private screenshots, profiles or model weights are read.
The real benchmark requires the owner's private source inputs and existing
local OCR weights and must not be reproduced with substituted weights under
the same result labels. See COIN-HUD-RESEARCH.md for the source dependency
map. No pretrained binary, annotation rows, source crops or game art are
included in this release. Stage policy accepts candidates for research only.

- stage_crosscheck_predictor.py, compact_pp_worker.py: experimental policies.
- eval_stage_crosscheck.py: previous sources, source-local stress and region audit.
- eval_compact_pp.py: paired isolated processes with deterministic warm predictions.
- replay_stage_forward.py: verifies hashes and matches two frozen source reviews.
- v36-stage-crosscheck-dev-aggregate.json, v36-one-forward-19-2b-aggregate.json,
  v37-compact-pp-dev-aggregate.json: aggregate-only reports.
