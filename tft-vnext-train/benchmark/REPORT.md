# Historical screenshot development diagnostic

Known 12 historical stills; 36 exact reviewed crop fields of which 32 visible, four hidden. Formerly-unused subset is now development-only. No externally valid performance/training rights claim.

| Model | ROI changes | Visible correct / 32 | Visible wrong | Visible abstained | Coverage | Accepted precision (visible) | Hidden false accepts / 4 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| archived-original | 0 | 2 | 0 | 30 | 6.2% | 100.0% | manual gate (not tested) | N/A |
| rerun-original | 0 | 2 | 0 | 30 | 6.2% | 100.0% | 0 | 166.313 |
| archived-ensemble | 10 | 11 | 0 | 21 | 34.4% | 100.0% | manual gate (not tested) | N/A |
| archived-tuned-combination | 10 | 18 | 0 | 14 | 56.2% | 100.0% | manual gate (not tested) | N/A |
| rerun-dev-tuned | 0 | 18 | 0 | 14 | 56.2% | 100.0% | 0 | 890.693 |
| synthetic-glyph-v1 | 0 | 0 | 0 | 32 | 0.0% | N/A | 0 | 24.652 |
| synthetic-sequence-v1 | 0 | 26 | 6 | 0 | 100.0% | 81.2% | 0 | 1.171 |
| synthetic-sequence-dev-reader-agreement | 0 | 15 | 0 | 17 | 46.9% | 100.0% | 0 | 1152.087 |
| synthetic-glyph-v2 | 0 | 0 | 0 | 32 | 0.0% | N/A | 0 | 9.404 |
| synthetic-whole-token-retrieval | 0 | 0 | 0 | 32 | 0.0% | N/A | 0 | 7.23 |
| pretrained-PP-OCRv6-tiny-synth-gate-090 | 0 | 11 | 0 | 21 | 34.4% | 100.0% | 0 | 24.095 |
| posthoc-dev-union-PP-090 | 0 | 23 | 0 | 9 | 71.9% | 100.0% | 0 | 912.977 |
| posthoc-dev-cascade-PP-090 | 0 | 23 | 0 | 9 | 71.9% | 100.0% | 0 | 1279.471 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | 0 | 22 | 0 | 10 | 68.8% | 100.0% | 0 | 23.288 |
| posthoc-dev-union-PP-085 | 0 | 29 | 0 | 3 | 90.6% | 100.0% | 0 | 917.189 |
| posthoc-dev-cascade-PP-085 | 0 | 29 | 0 | 3 | 90.6% | 100.0% | 0 | 51.072 |
| pretrained-PP-OCRv6-medium-synth-gate-050 | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 627.584 |
| synthetic-sequence-strict | 0 | 26 | 4 | 2 | 93.8% | 86.7% | 0 | 1.064 |
| synthetic-sequence-tiny | 0 | 27 | 1 | 4 | 87.5% | 96.4% | 0 | 1.119 |
| synthetic-sequence-gold-hybrid | 0 | 28 | 1 | 3 | 90.6% | 96.6% | 0 | 1.461 |
| synthetic-sequence-gold-agreement | 0 | 27 | 0 | 5 | 84.4% | 100.0% | 0 | 1.383 |
| broad-tiny-model-consensus | 0 | 24 | 1 | 7 | 78.1% | 96.0% | 0 | 2.357 |
| synthetic-sequence-tiny-strict | 0 | 19 | 0 | 13 | 59.4% | 100.0% | 0 | 1.09 |
| posthoc-selective-medium-confirmation | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 561.651 |
| medium-pp085-agreement | 0 | 20 | 0 | 12 | 62.5% | 100.0% | 0 | 659.209 |
| medium-pp085-union | 0 | 26 | 0 | 6 | 81.2% | 100.0% | 0 | 659.209 |
| medium-pp090-agreement | 0 | 10 | 0 | 22 | 31.2% | 100.0% | 0 | 650.578 |
| medium-pp090-union | 0 | 25 | 0 | 7 | 78.1% | 100.0% | 0 | 650.578 |
| medium-tinyseq-agreement | 0 | 19 | 0 | 13 | 59.4% | 100.0% | 0 | 628.262 |
| medium-tinyseq-pp085-agreement | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 660.035 |
| medium-tinyseq-pp085-anchor_veto | 0 | 25 | 0 | 7 | 78.1% | 100.0% | 0 | 660.035 |
| medium-tinyseq-pp085-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 660.035 |
| medium-tinyseq-pp090-agreement | 0 | 22 | 0 | 10 | 68.8% | 100.0% | 0 | 651.256 |
| medium-tinyseq-pp090-anchor_veto | 0 | 24 | 0 | 8 | 75.0% | 100.0% | 0 | 651.256 |
| medium-tinyseq-pp090-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 651.256 |
| medium-tinyseq-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 628.262 |
| tiny-pp085-anchor_veto | 0 | 21 | 0 | 11 | 65.6% | 100.0% | 0 | 24.55 |
| tiny-pp085-two_votes | 0 | 18 | 0 | 14 | 56.2% | 100.0% | 0 | 24.55 |
| tiny-pp085-union | 0 | 30 | 0 | 2 | 93.8% | 100.0% | 0 | 24.55 |
| tiny-pp090-anchor_veto | 0 | 10 | 0 | 22 | 31.2% | 100.0% | 0 | 25.485 |
| tiny-pp090-two_votes | 0 | 8 | 0 | 24 | 25.0% | 100.0% | 0 | 25.485 |
| tiny-pp090-union | 0 | 29 | 0 | 3 | 90.6% | 100.0% | 0 | 25.485 |
| tiny-tuned-anchor_veto | 0 | 18 | 0 | 14 | 56.2% | 100.0% | 0 | 891.748 |
| tiny-tuned-two_votes | 0 | 14 | 0 | 18 | 43.8% | 100.0% | 0 | 891.748 |
| tiny-tuned-union | 0 | 31 | 1 | 0 | 100.0% | 96.9% | 0 | 891.748 |
| triple-pp085-pp085-anchor-veto | 0 | 27 | 0 | 5 | 84.4% | 100.0% | 0 | 918.244 |
| triple-pp085-tuned-anchor-veto | 0 | 28 | 0 | 4 | 87.5% | 100.0% | 0 | 918.244 |
| triple-pp085-two_votes | 0 | 27 | 0 | 5 | 84.4% | 100.0% | 0 | 918.244 |
| triple-pp085-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 918.244 |
| triple-pp090-pp090-anchor-veto | 0 | 20 | 0 | 12 | 62.5% | 100.0% | 0 | 913.902 |
| triple-pp090-tuned-anchor-veto | 0 | 22 | 0 | 10 | 68.8% | 100.0% | 0 | 913.902 |
| triple-pp090-two_votes | 0 | 20 | 0 | 12 | 62.5% | 100.0% | 0 | 913.902 |
| triple-pp090-union | 0 | 31 | 0 | 1 | 96.9% | 100.0% | 0 | 913.902 |
| anchor_veto | 0 | 15 | 0 | 17 | 46.9% | 100.0% | 0 | 913.499 |
| lenient_union | 0 | 26 | 3 | 3 | 90.6% | 89.7% | 0 | 913.499 |
| strict-two-model-consensus | 0 | 0 | 0 | 32 | 0.0% | N/A | 0 | 25.88 |

