![tftLeopard — an original snow leopard mascot examining an icy observation grid](art/banner-v2.svg)

# tftLeopard

**An evidence-first, offline vision research system for Teamfight Tactics.**

Turn completed-game recordings into source-linked observations for review and agent-readable datasets. HUD recognition, entities, temporal state, catalogs and query tools are separate research modules. Missing or ambiguous information stays unknown.

[Quick start](#quick-start) · [Benchmark results](#verified-benchmark-results) · [How it works](#how-it-works) · [Project map](#project-map) · [Roadmap](docs/ROADMAP.md)

> **Current status:** research prototype, not a live-game overlay or gameplay automation. Real historical still-image adaptation is measured; independent current-patch video validation and production annotation are not established.

## Quick start

Run a generated, offline OCR demonstration using the included synthetic checkpoints. No Riot account, gameplay download, GPU, or private research assets are needed.

```bash
git clone https://github.com/hellohello143/tftLeopard.git
cd tftLeopard
python -m venv .venv
source .venv/bin/activate
python -m pip install numpy Pillow scipy

python tft-vnext-train/runtime-demo/ocr_runtime.py demo
python tft-vnext-train/runtime-demo/test_runtime.py
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` instead. The starter targets Python 3.10+ and was exercised with Python 3.12. The example emits typed candidates for generated text, including explicit abstentions; it is **not an accuracy benchmark**.

Want to go further?

- [Begin with the synthetic demo](docs/START-HERE.md): what runs immediately, installed dependencies, expected outputs, and candidate JSON.
- [Unified offline inference](tft-public-footage/integration-qa/code/README.md): source-bound image OCR and class-agnostic entity candidate proposals with model hashes and explicit rights checks.
- [Vision extraction prototype](tft-intelligence/workstreams/vision/README.md): original presentation timestamps, reviewed geometry, evidence, and FFmpeg/Tesseract dependencies.
- [Published model inventory](CHECKPOINTS.json): exact hashes for the bundled synthetic numeric checkpoints and layout checkpoint transport parts.

## Verified benchmark results

![Two historical adaptation experiments. Correct OCR fields increased from 17 of 21 to 20 of 21, with zero incorrect accepts in both; entity localization F1 rose from 0.404 to 0.606 against 48 reference boxes.](art/benchmark-v2.svg)

The result is genuine real-image training, but deliberately small: **49 historical TFT stills** from the RF100 source TRAIN split, separated by filename date into 35 training, seven calibration and seven held-out images. Exact source hashes from the previous 24 diagnostic stills were excluded. Filename-date groups do not establish independent matches or creators.

| Experiment | Frozen baseline | Experimental candidate | Scope |
|---|---:|---:|---|
| [HUD OCR adaptation](tft-public-footage/training/PUBLIC-SAFE-aggregate-report.md) | 17/21 correct; 4 abstained | **20/21 correct; 1 abstained** | 21 visible fields; zero incorrect accepts in both |
| [Class-agnostic localization](tft-public-footage/rf100-real-training/entity-adaptation/PUBLIC-README.md) | F1 0.404 | **F1 0.606** | 48 source reference boxes; IoU ≥ 0.50 |
| [HUD crop localization](tft-public-footage/hud-localizer/README.md) | 0/21 synthetic gate; 19/21 fixed ROI | **21/21 localized** | Same historical holdout; downstream OCR 20 correct, 0 wrong, 1 abstain |
| [Open-set unit identity](tft-public-footage/rf100-real-training/identity-adaptation/PUBLIC-README.md) | Retrieval top-1 12/19 known | Logistic top-1 14/19 known | Oracle body crops; **0/48 identities accepted** |
| [External OCR audit](tft-public-footage/ocr-reuse-report/REUSE-REPORT.md) | Stock Tesseract 11/32 correct | Tesseract Best 0/32 | Seen historical development diagnostic; negative transfer |

**HUD pipeline timing (engineering replay):** [scene router + localizer + OCR](tft-public-footage/scene-router/README.md) returned 20/21 correct (95.2%) on the same seven already examined historical images. Across 56 warmed repeats, median was 26.1 ms and p95 46.9 ms per frame, excluding entity inference and video decoding. This is preliminary, not the required independent modern HUD benchmark.

**Current Set 19 research:** the [patch-pinned identity catalog and reference matcher](tft-vnext-train/current-set19-identity/PUBLIC-README.md) covers 94 canonical champion IDs and maps the exact 19.2 client model references; raw game art is not distributed. One named shop diagnostic (capture patch not independently verified) ranked all five cards correctly, accepted three, and abstained twice. This is not 3D board-unit accuracy. The [entity optimization](tft-vnext-train/entity-localization/optimization/code/README.md) reproduces 44/44 complete frame candidate outputs with warm median 40–47 ms vs 210–233 ms (approximately fivefold gain); current native performance remains unqualified.

**Modern 720p verification:** [independent current-context QA](tft-vnext-train/modern-hud-qa/public/README.md) found **2/9** readable stages correct in the first automatic branch (p95 158.81 ms); a second targeted branch read 2/7, p95 130.6 ms. Both fail the 95%/100 ms gate. By contrast, pre-reviewed glyph crops from a single official pre-release source gave 18/18 exact readback, including four-digit gold, clearly separating text recognition from the failed native ROI/visibility pipeline. The compact current 3D reference matcher withheld all seven independently reviewed staged unit bodies; see [modern identity report](tft-vnext-train/current-set19-identity/PUBLIC-README.md). No production-readiness claim.

**Why the abstentions matter:** the conservative real-calibration OCR arm accepted none of the 21 holdout fields; the test contains no hidden OCR fields. Localization metrics are relative to incomplete source labels and identity rankings use known reference crops, not detected entities. A high score on a small still-image test is not full-game accuracy.

[Read the benchmark methodology and limitations](docs/BENCHMARKS.md) · [Follow the experiment ledger](tft-progress/EXPERIMENT_LEDGER.md)

## How it works

![Evidence path: verified sources lead to decoded PTS and regions, then model candidates, a candidate ledger, review and structured queries. Experimental model output is never automatically promoted.](art/evidence-flow-v2.svg)

The design separates three kinds of output:

1. **Direct observations and evidence:** exact source SHA, coordinates, original timestamp where available, reviewed layout, provenance and permitted use.
2. **Experimental candidates:** individual OCR values, marker/body proposals and temporal hypotheses with raw confidence scores; unknown or hidden state remains unknown.
3. **Reviewable structured data:** normalized schema, item/entity catalogs and queries. Confirmed facts require the appropriate review and provenance; candidates do not automatically become facts or training labels.

The pipeline is built around completed-game material. It records the information available from the recorded viewpoint, never assumes opponent or hidden game state, and does not use post-event evidence to silently improve causal claims.

## Project map

| Area | Where to begin | What's working |
|---|---|---|
| Atlas foundation | [tft-intelligence](tft-intelligence/README.md) | Acquisition permissions, ontology, schema, items, vision prototype, evaluation and query tooling |
| Layout and visibility | [Synthetic layout gate](tft-vnext-train/layout-gate/README.md) · [Real HUD localizer](tft-public-footage/hud-localizer/README.md) | Synthetic models, historical HUD crop adaptation, unsupported-layout abstention |
| OCR | [Sequence models](tft-vnext-train/sequence-ocr/README.md) · [Pretrained registry](tft-vnext-train/pretrained-ocr/README.md) · [Real-still adaptation](tft-public-footage/training/README-public.md) | Synthetic checkpoints, pinned third-party OCR options, private real-still fine-tuning |
| Unit and item perception | [Entity localization](tft-vnext-train/entity-localization/README.md) · [Identity research](tft-public-footage/rf100-real-training/identity-adaptation/PUBLIC-README.md) · [Items](tft-intelligence/workstreams/items/README.md) | Class-agnostic marker/body candidates, experimental identity and item vocabularies |
| Temporal reasoning | [Temporal filter](tft-vnext-train/temporal-filter/README.md) · [Gap-aware v2](tft-vnext-train/temporal-gap-v2/README.md) · [Review bridge](tft-vnext-train/temporal-filter/integration/README.md) | Procedural sequence benchmarks, gap-aware abstention; no claims during missing OCR or masks |
| Dataset program | [Data plan](tft-vision-next/data-program/README.md) · [Static reference work](tft-vision-next/text-stockpile/README.md) | Permission-cleared acquisition design, metadata and patch-aware catalog tooling |
| Systems and quality | [Integration QA](tft-public-footage/integration-qa/code/README.md) · [Benchmark harness](tft-vnext-train/benchmark/README.md) · [Systems plan](tft-vision-next/systems/README.md) | Offline candidate runner, grant/source verification, reproducible experiments and capacity modeling |

For broader architecture, see [Vision vNext](tft-vision-next/README.md). For individual module requirements, follow the linked readmes rather than installing every research dependency into one environment.

## Public reproducibility and data boundaries

The public repository contains original source, conceptual schemas, tests, synthetic models, pinned checkpoint manifests, research documentation, and aggregate experiment results. It does **not** distribute actual footage, private source-level labels/predictions, private real-derived weights, or third-party OCR weight binaries.

- Synthetic models are included or reproducible from documented generators, model manifests and fixed seeds.
- PP-OCR models are fetched separately only when authorized, from the pinned [model registry](tft-vnext-train/pretrained-ocr/model-manifest.json); verify their SHA-256 and notices. Never load untrusted serialized models.
- Some private benchmark commands require independently permitted assets and cannot reproduce results using the public checkout alone.
- The original 114-test Atlas verification describes the private release. The public subset omits private or licensed inputs; it is not a CI status badge or claim that every historical test runs without them.

See [PUBLIC_RELEASE.md](PUBLIC_RELEASE.md) for the release inventory and [checkpoint details](CHECKPOINTS.json).

## Where the research goes next

The current target is at least 95% correct readable HUD fields, counting abstentions as misses, and at most 100 ms warmed full-frame CPU HUD inference on independently held-out representative real material before a locked 1,000-screenshot benchmark. The priority is improving coverage and reliability on independently authorized, native-resolution gameplay from different matches, creators and patches; evaluating hidden or unreadable scenes; and scaling provenance-preserving batch extraction without compromising accuracy.

[Read the research roadmap](docs/ROADMAP.md) or [follow the current experiment ledger](tft-progress/EXPERIMENT_LEDGER.md).

---

Independent research project. Teamfight Tactics and Riot Games are third-party marks; tftLeopard is not endorsed by Riot Games. No blanket license over third-party media, game assets, fonts, provider data or derivative weights is implied by public source availability.
