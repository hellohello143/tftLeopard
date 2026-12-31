# Matched-resolution center vs anchors: untrained resource audit

The earlier resource result mixed native center input and upscaled anchor input. This prospective software audit fixes that comparison without changing either trainer default: a generated W1152×H640 noise tensor is an exact unchanged processed raster for all three branches under normal preprocessing. A separate W640×H360 generated noise raster exercises their actual default pipeline (center pads to W640×H368; anchors resize and pad to W1152×H640). Fresh seeded random weights, one CPU thread, two warmup and five timed calls per branch/mode, rotated interleaving. No source gameplay, training, labels or accuracy. Matched dimensions do not make the architectures, learned capacity, normalization or decoding algorithms equivalent.

## Matched processed raster: all branches W1152×H640

| Stage median ms | Center stride8 | Original anchors | Compact anchors |
|---|---:|---:|---:|
| Preprocess | 0.537 | 12.533 | 12.651 |
| Backbone (center fusion included) | 34.314 | 209.318 | 215.259 |
| Center or RPN output head | .313 | 18.325 | 17.899 |
| Anchor grid + proposal decode | n/a | 1.459 | 1.069 |
| RPN filter + NMS | n/a | 3.676 | 4.331 |
| ROI pool + head | n/a | 117.832 | 117.433 |
| ROI filter + NMS | n/a | .778 | .804 |
| Native output format | n/a | .295 | .294 |
| Center peak filter + decode (no NMS) | 4.336 | n/a | n/a |
| **Total median** | **39.732** | **362.909** | **371.104** |
| Max (5 samples) | 45.702 | 399.418 | 441.181 |

The anchor filtering rows include NMS together with filtering/top-k/selection or ROI postprocessing, not isolated NMS kernel timings. Most anchor computation here is in backbone and ROI pooling/heads, not anchor generation or NMS. All branches emitted 100 unreviewed candidates on generated input; both anchor RPNs retained 300 proposals before ROI. Random score distributions and architecture choice determine these workloads; counts say nothing about false positives or recall.

| Exact named tensor payload bytes (matched) | Center | Original | Compact |
|---|---:|---:|---:|
| Model parameters | 378,580 | 75,818,516 | 75,787,676 |
| Processed pixels | 8,847,360 | 8,847,360 | 8,847,360 |
| Emitted feature maps/fusion | 2,211,840 | 1,658,880 | 1,658,880 |
| Raw output head | 230,400 | 486,000 | 291,600 |
| Anchors | 0 | 388,800 | 233,280 |
| Retained RPN proposal boxes | 0 | 4,800 | 4,800 |
| ROI logits + regression | 0 | 12,000 | 12,000 |

Exact payloads of selected named live tensors, not peak memory or RSS. Intermediate activations, temporary tensors, parameters outside this list (e.g. nonparameter buffers), allocator/process overhead and runtime working memory are not represented by these payloads. The center fusion tensor is actually larger than the emitted anchor features at matched raster, despite the much smaller model.

## Native default pipeline (640×360 original)

| Branch | Actual padded W×H | Median generated tensor→candidate ms | Maximum (five samples) |
|---|---|---:|---:|
| Center stride8 | 640×368 | 13.794 | 17.813 |
| Original anchors | 1152×640 | 383.341 | 419.050 |
| Compact anchors | 1152×640 | 384.609 | 434.845 |

The generated matched-raster result suggests the smaller architecture's computational advantage is not just due to lower effective resolution. It does **not** prove acceptable real-body recall, real speed in the broader TFT pipeline or maintained accuracy: these are untrained models, different widths/depths and different proposal mechanisms. Keep actual supervised evaluation and calibrated abstention as gating requirements. Compact anchor count alone did not deliver a credible stage-total timing benefit here.

Manual staged candidate output exactly matched the ordinary uninstrumented path for every branch/mode and timed repeats were deterministic. Two unit tests passed for tensor byte counting and native candidate clipping. Reproduce with python -m unittest -v test_payload; python audit.py. Dependencies are pinned with hash lock; only aggregate numbers, original audit code and generated tests are allowlisted. No source media, weights or predicted rows included.
