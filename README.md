<p align="center">
  <img src="art/tft-leopard.webp" width="100%" alt="tftLeopard · A snow leopard studies a glowing hex board beneath the aurora">
  <picture>
    <source media="(max-width: 600px)" srcset="art/languages-mobile.svg">
    <img src="art/languages.svg" width="100%" alt="Source by bytes · Python 98.0% · HTML 1.0% · JavaScript 0.6% · SQL, C and CSS 0.4%">
  </picture>
</p>

<p align="center">
  <strong>Trace a Teamfight Tactics replay back to the frame.</strong><br>
  Read the HUD, inspect champion candidates and query the evidence behind each observation.
</p>

<p align="center">
  <a href="https://github.com/hellohello143/tftLeopard/actions/workflows/public-checks.yml"><img alt="Public checks" src="https://github.com/hellohello143/tftLeopard/actions/workflows/public-checks.yml/badge.svg?branch=main"></a>
  <a href="requirements-public.txt"><img alt="Python 3.12 demos" src="https://img.shields.io/badge/Python-3.12-29628b?style=flat-square&amp;logo=python&amp;logoColor=white"></a>
  <a href="tft-intelligence/workstreams/vision/README.md"><img alt="FFmpeg and Tesseract" src="https://img.shields.io/badge/FFmpeg-Tesseract-17756c?style=flat-square&amp;logo=ffmpeg&amp;logoColor=white"></a>
  <a href="tft-intelligence/workstreams/schema/README.md"><img alt="SQLite evidence store" src="https://img.shields.io/badge/SQLite-Evidence-226183?style=flat-square&amp;logo=sqlite&amp;logoColor=white"></a>
</p>

<p align="center">
  <a href="#quickstart"><strong>Quickstart</strong></a> &nbsp;·&nbsp;
  <a href="#gameplay-results">Gameplay results</a> &nbsp;·&nbsp;
  <a href="#replay-lab">Replay lab</a> &nbsp;·&nbsp;
  <a href="#architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

**tftLeopard** is an offline computer vision project for completed matches. Its readers can attach a timestamp, crop coordinates and a source hash to a prediction. When the evidence is ambiguous, the timeline preserves the gap. That distinction matters when a hidden gold counter could otherwise look like a purchase.

## Quickstart

**One name, two forms.** Run this Set 19 example with Git and Python 3.10 or later. The catalog ships with the repository, so you can start without a GPU, a recording or an API key.

```sh
git clone https://github.com/hellohello143/tftLeopard.git
cd tftLeopard
python tft-vnext-train/current-set19-identity/candidate_evidence.py tft-vnext-train/current-set19-identity/example-akali.json
```

The [example panel](tft-vnext-train/current-set19-identity/example-akali.json) reads **Akali**. K/DA and True Damage both match. The reader keeps both candidates and leaves the final identity open.

```json
{
  "canonical_id": null,
  "identity_status": "observed_name_variant_ambiguous",
  "candidate_pool_size": 2,
  "trusted_visual_identity": false
}
```

Try changing the printed name to `Ahri` in a copy of the input. The unique match resolves to `DA_19_Ahri`. Change `patch_verified` to `false` and the ID returns to `null`. [See the evidence rules →](tft-vnext-train/current-set19-identity/EVIDENCE-REFERENCE-README.md)

## Gameplay results

**Can the same reader follow two different creators?** We sampled 89 moments from two Set 19 recordings during YouTube playback. The experiment used fixed screen regions for stage, level and gold. Each bar counts exact matches among readable fields, including withheld readings in the denominator.

[![Send TFT 131 of 145 correct. Shurkou 44 of 72 correct. All 24 stage readings on the second recording were withheld.](art/hud-playback.svg)](docs/PLAYBACK.md)

The mixed profile improved the first recording from **125 to 131** correct fields. It slipped from **48 to 44** on the second. The stage reader withheld every stage on that recording, even though level and gold were usually legible. The new filter for pale digits remains opt-in.

These are short, correlated samples. The first recording informed calibration. The second contained only two distinct visible combinations. Full-match recognition and performance on unseen layouts remain open problems.

[Playback methods and timestamps](docs/PLAYBACK.md) · [Benchmark protocol](docs/BENCHMARKS.md) · [Experiment ledger](tft-progress/EXPERIMENT_LEDGER.md)

<details>
<summary><strong>Shop cards, stage OCR and board units</strong></summary>

![Separate diagnostic sets with 21 of 26 shop cards, 2 of 9 stage readings and 0 of 7 board identities accepted correctly](art/set19-diagnostics.svg)

| Task | Result | Test conditions |
| --- | --- | --- |
| [Shop names](tft-vnext-train/current-set19-identity/DENSE-RESEARCH-REPORT.md) | 21/26 accepted correctly | All 26 ranked first on manually selected, legible crops. Five were withheld. |
| [Automatic stage OCR](tft-vnext-train/modern-hud-qa/public/README.md) | 2/9 correct | Seven withheld at 720p. Zero false accepts on 18 hidden fields. Warm p95 was 158.8 ms. |
| [Board identities](tft-vnext-train/current-set19-identity/DENSE-RESEARCH-REPORT.md) | 0/7 accepted | The matcher withheld all seven previously seen staged gameplay crops despite ranking 266/309 rendered poses correctly. |
| [Body localization](tft-vnext-train/entity-localization/modern-qa/public/README.md) | 8/46 boxes matched | Six partially labeled 720p stills with an overlap threshold of 0.5 IoU. |