## Per-field visible counts

| Model | Field | Correct / visible | Wrong | Abstained | Hidden false accepts |
|---|---|---:|---:|---:|---:|
| archived-original | phase.round_raw | 0 / 12 | 0 | 12 | manual gate |
| archived-original | lobby.level | 0 / 10 | 0 | 10 | manual gate |
| archived-original | economy.gold | 2 / 10 | 0 | 8 | manual gate |
| rerun-original | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| rerun-original | lobby.level | 0 / 10 | 0 | 10 | 0 |
| rerun-original | economy.gold | 2 / 10 | 0 | 8 | 0 |
| archived-ensemble | phase.round_raw | 0 / 12 | 0 | 12 | manual gate |
| archived-ensemble | lobby.level | 7 / 10 | 0 | 3 | manual gate |
| archived-ensemble | economy.gold | 4 / 10 | 0 | 6 | manual gate |
| archived-tuned-combination | phase.round_raw | 7 / 12 | 0 | 5 | manual gate |
| archived-tuned-combination | lobby.level | 7 / 10 | 0 | 3 | manual gate |
| archived-tuned-combination | economy.gold | 4 / 10 | 0 | 6 | manual gate |
| rerun-dev-tuned | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| rerun-dev-tuned | lobby.level | 7 / 10 | 0 | 3 | 0 |
| rerun-dev-tuned | economy.gold | 4 / 10 | 0 | 6 | 0 |
| synthetic-glyph-v1 | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| synthetic-glyph-v1 | lobby.level | 0 / 10 | 0 | 10 | 0 |
| synthetic-glyph-v1 | economy.gold | 0 / 10 | 0 | 10 | 0 |
| synthetic-sequence-v1 | phase.round_raw | 10 / 12 | 2 | 0 | 0 |
| synthetic-sequence-v1 | lobby.level | 9 / 10 | 1 | 0 | 0 |
| synthetic-sequence-v1 | economy.gold | 7 / 10 | 3 | 0 | 0 |
| synthetic-sequence-dev-reader-agreement | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| synthetic-sequence-dev-reader-agreement | lobby.level | 6 / 10 | 0 | 4 | 0 |
| synthetic-sequence-dev-reader-agreement | economy.gold | 4 / 10 | 0 | 6 | 0 |
| synthetic-glyph-v2 | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| synthetic-glyph-v2 | lobby.level | 0 / 10 | 0 | 10 | 0 |
| synthetic-glyph-v2 | economy.gold | 0 / 10 | 0 | 10 | 0 |
| synthetic-whole-token-retrieval | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| synthetic-whole-token-retrieval | lobby.level | 0 / 10 | 0 | 10 | 0 |
| synthetic-whole-token-retrieval | economy.gold | 0 / 10 | 0 | 10 | 0 |
| pretrained-PP-OCRv6-tiny-synth-gate-090 | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| pretrained-PP-OCRv6-tiny-synth-gate-090 | lobby.level | 2 / 10 | 0 | 8 | 0 |
| pretrained-PP-OCRv6-tiny-synth-gate-090 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| posthoc-dev-union-PP-090 | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| posthoc-dev-union-PP-090 | lobby.level | 7 / 10 | 0 | 3 | 0 |
| posthoc-dev-union-PP-090 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| posthoc-dev-cascade-PP-090 | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| posthoc-dev-cascade-PP-090 | lobby.level | 7 / 10 | 0 | 3 | 0 |
| posthoc-dev-cascade-PP-090 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | phase.round_raw | 2 / 12 | 0 | 10 | 0 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| pretrained-PP-OCRv6-tiny-exploratory-085 | economy.gold | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-union-PP-085 | phase.round_raw | 9 / 12 | 0 | 3 | 0 |
| posthoc-dev-union-PP-085 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-union-PP-085 | economy.gold | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-cascade-PP-085 | phase.round_raw | 9 / 12 | 0 | 3 | 0 |
| posthoc-dev-cascade-PP-085 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| posthoc-dev-cascade-PP-085 | economy.gold | 10 / 10 | 0 | 0 | 0 |
| pretrained-PP-OCRv6-medium-synth-gate-050 | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| pretrained-PP-OCRv6-medium-synth-gate-050 | lobby.level | 10 / 10 | 0 | 0 | 0 |
| pretrained-PP-OCRv6-medium-synth-gate-050 | economy.gold | 9 / 10 | 0 | 1 | 0 |
| synthetic-sequence-strict | phase.round_raw | 10 / 12 | 1 | 1 | 0 |
| synthetic-sequence-strict | lobby.level | 9 / 10 | 1 | 0 | 0 |
| synthetic-sequence-strict | economy.gold | 7 / 10 | 2 | 1 | 0 |
| synthetic-sequence-tiny | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| synthetic-sequence-tiny | lobby.level | 8 / 10 | 0 | 2 | 0 |
| synthetic-sequence-tiny | economy.gold | 8 / 10 | 1 | 1 | 0 |
| synthetic-sequence-gold-hybrid | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| synthetic-sequence-gold-hybrid | lobby.level | 8 / 10 | 0 | 2 | 0 |
| synthetic-sequence-gold-hybrid | economy.gold | 9 / 10 | 1 | 0 | 0 |
| synthetic-sequence-gold-agreement | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| synthetic-sequence-gold-agreement | lobby.level | 8 / 10 | 0 | 2 | 0 |
| synthetic-sequence-gold-agreement | economy.gold | 8 / 10 | 0 | 2 | 0 |
| broad-tiny-model-consensus | phase.round_raw | 10 / 12 | 0 | 2 | 0 |
| broad-tiny-model-consensus | lobby.level | 8 / 10 | 0 | 2 | 0 |
| broad-tiny-model-consensus | economy.gold | 6 / 10 | 1 | 3 | 0 |
| synthetic-sequence-tiny-strict | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| synthetic-sequence-tiny-strict | lobby.level | 6 / 10 | 0 | 4 | 0 |
| synthetic-sequence-tiny-strict | economy.gold | 7 / 10 | 0 | 3 | 0 |
| posthoc-selective-medium-confirmation | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| posthoc-selective-medium-confirmation | lobby.level | 10 / 10 | 0 | 0 | 0 |
| posthoc-selective-medium-confirmation | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-pp085-agreement | phase.round_raw | 1 / 12 | 0 | 11 | 0 |
| medium-pp085-agreement | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-pp085-agreement | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-pp085-union | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| medium-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-pp085-union | economy.gold | 10 / 10 | 0 | 0 | 0 |
| medium-pp090-agreement | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| medium-pp090-agreement | lobby.level | 2 / 10 | 0 | 8 | 0 |
| medium-pp090-agreement | economy.gold | 8 / 10 | 0 | 2 | 0 |
| medium-pp090-union | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| medium-pp090-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-pp090-union | economy.gold | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-agreement | phase.round_raw | 4 / 12 | 0 | 8 | 0 |
| medium-tinyseq-agreement | lobby.level | 8 / 10 | 0 | 2 | 0 |
| medium-tinyseq-agreement | economy.gold | 7 / 10 | 0 | 3 | 0 |
| medium-tinyseq-pp085-agreement | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| medium-tinyseq-pp085-agreement | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp085-agreement | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp085-anchor_veto | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| medium-tinyseq-pp085-anchor_veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp085-anchor_veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp085-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| medium-tinyseq-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp085-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-agreement | phase.round_raw | 4 / 12 | 0 | 8 | 0 |
| medium-tinyseq-pp090-agreement | lobby.level | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-agreement | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-anchor_veto | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| medium-tinyseq-pp090-anchor_veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp090-anchor_veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-pp090-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| medium-tinyseq-pp090-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-pp090-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| medium-tinyseq-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| medium-tinyseq-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| medium-tinyseq-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-pp085-anchor_veto | phase.round_raw | 2 / 12 | 0 | 10 | 0 |
| tiny-pp085-anchor_veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| tiny-pp085-anchor_veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-pp085-two_votes | phase.round_raw | 2 / 12 | 0 | 10 | 0 |
| tiny-pp085-two_votes | lobby.level | 8 / 10 | 0 | 2 | 0 |
| tiny-pp085-two_votes | economy.gold | 8 / 10 | 0 | 2 | 0 |
| tiny-pp085-union | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| tiny-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| tiny-pp085-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-pp090-anchor_veto | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| tiny-pp090-anchor_veto | lobby.level | 2 / 10 | 0 | 8 | 0 |
| tiny-pp090-anchor_veto | economy.gold | 8 / 10 | 0 | 2 | 0 |
| tiny-pp090-two_votes | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| tiny-pp090-two_votes | lobby.level | 1 / 10 | 0 | 9 | 0 |
| tiny-pp090-two_votes | economy.gold | 7 / 10 | 0 | 3 | 0 |
| tiny-pp090-union | phase.round_raw | 11 / 12 | 0 | 1 | 0 |
| tiny-pp090-union | lobby.level | 9 / 10 | 0 | 1 | 0 |
| tiny-pp090-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| tiny-tuned-anchor_veto | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| tiny-tuned-anchor_veto | lobby.level | 7 / 10 | 0 | 3 | 0 |
| tiny-tuned-anchor_veto | economy.gold | 4 / 10 | 0 | 6 | 0 |
| tiny-tuned-two_votes | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| tiny-tuned-two_votes | lobby.level | 5 / 10 | 0 | 5 | 0 |
| tiny-tuned-two_votes | economy.gold | 3 / 10 | 0 | 7 | 0 |
| tiny-tuned-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| tiny-tuned-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| tiny-tuned-union | economy.gold | 9 / 10 | 1 | 0 | 0 |
| triple-pp085-pp085-anchor-veto | phase.round_raw | 8 / 12 | 0 | 4 | 0 |
| triple-pp085-pp085-anchor-veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-pp085-anchor-veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp085-tuned-anchor-veto | phase.round_raw | 9 / 12 | 0 | 3 | 0 |
| triple-pp085-tuned-anchor-veto | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-tuned-anchor-veto | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp085-two_votes | phase.round_raw | 8 / 12 | 0 | 4 | 0 |
| triple-pp085-two_votes | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-two_votes | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp085-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| triple-pp085-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp085-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| triple-pp090-pp090-anchor-veto | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| triple-pp090-pp090-anchor-veto | lobby.level | 6 / 10 | 0 | 4 | 0 |
| triple-pp090-pp090-anchor-veto | economy.gold | 8 / 10 | 0 | 2 | 0 |
| triple-pp090-tuned-anchor-veto | phase.round_raw | 7 / 12 | 0 | 5 | 0 |
| triple-pp090-tuned-anchor-veto | lobby.level | 7 / 10 | 0 | 3 | 0 |
| triple-pp090-tuned-anchor-veto | economy.gold | 8 / 10 | 0 | 2 | 0 |
| triple-pp090-two_votes | phase.round_raw | 6 / 12 | 0 | 6 | 0 |
| triple-pp090-two_votes | lobby.level | 6 / 10 | 0 | 4 | 0 |
| triple-pp090-two_votes | economy.gold | 8 / 10 | 0 | 2 | 0 |
| triple-pp090-union | phase.round_raw | 12 / 12 | 0 | 0 | 0 |
| triple-pp090-union | lobby.level | 10 / 10 | 0 | 0 | 0 |
| triple-pp090-union | economy.gold | 9 / 10 | 0 | 1 | 0 |
| anchor_veto | phase.round_raw | 5 / 12 | 0 | 7 | 0 |
| anchor_veto | lobby.level | 6 / 10 | 0 | 4 | 0 |
| anchor_veto | economy.gold | 4 / 10 | 0 | 6 | 0 |
| lenient_union | phase.round_raw | 10 / 12 | 0 | 2 | 0 |
| lenient_union | lobby.level | 9 / 10 | 0 | 1 | 0 |
| lenient_union | economy.gold | 7 / 10 | 3 | 0 | 0 |
| strict-two-model-consensus | phase.round_raw | 0 / 12 | 0 | 12 | 0 |
| strict-two-model-consensus | lobby.level | 0 / 10 | 0 | 10 | 0 |
| strict-two-model-consensus | economy.gold | 0 / 10 | 0 | 10 | 0 |

Coverage counts accepted visible fields / all visible fields, correct/32 is not accepted precision, and no-accept precision is N/A. Hidden crops do not count as correct; legacy oracle-gated hidden rejections are not automatic visibility evidence. Fields are nested within only twelve sources, and all footage is historical and already seen. No test-set or modern-patch,VOD or production inference. Predictor latency is per crop including first call/model load if applicable; not E2E video speed. Consensus latency is summed single-crop calls, not speed measured for an assembled pipeline. No source pixels exported.
