# One offline source-evidence path for agents

This executable integrates existing immutable annotation manifests, optional two-review display packets, frozen candidate routines, explicit time-index scheduling/replay, and the existing Atlas still-evidence SQLite/JSONL exporter. It does not replace a match/video parser, decode or fetch external VODs, acquire new screenshots, train models, redistribute sources, infer capture patch, or declare a canonical item/unit/owner. It runs on local authorized raster inputs only; the scope assertion is caller-supplied, not proof of source rights. Reference-model routes run only if explicitly selected and local reference/runtime dependencies are available. No source media is embedded in output results.

## Try it now (no external data)

From the module's directory:

```sh
python evaluate_local_evidence_pipeline.py
python evaluate_local_evidence_pipeline.py --keep-dir /path/to/new-generated-demo
```

Default runs and removes a temporary original procedural fixture, printing aggregate only. Optional new output root retains generated source fixtures and `out/observations.json`, `out/atlas-stills.sqlite`, `out/atlas-stills.json`, `out/atlas-claims.jsonl`, `out/summary.json`, and exact scheduler artifacts. No pre-existing directory is overwritten. Run the actual CLI against that retained demo's generated `analysis.json` into another new output under the same root:

```sh
python local_evidence_pipeline.py --base /path/to/new-generated-demo \
  --config /path/to/new-generated-demo/analysis.json \
  --config-sha256 <exact-analysis-json-sha256> \
  --out /path/to/new-generated-demo/re-run
```

Original source manifest / timestamp index / review packet formats are documented in `LOCAL-ANNOTATION-REVIEW-REPORT.md`, `PANEL-DISPLAY-REVIEW-REPORT.md`, `TIMED-INFERENCE-SCHEDULER-REPORT.md`, and the existing offline replay contract. This orchestration adds no new source-format conversion for those modules.

## Authorized local input contract

Config `schema_version: "tftleopard-local-evidence-pipeline/1.0"`.

- `source_scope`: `generated_fixture_only` for original procedural fixtures, `authorized_local_private_analysis` for authorized local user inputs. Private data remains private; no training or redistribution rights inferred.
- `source_manifest`: `{file,sha256}` relative to explicit local `--base`, existing local annotation manifest with native raster SHAs and source grouping, scene/upgrade links, optional explicit PTS evidence. Exact source and manifest bytes are revalidated. Every `frames` row picks one distinct `source_id` and declares locale, inputs and candidate routes.
- Each frame request: `source_id`, `locale` (e.g. `en_US`, caller declared), `base_reviews` (two exact `{file,sha256}` refs or null), `display_packet` (one exact reviewed panel-display packet ref or null; choose base or packet, not both), `shop_mode`, `shop_layout_hint` (`auto` or `unsupported_windowed`), `viewport` (null or explicit native viewport), `panel_mode`, `palette_requested` (bool).
- `shop_mode`: `none`; `geometry_only` (actual frozen native 640/1280 profile geometry, no identity/price), `identity_only` or `all_prices` (actual existing NativeShopRouter, local reference assets/runtime needed; private scope only). Known windowed/non-full viewport and unsupported dimensions route to explicit unknown, not resized. Geometry-only route retains five source-local slots as unknown identities/occupancy and geometry proposals if localized; price unattempted.
- `panel_mode`: `none`; `pips_only` (actual existing frozen header glyph candidate, requires exact reviewed native1280 display packet with complete reviewed header strip); `guarded1280` (strict source-bound panel wrapper with existing literal/art engine, opt-in private local references, no canonical identity; reviewed equipment display remains manual input). Header glyph candidate is not unit tier.
- `palette_requested:true` invokes the existing source-bound PaletteTargetQuery only for an exact reviewed literal query and separate body proposals, private local reference gallery available. Ranking is target-relative review order, never a body assignment. No model runs if not requested or prerequisites missing. Missing local model/reference runtime gets an explicit withheld status. Integrity violations reject rather than silently falling back. The public generated demo does not need private reference media or classifier weights.
- `sequence`: null or `{asset,index,ordered_source_ids}` using exact scheduler index and same explicit PTS as the source manifest. The optional default exact-repeat scheduler optimizes **only stateless shop calculation**; the requested shop mode, viewport, layout hint must be uniform across the scheduled frames. Actual successful candidate execution is confirmed with an exact local result artifact; failed/unrequested/unavailable inference is not confirmed. Context/cut/unknown/gap/refresh still apply. Exact repeat skip returns no new shop result and does not copy the earlier output. Manual review-dependent panel/palette computations always consider the current independently reviewed record even if shop skipped. Similarity deferral is deliberately disabled here until real consecutive footage validates event recall.
- `replay_manifest`: null or exact `{file,sha256}` to existing offline panel replay manifest. Replay source/raster hash, asset, PTS/time base and timestamp index must match a unique requested annotation row. No invented timeline. Existing replay may perform a direct manual-reference lookup under separately reviewed patch/body context; the pipeline explicitly **downgrades even this to a reference hypothesis** (canonical ID null), retaining reviewed literal and candidate evidence, original replay record SHA and separate projection hash. Track hypotheses remain candidates, no interpolation. If exact reused raster occurs at multiple timestamps without unambiguous replay mapping, reject rather than assign. Atlas remains still-only; explicit time is separate in observation JSON.

