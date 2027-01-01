# TFT Atlas — Replay intelligence / Dataset v0.1

**Release type:** executable offline research and data-engineering foundation, with genuinely sourced reference annotations and historical terminal results. **Not a trained gameplay model, not a full real-VOD timeline corpus.** Built 2026-12-30.

Goal: convert complete, authorized Teamfight Tactics recordings into an auditable event stream and point-in-time game-state dataset agents can interrogate, learn from and evaluate against. Champion recognition alone is not the goal: capture placement, positioning, shops, bench, resources, items/components/recipes, offers, augment choices, combat, swaps, transitions, uncertain or unavailable information and patch-specific systems.

## Release inventory

| Layer | Verified count | Meaning |
|---|---:|---|
| Game-state ontology | 359 fields / 21 domains | Contract, not observed data |
| Item ontology | 32 event types | Life-cycle and evidence rules |
| Riot item snapshot rows | 510 | Two pinned Data Dragon versions |
| Community item snapshot rows | 2,548 | Version/mutator-scoped candidates; not distinct live items |
| Recipe rows | 337 | Historical/source composition, not observed combine events |
| Other Riot reference entities | 1,243 | Champions, traits, augments, queues, encounters, unlockables, stage/round definitions; two pinned eras |
| RF100 | 1,581 image references, 3,038 actual annotations, 59 classes | External object-detection label text, no pixels |
| Legacy terminal corpus | 617 deduplicated match groups, 4,858 anonymized participant rows, 40,751 trait values | Historical API-derived source, no VOD linkage; 603 groups have eight unique valid placements |
| OmniGame-Bench | 50 annotated source-video locators, 34.395 reported hours, 500 question references, 1,164 evidence locators | External held-out metadata, 34 parent video families; one additional hash-only archive reference |
| Footage-to-SQL path | 7 source-PTS frames → 15 observation facts | Synthetic local clip only; 9 candidates, 1 not visible, 5 unknown detector states |
| Real, independently reviewed timelines from this project | **0** | Need cleared full match footage and annotation |

The counts below and throughout this document describe the full reference release. The public source checkout does not include the catalog/reference SQLite files or all source-derived JSONL inputs.

Counts describe separate data grains and may overlap across versions; **do not add them up as games or labels**. No actual current game VOD bytes, pixel assets from external visual corpora, player names, account tokens or API keys ship. Code and generated tests use synthetic data. Underlying reference sets carry distinct source terms. For public distribution review Riot product approval, source rights, privacy and retention.

## Public quickstart (no keys needed)

For offline schema discovery, the [public definition catalog](public-definition-catalog-v1/README.md) searches 359 fields and 32 item-event definitions directly from this source checkout. It is a partial lexical dictionary, not match observations or the full reference catalog.

```sh
python -B tft-intelligence/public-definition-catalog-v1/search.py search reforge --corpus item_event
```

Run from this directory with Python 3.12 (tested). Build the included synthetic fixture into a new local SQLite file before querying it:

```sh
python workstreams/schema/tftdb.py build workstreams/schema/example/release.json demo.sqlite
python workstreams/schema/tftdb.py state demo.sqlite --game game-A --pov pA --at 100
python workstreams/schema/tftdb.py evidence demo.sqlite event evt-equip
python ../scripts/check_public.py --core
```

Use a new output filename if `demo.sqlite` already exists. These are synthetic evidence and software checks, not footage analysis or accuracy tests. FFmpeg / FFprobe and Tesseract plus the vision README's image dependencies are needed for extraction; optional Playwright/Chromium for UI tests, PyArrow only for external eval regeneration.

## Optional complete local reference release

With separately available, authorized local databases from the complete reference release, use explicit paths:

```sh
python agent_catalog.py --db /path/to/catalog.sqlite --limit 5 search "gold" --corpus field
python reference/query_reference.py --db /path/to/reference.sqlite stats
python reference/query_reference.py --db /path/to/reference.sqlite --limit 5 detections --class-name Akali --split test
python reference/query_reference.py --db /path/to/reference.sqlite --limit 5 terminal-traits
```

