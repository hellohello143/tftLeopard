# Source-context token eligibility (new generated full source panels)

No qualified real/capital current gameplay source is available. These are
original generated source canvases with genuinely drawn neighboring pixels,
candidate ROI coordinates and actual captured source edges, not a true token
box or latent extent witness. We test whether full-source local context helps
reject candidate crops with visible neighboring extension, without promoting
any output to accepted literal or inferring hidden suffix digits. Existing
segmented OCR default/strict stays 1.01 (all-withhold).

Fit two matched balanced 48-tree binary eligibility heads (depth12, leaf3,
seed182026) on the exact same 5,000 fresh generated complete/incomplete
source panels (new seed1821100, licensed local training DejaVu/Liberation,
whole-line renderer). Crop-only features60 vs same +48 actual horizontal
source band descriptors (observed width fraction, intensity profiles,
foreground support and row alignment). Features only observed pixels,
candidate ROI and actual captured geometry. Fixed .90 threshold, no
threshold search. Deterministic diagnostic crop-edge rule vs source-envelope
rule: also require both actual neighboring bands at least wing width and
little observed surrounding ink. Wing=max(4,round(.6*crop height)); no
padding outside frame. Absence of ink in this finite band is not proof of
source token extent.

Construction categories: complete clean/nearby unrelated decoration or
glyph/near actual frame edge; incomplete visible nearby extension/far
extension beyond band but captured/frame-truncated unseen extension/
ROI cuts actual glyph with remaining ink in source/opaque crop cover/blank.
The trait that an unrelated neighbor is not part of the token is generator
truth, not visually supplied metadata. Same rough crop/position and
actual margins can be plausible for both. Separate fresh 600-panel
original-family calibration diagnostic (seed1822200, no selection).
Independent manual-per-character uneven layout renderer, held-out Noto/OSI
fonts, 800 normal panels seed1823300 and 800 compact seed1824400. Compare
complete coverage, incomplete false accepts and negative kinds, abstentions,
full eligibility pipeline p50/p95 including observed context.

Fresh 160 source quartets (seed1825500) generated independently:
A complete prefix in source with blank adequate captured right context;
B same exact prefix crop + genuinely visible digit appended next to it
inside the captured source (not part of ROI). Verify byte-identical crops
but distinct source pixels; test whether context changes acceptance.
C complete prefix at actual captured frame edge, versus D conceptual
longer source with extension entirely beyond same captured frame.
Verify entire captured source, candidate ROI, crop and aspect identical
for C/D; compare equal deterministic scores and abstention. This pair is
balanced and correlated. Finite local context can provide added information
when the extension is actually observed, but cannot resolve unobserved
source extent or semantic attribution of a neighboring mark. Do not
infer hidden digits, token identity, complete field or gameplay state.
No actual imagery, per-case outputs, weights, old holdout tuning, public
accuracy or default promotion.
