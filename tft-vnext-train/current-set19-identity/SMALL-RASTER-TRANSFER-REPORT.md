# Low-resolution shop evidence: prospective transfer experiment

## Development procedure

The adaptation saw only four earlier 1280×720 development stills, downsampled in memory to simulated 640×360 with Lanczos and BOX+JPEG45. The two variants are correlated and not genuine independent low-resolution data. The earlier 10-video Setsuko/Kurumx cohort was excluded by exact SHA, never used to tune or repeat the experiment.

Upper-art matching isolates the top 70% of the native shop artwork, removing much of the overlaid trait text; compares with pinned official splash crops at three upper fractions and two crop scales. A held-back baseline candidate is rescued only when full and upper art top-1 agree and both frozen score/margin pairs pass; all outputs remain review candidates. Low-res price uses six correlated whole-token OCR views at native horizontal shifts −1/0/+1, each with original and 2× nearest crop preprocessing. Two matching valid whole digit tokens required, and any dissent among valid tokens withholds the result. No price fuzzy mapping. Smaller crop preprocessing does not change native frame resolution.

| Old 720-derived stress (16 names, 4 empty per variant; not independent) | Baseline art | Upper supported art | Baseline prices | Multiview prices |
|---|---:|---:|---:|---:|
| Lanczos | 14 correct | 16 correct | 9 correct, 0 wrong | 10 correct, 0 wrong |
| BOX+JPEG45 | 13 correct | 16 correct | 6 correct, 2 wrong | 9 correct, 0 wrong |

No wrong art candidate or true-empty false candidate in either dev variant. Existing synthetic-only gold OCR strict threshold abstained on all 16 known prices per variant; direct general-font template shape corroboration was too sparse. Negative results retained in separate aggregates. The dev-only selection froze adaptation before prospective scores.

## Fresh, genuinely native 640×360 source-held comparison

Two reviewers independently agreed 40/40 slot states across eight previously unseen video sources from three creators. 22 printed names and prices, 3 explicit empty, 15 scout-hidden (not empties). Exact hash exclusions were applied to the old development and Setsuko/Kurumx manifests. Exact capture patch and game ID remain unverified; this is an independent source-local diagnostic, not competitive full-game accuracy.

| Metric | Baseline | Adapted |
|---|---:|---:|
| Correct named review candidates | 10/22 (45.5%) | **15/22 (68.2%)** |
| Wrong named candidates | 0 | 0 |
| Named abstentions | 12 | 7 |
| False candidate on true empty | 0/3 | 0/3 |
| False candidate on scout-hidden slots | 0/15 | 0/15 |
| Correct prices | 11/22 | 9/22 |
| Wrong prices | 1 | **0** |
| Price abstentions | 10 | 13 |
| Layout candidates | 5/8 | 5/8 |
| Warm complete frame p95 | 26.68 ms | 128.28 ms |

The upper-art branch itself recovered five named review candidates (+22.7 percentage points over baseline); the optional icon/price combination added no additional names on this cohort. Six-view price safety improves the observed wrong-read count but reduces coverage and increases latency. The windowed/taskbar-containing source is included in the denominator with no manual crop adjustment; no per-source result is exported. No excluded/hidden slot is counted as a correct empty. No identity or price promotion.

Warm CPU includes standard profile geometry, art, all configured price OCR views, and optional icon ranks; excludes image decoding, initialization and manual truth. Per-source annotations and pixels stay private. The public code requires authorized local source consensus manifests and pinned locally fetched official reference images. No actual game media, official art, derived weights, or row labels bundled.

The prospective evaluator first failed on an unused import before opening any source. Removed only the unused name; corrected evaluator digest `e7a0933f4c42d894f02b01cd8ea177fb0a49bc7d778cdbb0993f2ace2e702d1d`. Recognition code, thresholds, protocol and source freeze hashes remained unchanged. No alternative post-score pass was run.