These studies use different recordings, readers and levels of manual assistance. Combining them into one accuracy figure would hide those differences.

</details>

<details>
<summary><strong>What qualifies for the 1,000-screenshot benchmark?</strong></summary>

The current results fall short. The target is at least **95% exact matches** on readable HUD fields, zero false accepts on hidden fields and a warm full-frame HUD p95 of **100 ms or less**. Evaluation requires frozen labels and models, representative layouts and patches, and a holdout separated from development by match, creator and related source media.

```sh
python tft-progress/evaluate_gate.py tft-progress/PRELIMINARY-GATE.json
```

Add `--require-qualified` to return a failing exit code when the report falls short. The checker evaluates supplied evidence. It cannot independently establish provenance.

[Source audit](tft-vnext-train/modern-global-acquisition/source-provenance-audit-2026-12-30.json) · [Source groups](tft-vnext-train/modern-global-acquisition/cross-cohort-source-audit-2026-12-30.json) · [Consent and intake](tft-vnext-train/modern-global-acquisition/SOURCE-CONSENT-INTAKE.md)

</details>

## Replay lab

The following experiments use generated inputs. Start at the repository root with **Python 3.12**. On Windows PowerShell, activate the environment with `./.venv/Scripts/Activate.ps1`.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-public.txt
python tft-vnext-train/runtime-demo/ocr_runtime.py demo
```

The demo checks the bundled [model hashes](CHECKPOINTS.json), then reads four generated crops. With the pinned environment it accepts stage `3-2` and gold `10`. It withholds level `7` and gold `0`. **A missing reading stays distinct from a visible zero.**

### Follow a counter through a scene change

On Debian or Ubuntu, install the replay tools and run the silent clip through the complete extraction and database path.

```sh
sudo apt-get install -y ffmpeg tesseract-ocr tesseract-ocr-eng fonts-dejavu-core
python tft-intelligence/workstreams/vision/replay_demo.py --out demo-run
python tft-intelligence/workstreams/schema/tftdb.py verify demo-run/results/release.sqlite
```

| Elapsed time | Counter | Shape |
| --- | --- | --- |
| 0 and 120 ms | 42 | Triangle |
| 400 and 600 ms | Unknown view | Unknown view |
| **760 ms** | **Covered** | **Square** |
| 1,160 and 1,360 ms | 57 | Square |

At 760 ms the shape is still visible. The reader records the square while withholding the covered counter. Inspect all seven samples in `demo-run/results/observations.jsonl` and follow the evidence into the verified SQLite database.

<details>
<summary><strong>Shift the crop by four pixels</strong></summary>

```sh
python tft-intelligence/workstreams/vision/calibration_demo.py --out calibration-run
```

At a 0.99 similarity threshold the shifted, fixed crop misses all five visible icons. A five-pixel search recovers all five shapes and exact boxes. The same demo projects 28 board cells and leaves their contents unknown.

[Calibrate a recording](tft-intelligence/workstreams/vision/README.md#calibrate-a-board-items-and-hud-text) · [Score a reviewed replay](tft-intelligence/workstreams/vision/README.md#score-a-reviewed-replay)

</details>

## Architecture

| Module | Question it answers | Entry point |
| --- | --- | --- |
| **Decode** | Which frame and screen region produced this observation? | [Vision workbench](tft-intelligence/workstreams/vision/README.md) |
| **Read** | Is the HUD visible, and do the readers agree? | [OCR runtime](tft-vnext-train/runtime-demo/README.md) · [Inference](tft-public-footage/integration-qa/code/README.md) |
| **Identify** | Which champion forms are consistent with the evidence? | [Set 19 catalog](tft-vnext-train/current-set19-identity/PUBLIC-README.md) |
| **Track** | Does a cut, missing reading or viewpoint change break the sequence? | [Temporal sampling](tft-vnext-train/temporal-roi-v6/README.md) |
| **Review** | What supports an item change or a recorded state? | [Items](tft-intelligence/workstreams/items/README.md) · [Query schema](tft-intelligence/workstreams/schema/README.md) |

[Atlas data model](tft-intelligence/README.md) · [Dataset plan](tft-vision-next/data-program/README.md) · [OCR guide](docs/START-HERE.md)

## Run the checks

```sh
python scripts/check_public.py --core    # Standard library only
python scripts/check_public.py           # Add vision and OCR
python scripts/check_public.py --video   # Include the replay tools used in CI
```

The core suite replays **1,057 synthetic identity cases** against the published results. Video checks also cover source permissions, extraction, masking and the handoff to the temporal filter.

For a fix, include a small reproducible case. For a model change, report correct, wrong and withheld counts, the split and the timing scope. Keep private screenshots and per-source labels out of pull requests. The [public release](PUBLIC_RELEASE.md) excludes private recordings, real-data weights and third-party OCR binaries.

---

<sub>Language breakdown by tracked source bytes across Python, HTML, JavaScript (including CJS), SQL, C and CSS. The final three are grouped as Other.</sub>

<sub>Independent research project. Teamfight Tactics and Riot Games are trademarks of Riot Games. Riot Games does not endorse tftLeopard.</sub>
