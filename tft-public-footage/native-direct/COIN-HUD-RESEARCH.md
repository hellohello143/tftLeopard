# Reading gold without confusing it with another HUD number

These are source-bound offline development candidates for fixed 1280 × 720
previews. They do not implement a live game reader. An unqualified value,
low confidence, unsupported view or conflicting marker should remain unknown.

## What changed

V3.1 could miss gold despite recognizing the shop. A number by itself was not
enough to establish it was gold: on two modified development frames it read a
different UI counter planted in the gold area. V3.3 adds a bounded local coin
marker and two whole-number views but inherits V3.1 early acceptance. V3.4
requires the coin and agreeing complete-number evidence *for every gold read*,
and withholds a conflicting previous numeric candidate. V3.5 changes the
panel gradient computation, not the admission policy, by evaluating only the
bottom strip the panel detector can use, including the necessary predecessor
row. No new checkpoint weights or game imagery are distributed here.

## Evidence

- Previously seen nine live-like previews: V3.1 10/12 readable fields, V3.4
  12/12. Fourteen naturally hidden fields withheld; one disagreement excluded.
  Sixteen staged sources: 13/18 → 18/18, 30/30 hidden withheld. These are not
  independent measures of model performance.
- Controlled edits on the two readable-gold development frames: both withheld
  erased balances. Replacing the field with another in-game counter produced
  two wrong candidates for V3.1/V3.3; V3.4 withheld both.
- Two fresh December preview sources independently double-reviewed **before
  scoring** (two manual agent readers). New English and Korean video IDs but
  the English creator occurs in prior acquisitions. Exact gold 0/2 → 2/2.
  Overall: V3.1 2 correct / 1 wrong stage / 3 abstentions; V3.4 4 correct /
  same wrong stage / 1 level abstention. V3.4 p95 130.6 ms over 24 warm calls.
  No hidden fields in either image.
- Third source, new video but same Korean creator, separately reviewed: all
  three versions got stage right; all abstained on level and gold. V3.4
  therefore did **not** read every new balance. V3.5 matched all V3.4 attempts
  on that single frame as a post-disclosure computational check, not an
  independent new-model evaluation.
- Whole-frame v3.4 vs v3.5 on 25 previously seen inputs: exact panel and field
  predictions, including all attempted reads, on 25/25. Dev p50/p95 changed
  from 89.0/134.9 to 67.7/114.7 ms. Staged p50/p95 changed from 70.2/204.2 to
  43.2/140.1 ms. CPU timing excludes disk/video decode and changes with host
  load. No 95% accuracy or sub-100-ms production claim.

## Verify with generated inputs

With Python 3.12, repository predictor dependencies, Pillow, NumPy, SciPy
and the existing OCR module Python dependencies installed:

    cd tft-public-footage/native-direct
    python -m unittest -v test_coin_panel_regression.py

The eight generated tests exercise whole-token/coin placement, clipped or
absent marker, inconsistent OCR, and 4-candidate exact geometry. They do not
read private screenshots, weights, or profile data. Full real-input replay
requires private sources, profiles, frozen checkpoints and reviewer tables;
the public release contains source, checksums and aggregates only.

## Source and dependency map

- Implementations: coin_anchor_predictor.py, coin_guarded_predictor.py,
  roi_panel_guarded_predictor.py. They use existing direct_fast_predictor.py,
  native_direct_predictor.py, token_groups.py, geometry.py, and via native-highres
  the historical/current crop readers (predictor.py, predictor_v2.py, shop_gate.py).
- Existing imported project modules include native-layout/cached_fft.py,
  scene-router/router.py, stage-visibility/gate.py, training/private_still_predictor.py,
  ocr-resolution-robust/resolution_predictor.py, ocr-level-closedset/level_predictor.py,
  and pretrained-ocr/probe.py. The latter resolves the existing local OCR
  recognizer; do not substitute different weights without a separate run.
- Owner-side direct profile/panel policy, source manifests, real-image anchors,
  actual captures, reviewer rows, and private or external weights are intentionally
  excluded. These files are not required for the generated regression checks.
- eval_coin*_dev.py measures the known dev/staged cohorts, coin*_hidden_controls.py
  the generated edits, and eval_roi_panel_exact.py the exact-compute comparison.
  replay_frozen_gold_probe.py never reads truth; score_frozen_gold_probe.py
  requires two reviewers' source-keyed agreement and emits aggregates only.
