# PP-OCRv5 mobile recognition-only comparison

**Generated-only engineering study; not a model release.** The prior small OCR has no Katakana vocabulary. Official PP-OCRv5 mobile is an independently licensed and smaller Japanese-capable alternative to the existing large recognizer. Its exact 16.5 MB ONNX, verified source revision, configuration and license are documented in PROVENANCE.md. The model assets are held locally, not distributed here.

Same fixed 188 wholly fabricated oracle crops from the previous lexical study: 36 each English, Taiwan/Traditional Chinese, Japanese (related font/height/codec combinations; 54 clean/compressed pairs) and 80 malformed/non-level controls. No additional crops or actual gameplay. With the existing local CPU runtime and frozen complete-label conflict/score criteria, four balanced arms compare the two current compact recognizers and official mobile v5 with project compact padding or nominal 320-width padding. No model fitting, score tuning, or actual game-state candidate emitted. Exact prefix matching is separately counted from supported alternate prefix with correct numeral. 

First run:
| Generated oracle | v6 tiny compact | v6 medium compact | v5 mobile compact | v5 mobile pad320 |
|---|---:|---:|---:|---:|
| English exact / other supported prefix same digit | 28 + 1 | 36 + 0 | 26 + 0 | 26 + 0 |
| Japanese exact / other supported prefix same digit | 0 + 0 | 36 + 0 | 20 + 0 | 20 + 0 |
| Traditional Chinese exact / other supported prefix same digit | 12 + 0 | 1 + 24 | 0 + 11 | 0 + 14 |
| Wrong numeral, all positive controls | 0 | 0 | 0 | 0 |
| Withheld malformed controls (of 80) | 80 | 80 | 80 | 80 |
| One-reader p50 / p95 (ms) | 3.42 / 4.69 | 69.64 / 96.04 | 13.29 / 18.49 | 21.45 / 24.06 |
| Three-view p50 / p95 (ms) | 10.36 / 13.99 | 209.89 / 290.51 | 40.51 / 55.93 | 64.97 / 72.51 |

Independent second process exactly replicated all counts, vocabulary capability and pad-decision agreement. Second three-view p50/p95 in ms: tiny 10.30/13.13, medium 209.81/272.27, v5 compact 39.80/53.31, v5 pad320 63.85/72.15. Second v5 compact single-crop p50/p95 13.13/17.44. First run took place before adding explicit verification of the unchanged prior font hashes; second uses those pin checks.

v5 restores some Japanese-label recognition at substantially lower measured crop latency than medium, but only 20/36 are correct even with an oracle crop. It loses English recall vs tiny and exact Traditional Chinese still fails. The two padding policies are **not** decision-identical: compact differs from 320 on three of 36 TW outputs, though Japanese/English/negative outcomes agree. Do not deploy either mobile policy as a general drop-in. Keep unchanged current default. Select a future targeted fallback only after permission for diverse actual-source development and held-out qualification; no lowering numeric and non-level protection to compensate for unsupported script. Because geometry independently missed 10/36 generated Japanese rows in the prior study, better label recognition alone cannot recover those cases. 

Timing measures 564 individual and 188 three-view oracle calls per arm (including project preprocessing/decoder). Four-arm order rotates by case; one warmup per reader; CPU single thread; no inference on video, no full-frame pipeline latency claim. The three-view median 40.5 ms is not proof of passing <100ms live; it consumes significant extra budget. This is a component diagnostic with related generated observations, no accuracy qualification.

## Reproduce

Use existing local ONNX runtime, pinned current reader source and prior study as direct dependencies. Place independently obtained, hash-matching official model assets in this directory's private location, as documented in PROVENANCE.md. The program requires exact source asset lengths and digests and exactly matched vocabulary/output dimensions. It verifies prior generator and both font hashes. No download behavior in the model loader. Run `python -m unittest -q test_reader` for four pure adapter tests; `python compare.py` for fresh generated replay. Results are aggregate only.
