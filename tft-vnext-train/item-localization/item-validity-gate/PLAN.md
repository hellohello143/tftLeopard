# Preregistered separate generated item-slot visibility gate

Motivation only: prior chroma augmentation improved new synthetic renderer
state F1 but failed false-occupancy/normal-color preservation. The previous
holdouts are not read, rescored or used for tuning.

Train two actual balanced ExtraTrees classifiers, each 64 trees, depth 14,
leaf 3, fixed seed 32831, on the same 360 original procedural training scenes
1000000..1000359 with fixed 25% grayscale/25% .25 chroma/50% unchanged
augmentation. Three-state augmented classifier learns empty/occupied/unknown;
separate binary gate learns valid (=empty or occupied) vs unknown from exact
same generated rows. Both use the 115-feature existing slot representation.
No extra examples; additional gate model capacity/inference is counted.
Freeze exact original numeric model, frozen box regressor and 0.45 multiclass
cutoff. No canonical output changes.

Calibrate only on six new original-generator groups (18 scenes/group,
disjoint seeds 9950100..9950117, 9950200..9950217, 9950300..9950317,
9950400..9950417, 9950500..9950517, 9950600..9950617; IID and shifted profile
crossed with chroma 1,.25,0). Choose threshold separately for scalar guard
score 1 - augmented P(unknown) and learned binary P(valid), fixed grid
0,.1,...,.9,.95,1.01. A gate may only withhold valid-state proposals, never
promote or alter them. Feasible thresholds must have unknown→empty and
unknown→occupied counts each no worse than baseline in EACH calibration
group. Maximize aggregate count of correct visible-state predictions among
feasible thresholds; ties prefer higher threshold. All-abstain is feasible.
Freeze both thresholds before obtaining any holdout prediction.

Distinct independent new original renderer, different size/layout/geometry,
original thin/filled symbols, drawer/panel design and heterogeneous occlusion
cover. Forty held-out scenes 9960100..9960139, 12 labels per scene balanced,
paired colors 1,.25,0. Fresh original-family normal controls 24 IID seeds
9970100..9970123 and 24 shifted seeds 9970200..9970223. Never pool the paired
color variants as independent. Four arms: original frozen, augmented, matched
scalar guard, learned binary gate. Per-condition confusion, macro-F1, visible
correct recall, joint correct-state + box IoU>=.5, unknown→empty and unknown→
occupied counts/denominators, full hint-candidate prediction p50/p95. Retain
baseline unless coherent independent-style gain without normal-color visible
correctness or unknown safety deterioration; new real data remains necessary
for any actual Set 19 claim. No retraining on the held-out results. Source and
aggregate only; no per-example outputs, images, or weights published.
