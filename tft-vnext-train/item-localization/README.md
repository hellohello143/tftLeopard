# Experimental item-slot localization and occupancy candidates

This lane trains a CPU candidate classifier/box regressor on **original procedural geometric symbols**, not Riot item assets or footage. It is deliberately **hint-conditioned**: either verified-by-caller rough slot geometry or a broad container ROI and approximate slot size. There is no automatic full-frame item identification, item class ID, complete inventory, unit ownership or verified emptiness. All real-facing canonical item IDs, holder IDs, item instance IDs and slot occupancy remain unknown. Model scores are synthetic-only review hints.

## Architecture and reproducibility

The public checkout includes the training and evaluation source; the full 6.4 MB numeric synthetic checkpoint is delivered separately to the owner. Generate it locally with `python train_items.py` before running checkpoint-dependent tests. Public source does not contain real diagnostic images or per-image labels.

- Original synthetic renderer creates small square item-like marks with random simple symbols, empty slots with dim placeholders, surrounded inventory/equipment strips, non-item distractors and occlusion. It jitters rough slot boxes independently of true boxes. Test shift changes resolution, slot sizes/gaps, occlusion, down/upscaling, compression and blur. No visual reference from Riot, RF100, Roboflow, Copilot or VOD used in training or calibration.
- Fixed heuristic baseline uses same noisy slot hints with no box adjustment, color/saturation and luma thresholds for occupied/empty/unknown. Learned classifier is a 64-tree ExtraTrees classifier with balanced classes, 115 geometry/color/texture/context features. Regression forest estimates source-pixel slot bounds relative to approximate hint only on visibly occupied/empty generated slots. 360 training scenes generated 6,424 slot examples (2,643 empty, 3,044 occupied, 737 unknown); regression trained on 5,687 visible boxes. Independent 80 calibration scenes/1,469 hints selected threshold .45 by three-state macro F1. Numeric-only NPZ forest export verified to <5e-16 MaxAbsError versus fitting estimator. No pickle objects.
- A broad-ROI shape edge detector proposes candidate squares around strongest four-sided edge signatures at multiple sizes, NMS filtering. It requires a supplied broad container region (not user interface recognition) and can accept approximate slot-size prior. Compared against fixed row or column spacing using same ROI/size prior. No true slot count or exact positions supplied to the broad-ROI detector.
- A second optional conservative review-state guard is independently calibrated on newly generated 80 mixed scenes, targeting at most 2% unknown→empty and 5% unknown→occupied synthetic calibration error. It changes no model weights. Fresh independent scenes test tradeoffs. It reduces false confident assertions by using unknown more frequently. It is NOT calibrated for real gameplay.
- Owner-candidate relationship is only carried from explicit, unambiguous caller-provided candidate slot-container evidence. If no candidate owner or >1, abstain. The synthetic owner tests exercise this deterministic gating; they are NOT learned owner detection.

Run in this directory (NumPy, SciPy, Pillow, sklearn for training):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python train_items.py
    python -m unittest -v test_items
    python benchmark_items.py
    python benchmark_discovery.py
    python conservative_guard.py
    python predict_items.py /path/to/authorized/frame.png --hints /path/to/slot-hints.json
    python predict_items.py /path/to/authorized/frame.png --container-roi 10 10 200 100 --size-hint 16 --guard

Hints JSON is an array of objects with hint_id, hint_xyxy (native half-open source pixel rectangle), slot_kind (inventory/equipped/unknown), geometry_verified (caller assessment, not model), owner_candidate_ids (optional list), owner_relation_evidenced (caller-supplied bool). No complete slot list may be inferred when panel is obscured/offscreen. In absence of caller-known slot geometry, use broad ROI candidate mode only. A slot without a proposal is not evidence of an empty slot.

## Completed synthetic benchmarks

Primary 200 unseen scenes:

| Suite/method | Number of slots | State accuracy | State macro F1 | Visible box IoU≥.50 recall | Visible state+box joint recall |
|---|---:|---:|---:|---:|---:|
| IID fixed heuristic | 1,846 | 43.1% | .433 | 99.6% | 36.2% |
| IID learned | 1,846 | 97.6% | .956 | 100% | 99.1% |
| Shifted fixed heuristic | 1,767 | 41.5% | .401 | 74.8% | 19.6% |
| Shifted learned | 1,767 | 91.9% | .910 | 94.4% | 90.3% |

Critical failure: learned unknown→empty count 20 IID and 28 shifted; unknown→occupied count 10 and 24. No occupied→empty among these synthetic tests, but real evidence is absent. Ambiguous owner assignment zero **by rule**, not learned. Exact source-independent game values or complete occupancy not established. Runtime P95 127.2ms IID /75.5ms shifted for this slot-hint-conditioned module on the cloud CPU. This is not the separate full-frame core HUD ≤100ms gate.

Broad ROI additional 60 shifted scenes / 273 groups, no exact slot hint positions supplied:

| Method | Visible slot proposal precision / recall | Learned occupied proposal precision / recall |
|---|---:|---:|
| Approximate fixed grid | 37.8% / 60.6% | 72.0% / 70.1% |
| Multiscale edge candidates | 26.9% / 87.3% | 37.4% / 94.8% |

Edge proposals are a high-recall shortlist with too many unmatched candidates to trust as an automatic detector. A verified layout slot prior is useful when available.

Optional conservative guard (empty confidence ≥.90, occupied confidence ≥.65, unknown probability ≤.32 selected on fresh procedural calibration) evaluated on another 120 fresh scenes:

| Suite | Unknown→empty original / guarded | Unknown→occupied original / guarded | Visible state correctness original / guarded |
|---|---:|---:|---:|
| Fresh IID | 8.9% / 1.6% | 2.4% / 0.0% | 99.1% / 92.0% |
| Fresh shift | 7.4% / 1.2% | 7.0% / 2.5% | 91.7% / 66.7% |

This guard materially reduces false unknown-state assertions but sacrifices visible accuracy, especially post-shift. It is opt-in and does not establish real-game occupancy.

## Private real diagnostic (aggregate only)

Separately checked 14 selected icon-like or non-item-control crop hints across 9 previously acquired public-example/native stills specifically allowed for private diagnostics. The set includes five visually item-like equipped icon crops, item piles, uncertain markers, shop-card and choice-art controls. Both heuristic and learned model propose occupied on 3 of the 5 visually item-like examples; neither obtains verified inventory/identity/owner accuracy. The learned state also proposes occupied for item piles, and suggests empty for one shop-art control, highlighting the need for trustworthy slot geometry. All canonical outputs abstain on these examples. This is NOT measured real precision/recall: no complete slot ground truth or independent match IDs. No raw examples, image/source IDs, private hint coordinates or per-image predictions in the public-safe release.

No promotion. Next: obtain current patch native authorized gameplay frames with independent full and partial slot visibility labels, real body/slot/owner association and actual item instance evidence. Split by match/session/source and validate each surface/resolution separately. Unknown/hidden must never become empty, item counts, identities or item ownership. The 1,000 screenshot locked benchmark is gated separately and not acquired here.
