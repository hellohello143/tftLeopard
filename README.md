<p align="center">
  <img src="art/tft-leopard.webp" width="100%" alt="tftLeopard — a snow leopard studying an icy hex board under the aurora">
</p>

<p align="center">
  <strong>Replay analysis for Teamfight Tactics</strong><br>
  Offline computer vision with a source frame behind every prediction.
</p>

<p align="center">
  <a href="#try-it">Start</a> ·
  <a href="#results">Results</a> ·
  <a href="#inside-the-pipeline">Pipeline</a> ·
  <a href="#run-the-checks">Tests</a> ·
  <a href="docs/ROADMAP.md">Roadmap</a>
</p>

**tftLeopard** extracts structured observations from completed games. Its experimental readers locate units and read the HUD. Each prediction can carry the frame hash, crop coordinates and a reason for withholding an uncertain result.

The public demos use generated examples. Reliable unit identification across a full match is still an open problem.

## Try it

### One name, two forms

This example needs only **Python 3.10+** and Git. It uses the bundled Set 19 catalog, so you can run it without a GPU, credentials or gameplay footage.

```sh
git clone https://github.com/hellohello143/tftLeopard.git
cd tftLeopard
cd tft-vnext-train/current-set19-identity
python candidate_evidence.py example-akali.json
cd ../..
```

The [example panel](tft-vnext-train/current-set19-identity/example-akali.json) reads **Akali**. Both K/DA and True Damage match. Here are the key fields from the output.

```json
{
  "canonical_id": null,
  "identity_status": "observed_name_variant_ambiguous",
  "candidate_pool_size": 2,
  "trusted_visual_identity": false
}
```

In a copy of the example, change the printed name to `Ahri`. A unique match resolves to `DA_19_Ahri`. Set `patch_verified` to `false` and the identity returns to `null`. The [evidence rules](tft-vnext-train/current-set19-identity/EVIDENCE-REFERENCE-README.md) explain what the caller must verify.

### Read four generated HUD crops

