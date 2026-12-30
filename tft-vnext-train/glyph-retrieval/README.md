# Whole-token retrieval — independent segmentation-free lane
Trained from original generic rendered glyph strings only. This is an experimental alternative to V1/V2 character segmentation, not a trained TFT field detector.

## Architecture
- Each crop proposes four separate threshold-derived **whole token** regions, preserving touching digits instead of cutting individual character candidates. Input is original RGB ROI pixels and one field name, no source ID/answer or visibility hints.
- Aspect-preserving image/HOG/projection features plus explicit width/height aspect and foreground density. Per-field 56-dimensional randomized PCA learned on synthetic prototype features, with partial variance scaling and two geometric dimensions.
- 18,714 original synthetic prototypes: stage 3,427 (718 reject) covering 81 valid stage strings; level 1,789 (724 reject) covering 10 values; gold 13,498 (1,646 reject) covering all 1,000 values 0–999. No pixels or fonts stored in the learned prototype array.
- Nearest-prototype class retrieval, competing-label margin, local support, and consistency across threshold variants. Competing vote ties and invalid/reject outcomes abstain. No forced value/grammar completion.
- Learned logistic correctness gate on a separate synthetic set (1,500 generated examples, 806 with stable candidate). Then an independent 1,200-sample synthetic acceptance calibration (400 per field) chooses threshold with same 98% accepted precision target, zero unknown assertion, minimum 15 accepts. Thresholds frozen before test and any historical inference.
- Train rendering seeds 57923+field index, correctness-gate 77211+field index, sequence threshold calibration 88232+field index, unchanged holdout 19477. Font manifest lists underlying font hashes/notice hashes; exact retrieval training seeds here supersede general generator defaults in the font split manifest.
- Training and all calibration plus heldout measured 138.57 s local CPU, one BLAS thread configured. Safe NPZ arrays use allow_pickle=False, no executable weight artifact. SHA256 6be3d6c38ab64f2559fa553f127b3ca21f5c0a0e1406979bc3ab7023bc0e1236.

## Result
Same untouched 960 synthetic heldout examples as V1/V2:
- Stage: 69/240 correct, 3 wrong visible, 0 hidden false; 95.83% accepted precision.
- Level: 81/240 correct, 1 wrong visible, 0 hidden false; 98.78% accepted precision.
- Gold: 33/240 correct, 0 wrong visible, 0 hidden false; 100% on 33 accepted examples only.
- All 36 historical screenshot crops abstained (32 visible, four hidden): no absolute real gameplay improvement; no accepted precision denominator.
- Independent synthetic stress suite, 864 generated examples: 125 correct, 137 accepts, seven wrong token assertions, five false unknown assertions. Coverage improved but the risk gate does not generalize under severe degradation. Not eligible as an autonomous extraction path.

## Use
```python
from PIL import Image
from retrieval import predict_crop
prediction=predict_crop(Image.open("your_authorized_crop.png").convert("RGB"),"lobby.level")
```
Run train_retrieval.py for reproducibility; model weights are pure numerical NPZ arrays. benchmark.py has separate predict and score steps; stress_benchmark.py regenerates independent synthetic challenge (no images stored). The historical benchmark manifests are source-linked metadata only; fetch/provide the original authorized private images separately. The 12 historical square screenshots and their manual ROIs are not a live or temporal benchmark.
