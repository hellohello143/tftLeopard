# Real-visual cloud diagnostic — 30 December 2026

The goal was to test the **actual released OCR component** on real game footage. The normal [YouTube player for Set 19.1 VOD](https://www.youtube.com/watch?v=kyaY7JmSnKA&t=1860s) opened at 31:00 but reported unable to play media and never advanced. A second [shorter creator upload](https://www.youtube.com/watch?v=Lr0piD-lH7Y) also reported unable to play. No YouTube video or audio downloaded. We therefore tested on a small private local set of **real historical gameplay screenshots**, not a complete VOD, using the RF100 released annotation dataset verified against its revision-pinned LFS hashes.

## Results

| Slice | Visible HUD labels | Original correct / wrong / abstained | Experimental correct / wrong / abstained |
|---|---:|---|---|
| Six development screenshots | 16 | 0 / 0 / 16 | 6 / 0 / 10 (final strict consensus tuned here) |
| Six previously unused screenshots | 16 | 2 / 0 / 14 | 5 / 0 / 11 (strict consensus frozen before this slice) |
| Total original | 32 | 2 / 0 / 30 | Not an independent model score |

Four additional field slots on two spectator/scouting screenshots were known manually to be not visible; both methods suppressed them using a manual view gate, not automatic visibility recognition. Three fields were manually reviewed per image: stage-round, player's HUD level, displayed gold. Exact-match stage score on second slice: 0/6; level: 3/5; gold: 2/5. The final experimental preprocessing uses manually calibrated tighter ROI for level, aspect restoration, inverted grayscale contrast, upscale, four Tesseract preprocessing views, agreement of at least two engine scores >=0.70 and no conflicting high-score candidate. Those raw scores are not probabilities. Initial looser consensus falsely read 29 as 2, so it was rejected. No other TFT gameplay fields were recognized or tested.

**Finding:** current architecture is a useful provenance/storage/verification foundation but plain Tesseract on downsampled, stretched 640×640 screenshots is severely inadequate. The new experiment is exploratory and insufficient for production. The reference images may come from nearby matches/creator and are not a truly blind match-disjoint test; treat all these frames as research/development data going forward. The actual native 1080p/1440p current-set input behavior is unmeasured. No model was trained, no visual asset or raw video is bundled. No user identity, comments or audio were captured.

## Reproduce

The scripts assume the original v0.1 project directory `tft-intelligence/workstreams/vision/vision.py` is a sibling of this diagnostic directory (adjust path or copy folder to be adjacent). With source use rights checked for your local diagnostic, run `fetch_reference_frames.py` to retrieve the twelve exact RF100 JPGs into private storage. It refuses digest/size mismatch. Use Python 3.12, Pillow, numpy, Tesseract in PATH. `python frame_diagnostic.py`, `python unused_diagnostic.py`, `python unused_baseline.py`; this will regenerate result JSON. `ocr_experiment.py` is the earlier one-variant experiment; `ocr_ensemble.py` runs strict consensus on development data only. Source files/ground truth and readbacks are included with byte hashes. Real crops remain local and are intentionally not redistributed. Do not promote these to training or test without rights and proper split review.

Source: [RF100 original release](https://universe.roboflow.com/roboflow-100/team-fight-tactics/dataset/1), [LibreYOLO mirror revision bb86f945](https://huggingface.co/datasets/LibreYOLO/team-fight-tactics/tree/bb86f9450fffa8b0ad4a012b9c41ef7487341aa7), CC BY 4.0 for dataset annotations/reference release; upstream imagery may have additional terms. Original dataset credited to Lukas D. Ringle, Roboflow 100 benchmark. Images are not embedded. Source hash and crop hash support private reproduction, not certification of the captured match.
