# Visual acquisition — new source probes and import tools

This workstream acquired **22 exact hash-unique stills** (19 publisher-linked public thumbnails from five Roboflow object-detection projects, 3 native 1920×1080 screenshot examples from TFT-Copilot). The raw local files remain in private/ and must be excluded from all packaging. No source video/audio downloaded, no training performed, no original Roboflow annotation export acquired. Repository/project licenses are not necessarily a grant for separately owned underlying Riot artwork. Usage remains private diagnostic review only.

## Sources with practical promise

- [TFT Menus v10](https://universe.roboflow.com/kaikys-workspace/tft-menus/dataset/10), CC BY 4.0 project declaration, May 2026, 4,321 images, release named Full HD, 47 class names in overview. All images are in train; none in validation or test. Actual patch and source-group metadata need verification after permissioned import. This is the strongest prospective native UI localization source.
- [TFTmommyAI v4](https://universe.roboflow.com/tftmommyai/tftmommyai/dataset/4), CC BY 4.0 project declaration, February 2025, 167 exported images (147 train / 10 valid / 10 test), source overview 69 images, 28 labels. Created augmented variants; no claim that counts represent independent games.
- [TFT A-Z](https://universe.roboflow.com/kaikys-workspace/tft-a-z), CC BY 4.0 project declaration, 2026, 360 images on current overview, 27 listed OCR classes. Same author and similar layouts as TFT Menus; group jointly until provenance verifies distinct matches. Raw label export unavailable.
- [Item-recognition](https://universe.roboflow.com/tftbot/item-recognition), CC BY 4.0 declaration, 2024, 25 source images (64 version entries), 172 listed classes; previews are item-specific crops, not full frames. No validated ID crosswalk.
- [Tft objectdection](https://universe.roboflow.com/milton-bergstrand-a5vcb/tft-objectdection), CC BY 4.0 project declaration, 2024, 83 source images (199 version entries), enemy/own unit and legends classes. Owner label cannot be transferred without source conventions and visual context.
- [TFT-Copilot](https://github.com/ZhongliangGuo/TFT-Copilot) explicitly publishes three 1920×1080 example screenshots for trying the recognition tool. Project software uses PolyForm Noncommercial 1.0.0; author specifically states training dataset omitted. Acquired the three exact pinned raw Git files for private noncommercial diagnostic review only, not training or public release. Required Notice: Copyright TFT Copilot contributors. Underlying game art rights separate.
- [Set17 Unit Detector YOLO](https://huggingface.co/datasets/Ashen0li/tft-set17-unit-detector-yolo), 5,240 claimed synthetic/isolated unit images, 18,014 boxes. License explicitly other; source card notes Riot asset ownership. Rights unclear and no asset acquired.
- [OmniGame-Bench](https://huggingface.co/datasets/ZhaokunYan/OmniGame-Bench) has 50 TFT questions-video references (500 QAs), already covered in Atlas metadata. QAs are not per-frame bounding boxes; no duplicate acquisition, no archive/media downloaded.

Direct Roboflow overview returned 403; public search pages exposed explicit direct thumbnail sample links, which we fetched as linked (no guessed original-image URL or auth bypass). [Official SDK](https://docs.roboflow.com/reference/platform/python-sdk) requires an authorized API key for actual data export. Full modern annotation export remains blocked; user can later provide authorized COCO ZIP. Wider search details in search_inventory.json.

## Actually measured evidence

19 publisher-linked thumbnails are 15 200×113 full-frame-like screenshots and 4 200×200 item-area crops. A single reviewer annotated 99 approximate thumbnail region boxes and 12 literal level/XP observations across the four cropped images. No upstream object label boxes or source class IDs were retrieved. On the 15 full-frame-like thumbnails, 4 have upper shop-card panels, 8 lower shop-card panels, one upper choice panel, one right detail panel, one uncertain bottom strip (not confidently a shop). Wrong fixed bottom-only HUD reading is therefore a real failure mode, not theoretical. The native three samples show own board + shop, scouted board with no own shop and return control, and augment choice overlay; 27 coarse native-coordinate rectangles and 3 scene records provided. No patch identification by date or appearance.

Exact-byte audit: 22 unique new SHA256, zero exact overlaps against 1,581 RF100 source image hashes and 73 previously verified locally available raw RF100 images. Perceptual hash screening flagged six internal similar-layout pairs (including item preview 02/03 Hamming distance 2; mommy01/02 distance 4). Different hashes/datasets do not establish independent matches, especially on the same workspace or visual scene. No real-game model training performance measured. Real matches/patches are unknown.

source_class_mapping.jsonl maps 105 published class strings to 51 possible ontology localization hint rows only; source class IDs unseen, never directly assign a canonical entity or field value. No static identity transfer.

## Future authorized export

Receive only an authorized Roboflow COCO ZIP with rights recorded for intended use. Run:

    python validate_coco_export.py /path/to/export.zip --source-id tft-menus --version 10 --declared-license "CC BY 4.0 project declaration" --output metadata.json
    python plan_reviews.py metadata.json --limit 60 --group-cap 3 --output human_review_queue.json

Validator checks ZIP member safety, duplicate paths, bounds, source image hashes, decoded dimensions, original source split and class IDs, COCO category/reference integrity and exact cross-split duplicates. It extracts no image pixels; report remains pending human rights and semantics clearance. Queue is source-group-aware and caps unresolved groups; never turns near-identical images into independent examples, never auto-trains. If export has no validation split, build verified match/creator/session groups manually before assigning splits. Annotate visible fields with evidence and unknown/occluded state, only from authorized native post-game footage.

Five fixture tests passed. No actual exported archive ingested because source export permission/access is not established. See LOCKED_BENCHMARK_PLAN.md for user's future 1,000 distinct screenshot benchmark gate. That collection is not started.
