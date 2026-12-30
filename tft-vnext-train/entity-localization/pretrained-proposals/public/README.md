# Multi-unit board vision diagnostic

Two fixed 1280×720 current-context static gameplay preview boards were selected from an already examined 18-source development corpus before running identity inference. They are not a representative match- or creator-separated holdout; exact capture patch/match identifiers were not independently established. References are manually annotated coarse visible body rectangles, independently visually corroborated on a subset by research agents (not human annotators), and can be incomplete. One-to-one IoU ≥ 0.50 matching measures overlap with those references, not truth about every unmatched prediction.

The candidate model combines the prior marker/body heuristic and up to 40 unsupervised pretrained DINOv2 patch-component proposals with an IoU deduplication rule. Actual proposed body crops are then ranked against frozen private generated current-set reference feature banks with DINO and MobileNet. These are shortlist hypotheses; all identity outputs remain unknown. No ground-truth body identity was available on the two selected boards, so identity accuracy is not defined.

| Board | Reviewed bodies | Proposed boxes | Matched | Missed | Unmatched proposals | Decoded full-board time |
|---|---:|---:|---:|---:|---:|---:|
| Own-HUD | 14 | 45 | 8 | 6 | 37 | 7.34 s |
| Crowded combat | 19 | 60 | 7 | 12 | 53 | 8.13 s |

These observed timings include marker detection, tiled patch inference and both per-crop identity backbones, excluding one-time initialization. They are single sample timings, not a p95 estimate. The model has poor localization precision and recall, significant inference cost, and no verified automatic identity accuracy. Results are not fit for automatic production annotation. See full-board-demo-aggregate.json and development-aggregate.json.

## Reproduce locally

The original source files under ../code implement candidate generation, privately authorized replay, evaluation and post-prediction overlay rendering. The public repository contains no images, exact source references, per-observation labels, raw predictions, private reference embeddings, derived classifier weights or third-party weights. To run, supply the approved local source and reviewed metadata in the expected input schema, exact hash-pinned weights referenced in the code, and the local ONNX Runtime environment. Inspect each script's path requirements. The public source alone cannot reproduce the private benchmark. Do not treat a shortlist, occlusion or missing detector proposal as game-state truth or deploy this as a live aid.

The patch affinity component proposal is an original experimental implementation inspired by the [TokenCut paper](https://openaccess.thecvf.com/content/CVPR2022/html/Wang_Self-Supervised_Transformers_for_Unsupervised_Object_Discovery_Using_Normalized_Cut_CVPR_2022_paper.html); DINOv2 source and license details are in the pinned pretrained source registry.