The public checkout cannot rebuild these full databases by itself. See [reference provenance and usage boundaries](reference/README.md) before regenerating source-derived inputs. The legacy `verify_release.py` expects the complete local release at its original paths; use the public checker above on a source-only checkout.

Open `workstreams/quality/reviewer.html` in a local browser for the annotation desk. Open `workstreams/vision/checks/fixture-review.html` for a pre-generated fixture evidence review, where provided. Both work offline, no backend.

## Architecture

1. **Acquire**: candidate discovery through public metadata or authorized provider interfaces; ingest user-owned or explicitly cleared completed media via batch manifests, scoped rights, technical probe, hash, canonical source/match groups and revocation.
2. **Decode + segment**: preserve real presentation timestamps, not average FPS; calibrate content rectangle and device/language/UI family; split discontinuities, pauses, observer switches and replay inserts. Record evidence coordinates in source pixel/normalized space with ROI fingerprints.
3. **Perception**: OCR HUD; icon/template candidates, learned detection/classification for unit/item/shop/board, view masks and tracking. No hidden value fabrication. The current implementation is sparse OCR and fixture template candidates, not a production learned detector.
4. **Normalize**: versioned patch/locale/queue/ID catalog, 18-data-table normalized release, exact source pointers, identity and state/transition validity intervals, explicit epistemic status, alternatives, provenance, item instance identity and patch-specific mechanics. Raw claims distinct from human or consensus review. The CLI gates rights, source/patch mapping, cutoff and POV.
5. **Adjudicate**: use the offline review UI, double-label difficult clips, retain disagreements, build private grouped holdouts; evaluate OCR, detection, event timing, abstention and confidence separately.
6. **Serve**: immutable SQLite/JSONL, indexed cross-era static catalog, external historical reference DB, agent schema/reads with cutoff enforcement. Convert validated shards to Arrow/Parquet later; no giant monolithic JSON.
7. **Learn**: build perception first; compare field-level baselines on reviewed gold; train temporal state reconstruction next; only then supervised behavior analysis using player-visible inputs. The current pipeline emits retrospective observations; no live game integration or competitive guidance.

### File map

- `agent_catalog.py`, `catalog.sqlite`: lexical retrieval across field ontology, item defs/recipes, patch changes, static entities and external locator records. CLI outputs JSONL with original key, scope, source path, record.
- `reference/`: real source-derived historical corpora, checksum-pinned importers, `reference.sqlite` and safe read-only query utility.
- `workstreams/ontology/`: field catalog, enums, source/visibility contracts and tests.
- `workstreams/items/`: item lifecycle, typed point-in-time evidence and static provider references. Separate mechanics across patch generations.
- `workstreams/acquisition/`: source catalog; grant-gated local registry, authorized discovery, external held-out metadata and scoring.
- `workstreams/vision/`: FFmpeg PTS extraction, ROI calibration, OCR/icon candidates, review, bridge and grant-gated pipeline.
- `workstreams/schema/`: normalized schema, proof validation, offline Query API, synthetic example, Match-V1 terminal adapter.
- `workstreams/quality/`: human review UI, annotation and QA protocols, scoring, uncertainty and leakage tests.
- `AGENT_GUIDE.md`: machine-facing operational instructions; `NEXT_PHASE.md`: production-scale continuation spec.

### Sources

[Riot TFT developer docs](https://developer.riotgames.com/docs/tft) and [developer policy](https://developer.riotgames.com/policies/general); [Data Dragon versions](https://ddragon.leagueoflegends.com/api/versions.json); [CommunityDragon](https://raw.communitydragon.org/); [RF100 source](https://universe.roboflow.com/roboflow-100/team-fight-tactics/dataset/1) / [mirror](https://huggingface.co/datasets/LibreYOLO/team-fight-tactics); [legacy CC0 project](https://github.com/WanleiZhang/TFT); [OmniGame-Bench](https://huggingface.co/datasets/ZhaokunYan/OmniGame-Bench). Source-specific revisions, transformations, licenses, exclusions and data-quality notes reside with each corpus. Code does not grant rights over third-party material.
