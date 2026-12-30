# Offline candidate inference integration

This directory is **source only**. Experimental image-level OCR and entity proposals, not a game-state analyzer, live-game tool, or confirmed gameplay fact producer. Raw media and private real-data fine-tuned weights/manifests remain outside the public repo. No downloads. The public pretrained model fetch recipe is documented in the project's pretrained OCR directory.

Dependencies: Python 3.11+, NumPy, Pillow, SciPy (private OCR feature/decode code), local ONNX Runtime (pretrained readers). Use the existing project source tree and hash-pinned model files. All local artifact paths and registry are explicit.

Generated demo, from project root:
```sh
python tft-public-footage/integration-qa/code/unified_inference.py --workspace . --ocr pp-tiny --out generated-candidates.json demo
python tft-public-footage/integration-qa/code/test_contracts.py
```
Optional entity reader: supply --entity-weights-sha256 with the separately verified SHA of tft-vnext-train/entity-localization/v2/weights.npz. Pretrained medium is a separate reader (pp-medium). Real fine-tuned reader requires --ocr private-real and --private-model-manifest pointing to the authorized private result-summary manifest and adjacent pinned weight files. Do not publish this manifest or weights.

For an authorized real local completed-game screenshot, select local mode and supply --source, --profile, --registry and --grant-id. Use an existing exact source analyze_local grant. A reviewed profile has layout, source_sha256 and unique fields (field, roi_xyxy, roi_rgb_sha256, visibility). Supported layout is only a specifically reviewed 640×640 legacy ROI profile. Visibility must be visible_region_reviewed, occluded_reviewed or unknown. Compute ROI SHA as SHA256 of ASCII RGB:WxH: followed by original RGB crop bytes. Legacy numeric boxes are 25/26×19 stage, 35×19 level, 21×19 gold. Modern top shop, choice overlays, crop-only views, and unknown geometry are refused. Grant and source/profile hashes rechecked at output commit. Source_pts is null for a still; no time invented.

The tool pins weight bytes, refuses invalid geometry/hash, skips reviewed unavailable fields, logs only typed candidates and raw uncalibrated scores, and never exports model raw text or image pixels. Entity body coordinates are continuous estimates, marker coordinates integer, and semantic identity, occupancy and zone stay unknown. The model output is not a canonical fact; no training/publication authorization inferred. This CLI is explicit opt-in, not integrated into legacy automatic release.

Private reproducibility audit: audit_holdout.py prepare, predict (separate arm prior/finetuned), score. The prepare step validates source-only manifest metadata, verifies normalized training-manifest digest without displaying training label values, confirms exact independent rater matches, and writes label-free test inputs. The predict step receives only the test crop specification and source/model manifests, not labels. The score step verifies independent replay against frozen recorded prediction artifacts. Only the seven existing locked historical test images are evaluated; no hidden test fields and no modern gameplay proof. All outputs of this private audit stay private.

CPU profile on generated scenes: profile_cpu.py --workspace . --entity-weights-sha256 <verified digest> --readers pp-tiny --out profile.json. Generated timings omit media decode, localization outside marker proposals, calibration, storage, human review and full VOD schedule. Do not extrapolate production FPS.