From the repository root, create a **Python 3.12** environment. The reader checks the bundled model files against their hashes before inference.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-public.txt
python tft-vnext-train/runtime-demo/ocr_runtime.py demo
```

On Windows PowerShell, use `.\.venv\Scripts\Activate.ps1` for the activation step.

| Generated text | Reader output | What happened |
| --- | --- | --- |
| Stage `3-2` | `"3-2"` | The stage reader accepted the sequence. |
| Level `7` | `null` | The reader could not decode a valid sequence. |
| Gold `10` | `10` | Both gold readers agreed. |
| Gold `0` | `null` | The readers did not both accept the same value. |

These are example outputs with the pinned dependencies. **Zero is a value.** A missing reading stays `null`, so it cannot create a false spending event in a timeline.

[OCR demo guide](docs/START-HERE.md) · [Checkpoint inventory](CHECKPOINTS.json) · [Authorized local inputs](tft-vnext-train/runtime-demo/README.md)

### Follow a replay from pixels to evidence

Watch what happens when a counter disappears. This [offline demo](tft-intelligence/workstreams/vision/README.md) generates a silent clip with uneven frame timing, reads the visible text and shapes, and saves the evidence behind each reading. Use the Python environment above on Ubuntu or Debian.

```sh
sudo apt-get install -y ffmpeg tesseract-ocr tesseract-ocr-eng fonts-dejavu-core
python tft-intelligence/workstreams/vision/replay_demo.py --out demo-run
python tft-intelligence/workstreams/schema/tftdb.py verify demo-run/results/release.sqlite
```

| Elapsed time | Counter | Shape |
| --- | --- | --- |
| 0 and 120 ms | 42 | Triangle |
| 400 and 600 ms | Unknown view | Unknown view |
| 760 ms | Covered | Square |
| 1,160 and 1,360 ms | 57 | Square |

At **760 ms** the shape is visible, but the counter stays unknown. You can inspect all seven samples in `demo-run/results/observations.jsonl`. Omit `--out demo-run` to print the timeline without keeping files.

### What if the crop is four pixels off?

```sh
python tft-intelligence/workstreams/vision/calibration_demo.py --out calibration-run
```

The demo deliberately shifts the expected icon position four pixels left. A fixed crop with a 0.99 similarity threshold withholds all five visible shapes. Searching within five pixels finds the correct shape and exact box in **5 of 5** samples. The demo also projects 28 board cells and leaves their contents unknown.

This checks alignment on a generated clip. For completed recordings, [configure board corners, item templates and HUD contrast](tft-intelligence/workstreams/vision/README.md#calibrate-a-board-items-and-hud-text) in a source-specific profile.

## Results

Reading a shop card is easier than recognizing the same unit on a crowded board. The chart counts a result only when the system returned the correct answer. Each row comes from a different small diagnostic sample.

![Shop cards 21 of 26 correct, 5 withheld. Stage OCR 2 of 9 correct, 7 withheld. Board units 0 of 7 accepted, all withheld.](art/set19-diagnostics.svg)

- **[Shop cards](tft-vnext-train/current-set19-identity/DENSE-RESEARCH-REPORT.md)** · On 26 manually reviewed, legible shop-name crops across three source groups (one patch-unknown, one official staged, one December guide), the correct champion ranked first 26 times; 21 were admitted and five withheld. This is a crop diagnostic, not automatic full-frame identification.
- **[Stage OCR](tft-vnext-train/modern-hud-qa/public/README.md)** · The automatic 720p reader returned two correct stages and withheld seven. It made zero false accepts on 18 hidden fields. Warm p95 latency was **158.8 ms**.
- **[Board units](tft-vnext-train/current-set19-identity/DENSE-RESEARCH-REPORT.md)** · The reference matcher ranked **266 of 309** rendered poses correctly on its first choice. On seven previously seen staged gameplay crops it withheld every identity.

<details>
<summary><strong>Why strong recognition on a crop can still fail on a frame</strong></summary>

A reader given a manually selected text crop has an easier job. The full system must first find the HUD, establish the viewpoint, decide which fields are visible and choose the right pixels.

| Experiment | Result | Scope |
| --- | --- | --- |
| [Reviewed text crops](tft-vnext-train/modern-hud-qa/public/README.md) | 18/18 exact | One staged source group, manual geometry |
| [Automatic shop HUD](tft-vnext-train/modern-hud-qa/public/README.md) | 2/7 exact, 5 withheld | Targeted v2 sample, 130.6 ms warm p95 |
| [Body localization](tft-vnext-train/entity-localization/modern-qa/public/README.md) | 8/46 boxes matched | Six 720p stills, incomplete labels, IoU ≥ 0.5 |
| [Historical HUD adaptation](tft-public-footage/training/PUBLIC-SAFE-aggregate-report.md) | 20/21 exact, 1 withheld | Seven older stills, no hidden-field test |

The samples differ in source, geometry and task. They cannot be pooled into a full-game accuracy percentage.

[Benchmark methodology](docs/BENCHMARKS.md) · [Experiment ledger](tft-progress/EXPERIMENT_LEDGER.md)

</details>

### When does the 1,000-screenshot benchmark start?

**The current results do not qualify.** The target is at least **95%** correct readable HUD fields, counting abstentions as misses, with warm full-frame HUD p95 at or below **100 ms**. The evaluation also requires hidden-field tests with zero false accepts, a frozen model and labels, representative layouts and patches, and verified separation by match and creator. Entire connected uploader/player/game/VOD/clip-parent and resolution-variant groups with prior development or tuning exposure are excluded from the qualifying holdout; unresolved ancestry remains diagnostic.

**Current acquisition audit:** 115 exact local preview JPEGs, 108 distinct visual scenes, seven true resolution upgrades, 105 normalized source asset IDs and 61 provisional creator groups. The collection includes one Android-only and one postgame result negative. It is not 108 independent matches: exact capture patch, timestamps, native game raster and rights for training or redistribution remain unverified. The most recent one-scene count correction is reclassification, not new acquisition. See the [provenance audit](tft-vnext-train/modern-global-acquisition/source-provenance-audit-2026-12-30.json), [source-group audit](tft-vnext-train/modern-global-acquisition/cross-cohort-source-audit-2026-12-30.json) and [consent-based source intake](tft-vnext-train/modern-global-acquisition/SOURCE-CONSENT-INTAKE.md).

Run the checker on an [earlier diagnostic report](tft-progress/PRELIMINARY-GATE.json) to see why it falls short.

```sh
python tft-progress/evaluate_gate.py tft-progress/PRELIMINARY-GATE.json
```

Add `--require-qualified` to exit with status 1 when the report falls short. The checker evaluates supplied evidence. It cannot verify the source history or launch collection.

## Inside the pipeline

| Step | What it preserves | Start here |
| --- | --- | --- |
| **1 · Decode** | Original timestamps, source hashes and reviewed image regions | [Video extraction](tft-intelligence/workstreams/vision/README.md) |
| **2 · Read** | Stage, level and gold candidates with visibility checks | [Offline inference](tft-public-footage/integration-qa/code/README.md) |
| **3 · Identify** | Body proposals, possible champion forms and conflicting names | [Set 19 catalog](tft-vnext-train/current-set19-identity/PUBLIC-README.md) |
| **4 · Track** | Observations across frames, including gaps and viewpoint changes | [Temporal experiments](tft-vnext-train/temporal-roi-v6/README.md) |
| **5 · Review** | Evidence behind each observation, item change and recorded state | [Items](tft-intelligence/workstreams/items/README.md) · [Query schema](tft-intelligence/workstreams/schema/README.md) |

These modules can be explored separately. The [Atlas guide](tft-intelligence/README.md) covers the data model, and the [dataset plan](tft-vision-next/data-program/README.md) describes how to build a reviewed match collection.

## Run the checks

```sh
# Standard library only
python scripts/check_public.py --core

# With requirements-public.txt installed
python scripts/check_public.py

# With the replay tools installed
python scripts/check_public.py --video
```

Core checks cover the schema, SQLite round-trips, label quality and benchmark rules. They replay **1,057 synthetic identity cases** against the published aggregate in a temporary directory. The default command adds OCR, body matching, temporal sampling and the four-crop demo. CI uses `--video` to also test extraction, grant revocation and the handoff to the temporal filter.

To contribute a fix, include a small reproducible case. For model changes, report correct, incorrect and withheld counts alongside the test split and timing scope. Keep private screenshots and per-source labels out of pull requests.

---

The [public release](PUBLIC_RELEASE.md) includes research code, synthetic checkpoints, catalogs and aggregate results. Private recordings, real-data weights and third-party OCR binaries are excluded. Use footage only within its authorized scope.

*Independent research project. Teamfight Tactics and Riot Games are trademarks of Riot Games. Riot Games does not endorse tftLeopard.*
