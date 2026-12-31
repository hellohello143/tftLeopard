# Explicit HUD layout compatibility and separate diagnostic-only gate

**Generic opt-in contract. No default model integration, no real historical/current layout qualification.** The frozen HUD recognizers were developed against Set19-oriented examples, not universal game-era layouts. Applying a modern profile to unrelated historical footage can produce plausible wrong values. This contract prevents accidental routing on shape or OCR confidence alone. The current priority remains recent 2026 Set19 diagnostics; historical footage remains a segregated regression input. We did not read, tune on, or evaluate the separate frozen historical video.

## Existing development metadata

Metadata-only audit of the previous nine old live-development static previews and sixteen old staged official static previews: 25 known 1280×720 preview rows, all with private diagnostic/visualization scope, two source patch claims among nine live-development rows, no independently verified capture dates in either split, zero explicit native client builds and zero explicit reviewed layout-version records. This does not establish an actual historical/current capture's layout identity even if the staged source documentation identifies Set19. No actual compatible recording registry entry invented. No pixels, labels, other partitions or frozen video traces used in this metadata audit.

## Two separate entry points

### Strict reviewed-recording compatibility (layout_gate.py)

A model/profile-bound registry contains exact independently reviewed compatibility signatures. Signature includes source set, marketing patch, exact client build, platform/channel/queue, locale layout profile, HUD scale/layout revision, native viewport; no glob/era guess or source filename allowlist. Each entry also has fixed, independently reviewed non-text structural anchor envelopes in native source coordinates and at least two distinct anchor families. Per-input metadata receipt binds exact frame asset/PTS/timebase/RGB digest/native dimensions, independently reviewed build/layout evidence and source-use authorization, registry/model scope. The independent reviewer must have evidence; hashes merely bind the caller's reviewed inputs. A separately pinned visual evidence receipt by a distinct reviewer binds the same immutable frame and model, demonstrates actual visible structural geometry independent of numeric OCR, contains explicit visible/occluded/absent/unknown/contradictory anchor observations. Visual-only shadow scoring matches the reviewed anchor contracts, rejects geometry conflicts and refuses multiple or unresolved alternative profiles. Metadata and uniquely supported visual profile must agree; unsupported, missing, ambiguous, contradictory or stale evidence results in null stage/level/gold and zero frozen predictor calls. Compatibility does not prove actual visibility, identity or state; the unchanged predictor remains responsible for those outputs. A metadata title/date alone never qualifies strict capture layout.

### Source-claim diagnostic only (diagnostic_gate.py)

Recent Set19 research can proceed when source title/set claim and publication date fit an independently predeclared diagnostic registry and independently reviewed non-OCR anchor geometry matches a unique diagnostic profile, even if client build/capture date cannot be verified. Exact decoded viewport, source kind, frame/asset/PTS/timebase/RGB binding, source-claim evidence, diagnostic-use authorization, registry/model binding, separate visual reviewer and exact anchors required. Scope source_claim_diagnostic_only, status diagnostic_layout_candidate_only, capture_build_verified=false and qualification_allowed=false are explicit; source publication is not capture date. It does not certify production/native layout or permit automatic default route. Strict and diagnostic schema/registry scopes cannot substitute for each other. Generated fixture-only registry cannot admit actual source kinds. Date range and layout geometry profile must be independently reviewed/predeclared, not hard-coded from a particular video result. There is no actual approved current profile/benchmark route supplied in this packet: populate from newly authorized recent source development with independent review, not historical or held-out footage. Existing predictor default unaffected.

## Generated validation

Only arbitrary synthetic layout A/B geometry and counterfactual metadata receipts (not TFT visual assets, not real predictor execution). Structural anchor bboxes are known exactly from generated rectangles; no learned/deterministic real-game anchor detector is claimed here. Unit tests cover compatible route, missing/old/unreviewed scope, metadata vs visual conflict, occluded/conflicting geometry, dependence on numeric OCR, duplicate observations, reviewer identity, source/frame/model/hash pins, empty/ambiguous registries, separate diagnostic scope/date and generated-vs-real-kind isolation. Synthetic positive uses a dummy predictor callback and tests zero calls for rejected inputs.

Thirteen predefined synthetic scenarios with supported-profile oracle compare three shadow routes:
| Outcome | Metadata only | Visual only | Both |
|---|---:|---:|---:|
| Correct supported profile | 7 | 7 | 2 |
| Supported case conservatively withheld | 2 | 2 | 8 |
| Wrong profile accepted | 1 | 1 | 0 |
| Unsupported synthetic accepted | 2 | 2 | 1 |
| Unsupported rejected | 1 | 1 | 2 |

The single dual-supported false accept is **deliberately mutually falsified metadata and structural review receipts**, demonstrating why local hash/geometry consistency does not authenticate external reviewers or independent source proof. The remaining two unsupported/mismatched hypotheses are rejected by requiring both. The eight supported-case abstentions expose conservative coverage loss on deliberately incomplete/ambiguous receipts: no real-world false-reject or false-accept rates can be inferred from these selected fixtures. The source-claim diagnostic route was separately tested to accept a synthetic recent source claim + reviewed geometry without a client build, reject synthetic date outside the configured scope, and remain ineligible for strict route.

This tool is neither a semantic image classifier nor a replacement for existing V2.2 independent rights/ancestry/exposure and qualification machinery. Route only future reviewed diagnostics with explicit authorization. Do not treat creator/name/date, exact source hash alone, raw OCR confidence or synthetic controls as verified actual version/layout. Independently frozen current-layout source observations and qualification remain necessary.

## Reproduce
Run PYTHONDONTWRITEBYTECODE=1 python -m unittest -q test_layout (generated-only), python fixture_report.py generates the route comparison fixture summary, python audit_old_metadata.py reads only the two previously designated old static metadata manifests if available. No real predictor, capture pixels, model training, actual calibration, external retrieval, raw source records or historical clip inference. Source-safe manifest only.