The config, source manifest, referenced review docs, packet and replay/PTS references all live under `--base`, with exact supplied SHA. No output directory overwrite. `INCOMPLETE` marks any failed run after creation; only removed after validated local JSON/SQLite/JSONL output and summary. Consumer should reject directories with this marker. File paths, results and any review content remain local/private. Actual component artifact claims stay candidate-only. All emitted identity/ownership/deployment fields null; no hidden/unknown field is upgraded from machine rank.

## Output for agents

- `observations.json`: per requested source row, exact original hash/native RGB hash/dimensions, group and scene metadata, optional explicit PTS evidence, revalidated review doc hashes, reviewed literal/body proposals/visible display and selected Atlas graph, module status + actual candidate execution flag + output or null, optional timed shop scheduler decision/confirmed artifact ref, optional replay projection, exact Atlas still ID. This preserves review-only literal/geometry and machine-only hypotheses separately; no source image bytes. Untimed still has null timing. Same underlying scene and resolution upgrades do not become independent match samples.
- `atlas-stills.json` and sealed `atlas-stills.sqlite`: source-local existing Atlas schema, strict component merge by deterministic IDs; duplicate metadata conflicts reject (only differing component notes and known-vs-null viewport can coexist), conflicting known source-local labels reject; no accepted machine facts or known canonical identity/holder. Private local input's exact capture kind is unknown, not inferred preview or native capture. Existing Atlas validation and complete read-back applied. `atlas-claims.jsonl` contains claims plus exact evidence/candidate trace; private local DB access requires existing `--private-local` switch. Source hash dedup in Atlas does not collapse the separate time-indexed observation rows.
- `summary.json`: aggregate counts, source/observation/release hashes, actual candidate execution counts, explicit time vs unknown rows and module statuses. No raw media or hidden private outputs printed by the CLI. `scheduler-artifacts/` contains exact source/time-index result documents for actual shop calculations only, referred by SHA and relative path.

This is an integration path for existing source-local tools, not a new model or data collection system; training/scoring still require separately rights-reviewed real inputs, frozen supervision and source-group benchmark protocols.

## Verified generated fixture

Original procedural raster sequence with two rendered star glyphs. The executable ran the actual previously frozen geometry/pip routines and existing Atlas/replay machinery; no mocked inference engine. Real gameplay frames 0, reference-model runs 0, model accuracy claim none. Four source rows (three explicitly indexed procedural timestamps + one untimed), two actual shop geometry computations, one actual header candidate computation (count 2 on procedural glyphs), one exact decoded duplicate shop skip with no copied result, one cut-forced refresh. Three source-bound replay projections (direct generated reference lookup downgraded to hypothesis), four Atlas still rows and 34 claims, complete sealed SQLite roundtrip and JSONL export. **Known machine facts 0, trusted canonical assignments 0.** Frame review and geometry fixture assertions are deliberately generated; no accuracy, gameplay event recall, body identity/placement or real performance inference. Eight generated regression tests passed: config digest/scope, mixed schedule mode, replay scope, overwrite protection, packet tamper/incomplete marker, strict merge, actual fixture output/no cross-frame result, CLI private-mode sealed DB/access/no training or distribution grant. No private source rows or fixture images published.
