# New boundary evidence ablation: fixed original-generated model family

Motivation only: previous chroma adaptation and same-feature validity gate
failed unknown-safety/visible recall constraints. Never read, score or tune
on those holdouts here.

Design new local pixel features at rough hints only: for each oriented
perimeter side in the expanded context, scan an expected band for strongest
normal luma gradient, report support/strength/continuity across that line,
signed contrast, and offset. Record interior strongest horizontal/vertical
edge strength, support and contrast to the surrounding gradients. The 115
existing features stay intact. No truth boxes, true masks, class labels,
occluder positions or other oracle input to feature extraction.

Compare immutable exact current frozen classifier against two matched
ExtraTrees 64-tree refits, one original 115 features and one those plus 40
boundary/inner-edge descriptors. Both use the same 360 original generated
training scenes 1000000..1000359, fixed augmentation chroma 0,.25,1,1 per scene,
same balanced training rows, fixed seed32831, depth14, min leaf3. Existing
frozen box regressor uses only its original feature prefix, .45 classifier
cutoff unchanged for every arm. No threshold selection/sweep. Calibration
diagnostic only, no decisions from it: 12 fresh scenes per original family
(IID 9980100..9980111, shift9980200..9980211) at normal color, before
any holdout predictions.

Distinct independent procedural renderer has new paired-tile layout,
bevel geometry, original glyphs, and explicit two edge-cover and two
center-cover unknown truths per scene, independently noisy approximate
slot hints. Forty held-out scenes 9990100..9990139, 12 slots/scene,
paired normal/.25/gray views. Fresh original-family normal controls 24
IID seeds 10000100..10000123, shift 10000200..10000223. Counts/scene groups
reported separately, paired variants not independent. Preserve unknown
false cells, visible correct counts and correct visible-state + box IoU
>= .5, macroF1 and complete hint candidate prediction p50/p95. Include
unknown edge-cover and center-cover diagnostic counts separately to
expose perimeter confusion. All labels from generator only, no Riot art.
Retain baseline absent independent gain without normal-color regression
or unknown safety loss. Never post-tune heldout. No images/weights/per-case
outputs or model deployment.
