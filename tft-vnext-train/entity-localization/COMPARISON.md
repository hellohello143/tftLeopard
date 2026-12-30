# Frozen hypothesis comparison

No champion recognition, occupancy, actual health or modern game accuracy is measured. Synthetic and fixed legacy diagnostics are separate, historical body boxes only; V2 developed after V1 results, so historical data is not a blind V2 test. No model selection or threshold optimization used historical labels.

| Split | Body refs | Method | IoU.50 matches | Precision | Recall | F1 |
|---|---:|---|---:|---:|---:|---:|
| synthetic_iid | 686 | baseline | 141 | 0.127 | 0.206 | 0.157 |
| synthetic_iid | 686 | v1 synthetic learned | 420 | 0.765 | 0.612 | 0.680 |
| synthetic_iid | 686 | v2 domain learned | 494 | 0.910 | 0.720 | 0.804 |
| synthetic_iid | 686 | v2 learned marker + heuristic body | 146 | 0.269 | 0.213 | 0.238 |
| synthetic_iid | 686 | v2 heuristic marker + learned body | 320 | 0.289 | 0.466 | 0.357 |
| synthetic_shift | 1011 | baseline | 129 | 0.087 | 0.128 | 0.104 |
| synthetic_shift | 1011 | v1 synthetic learned | 367 | 0.635 | 0.363 | 0.462 |
| synthetic_shift | 1011 | v2 domain learned | 517 | 0.849 | 0.511 | 0.638 |
| synthetic_shift | 1011 | v2 learned marker + heuristic body | 126 | 0.207 | 0.125 | 0.156 |
| synthetic_shift | 1011 | v2 heuristic marker + learned body | 352 | 0.239 | 0.348 | 0.283 |
| historical_dev_diagnostic | 61 | baseline | 16 | 0.222 | 0.262 | 0.241 |
| historical_dev_diagnostic | 61 | v1 synthetic learned | 5 | 0.200 | 0.082 | 0.116 |
| historical_dev_diagnostic | 61 | v2 domain learned | 5 | 0.116 | 0.082 | 0.096 |
| historical_dev_diagnostic | 61 | v2 learned marker + heuristic body | 15 | 0.349 | 0.246 | 0.288 |
| historical_dev_diagnostic | 61 | v2 heuristic marker + learned body | 5 | 0.069 | 0.082 | 0.075 |
| historical_unused_diagnostic | 45 | baseline | 33 | 0.429 | 0.733 | 0.541 |
| historical_unused_diagnostic | 45 | v1 synthetic learned | 9 | 0.243 | 0.200 | 0.220 |
| historical_unused_diagnostic | 45 | v2 domain learned | 3 | 0.058 | 0.067 | 0.062 |
| historical_unused_diagnostic | 45 | v2 learned marker + heuristic body | 31 | 0.596 | 0.689 | 0.639 |
| historical_unused_diagnostic | 45 | v2 heuristic marker + learned body | 3 | 0.039 | 0.067 | 0.049 |
| historical_combined | 106 | baseline | 49 | 0.329 | 0.462 | 0.384 |
| historical_combined | 106 | v1 synthetic learned | 14 | 0.226 | 0.132 | 0.167 |
| historical_combined | 106 | v2 domain learned | 8 | 0.084 | 0.075 | 0.080 |
| historical_combined | 106 | v2 learned marker + heuristic body | 46 | 0.484 | 0.434 | 0.458 |
| historical_combined | 106 | v2 heuristic marker + learned body | 8 | 0.054 | 0.075 | 0.063 |
| fresh_randomized_domain | 933 | baseline | 64 | 0.038 | 0.069 | 0.049 |
| fresh_randomized_domain | 933 | v1 synthetic learned | 61 | 0.112 | 0.065 | 0.083 |
| fresh_randomized_domain | 933 | v2 domain learned | 237 | 0.578 | 0.254 | 0.353 |
| fresh_randomized_domain | 933 | v2 learned marker + heuristic body | 65 | 0.159 | 0.070 | 0.097 |
| fresh_randomized_domain | 933 | v2 heuristic marker + learned body | 209 | 0.123 | 0.224 | 0.159 |
