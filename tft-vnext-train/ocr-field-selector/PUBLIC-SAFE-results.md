# Two-stage field selector: measured results

Synthetic-only logistic field candidate ranking and isotonic winner calibration; no private weights/screenshots or real labels used in fitting. Real calibration group audited fixed only. Gate NOT MET.

Fresh OSIFONT test family, 4500 generated samples per field:

|Field|Prior exact-visible coverage / precision|Resolution candidate|Selector default|Selector strict|
|---|---:|---:|---:|---:|
|stage|36.2% / 61.6%|41.5% / 76.5%|41.7% / 74.8%|30.5% / 83.6%|
|level|25.8% / 87.4%|43.7% / 87.9%|36.4% / 95.1%|25.6% / 98.2%|
|gold|35.1% / 69.6%|18.1% / 94.9%|20.9% / 92.6%|19.7% / 94.5%|

Ranking raw candidate strings can improve coverage, but risk-calibrated suppression reduces coverage and the candidate discriminator remains insufficient under font/domain shift. No deployment.

Fixed audit on distinct previously reviewed real calibration group, 19 visible / 2 hidden, not a final independent test:

|Arm|Correct|Wrong|Abstain visible|False hidden accepts|
|---|---:|---:|---:|---:|
|prior|17|2|0|0|
|resolution_default|14|1|4|0|
|resolution_strict|12|0|7|0|
|selector_default|14|1|4|0|
|selector_strict|13|1|5|0|

No holdout/seen-diagnostic tuning; no new independent real date group available. Keep prior/private real-tuned candidates; selector is not a user gate winner. 4/4 API contract tests passed.
