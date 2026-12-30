<div align="center">
  <img src="art/banner.svg" alt="tftLeopard: a little snow leopard investigating a grid of hexagons" width="100%" />
  <h1>tftLeopard</h1>
  <p><b>Evidence-first, offline Teamfight Tactics vision research.</b></p>
  <p>Capture. Parse. Verify. Learn. Keep the unknowns unknown.</p>
</div>

## What is this?

A modular, rights-aware research platform for turning **completed-game** TFT recordings into useful, agent-readable structured observations, and a reproducible experimental benchmark suite. The project focuses on detecting boards and UI, reading HUD fields, tracking temporal state and item transitions, building patch-aware entity dictionaries, and producing reviewable evidence with explicit uncertainty.

It is not a live-game overlay, an anti-cheat bypass, or a finished model capable of comprehensively recovering real-world TFT matches.

| Module | Purpose | Status |
|---|---|---|
| [Atlas foundation](tft-intelligence/README.md) | Acquisition, ontology, schema, items, vision, evaluation and query tools | Implemented research prototype; original test results documented |
| [Vision roadmap](tft-vision-next/README.md) | Architecture, technical research, dataset program and experiments | Research, evaluation plan and some implementations |
| [Layout gate](tft-vnext-train/layout-gate/README.md) | Learned synthetic HUD proposal/visibility models | Trained; dramatic synthetic gains but poor historical transfer |
| [Sequence OCR](tft-vnext-train/sequence-ocr/README.md) | Synthetic numeric and stage recognition | Trained experimental models; manually calibrated historical diagnostics |
| [Entity localization](tft-vnext-train/entity-localization/README.md) | Original synthetic object localization | Trained synthetic models; no production entity-recognition claim |
| [Temporal filter](tft-vnext-train/temporal-filter/README.md) | Evidence, event and abstention logic | Synthetic sequence benchmarks |
| [Data program](tft-vision-next/data-program/README.md) | Permission-cleared gold data, quotas, QA, storage and costs | Proposed acquisition plan; not enrolled games |
| [Pretrained OCR registry](tft-vnext-train/pretrained-ocr/model-manifest.json) | Source URLs and checksums of upstream OCR models | External model source references; locally fetched where permitted |

## Evidence snapshot

- Atlas v0.1.0: 114 tests passed during its private release verification. See foundational workstream documentation and the public release inventory for packaging differences.
- Layout experiments: 5,840 distinct procedural scenes, 3,800 synthetic training scenes. The regional model improved synthetic round/level/gold/shop accepted visibility on 500 fresh scenes, but historical transfer remained poor (1/32 manually readable proposals, all 4 unsupported withheld). **Not production-ready.**
- Historical reference collections were reviewed separately from new training. Public pointers and import tools do not convey permission to download, train on, or republish underlying footage or provider records.
- There is currently no independently verified, representative, native-resolution, current-patch set of fully annotated TFT video game timelines in this public release.

## Quick start

Python 3.10+; exact dependencies vary by module. The vision workstream additionally requires FFmpeg/FFprobe and Tesseract as documented. Review each module before installing dependencies or executing downloaded code.

```bash
git clone https://github.com/hellohello143/tftLeopard.git
cd tftLeopard
python -m venv .venv
source .venv/bin/activate
cd tft-vision-next/data-program
python -m unittest -v test_plan
cd ../../tft-vnext-train/layout-gate
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python train.py
python -m unittest -v test_gate
```

Examples needing omitted private or licensed input files are **not standalone** until you provide authorized inputs or regenerate the fixture using the documented generator. Model checkpoints that are not shipped can be recreated from code, fixed seeds, dependency/version manifests and requirements. Never load untrusted serialized model files.

## Project principles

* One immutable evidence lineage for every observation: recording → game segment → PTS/region → detector → confidence and review.
* Match, creator, patch and source-family disjoint testing. Never confuse random frames from one upload with independent games.
* Contradictory evidence, hidden state, unreadable text and unknown item instances stay unknown.
* Rights and permitted scopes are explicit. Creator-original silent recordings, authorized post-game data and appropriately scoped consent are the preferred acquisition route. No downloader for unauthorized VOD harvesting.
* No real-time opponent scouting, gameplay automation or assumptions about information outside the recorded POV.

See [PUBLIC_RELEASE.md](PUBLIC_RELEASE.md) for public packaging choices and omissions. TFT and Riot Games are third-party marks; this is an independent project, not endorsed by Riot Games.

### Published synthetic model checkpoints

See [CHECKPOINTS.json](CHECKPOINTS.json): nine numeric NPZ models and two synthetic layout checkpoints. Reconstruct the split base layout file with python tft-vnext-train/layout-gate/reassemble_layout.py. These weights were produced by offline training on procedural scenes/glyphs, not real-game training. PP-OCR weights are independently fetched from the pinned upstream model registry and are not shipped here.
