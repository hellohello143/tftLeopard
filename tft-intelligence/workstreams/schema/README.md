# TFT evidence store (format 1.0.0)

This is the **time-aware evidence layer**, not the separate image/reference corpus. It lets an offline agent ask *what could this player know at this time, how was it read, and what contradicts it?* It ships with one **synthetic**, two-perspective fixture, eight claims and one interval-censored item event. Those are software tests, not human-labelled footage or an accuracy benchmark. The store does not reconstruct buys, item combinations, combat or unseen player decisions from end boards.

## Run in two minutes

Requires Python **3.9+** with bundled SQLite and support for local hard links. No pip packages, API key, network, GPU or account needed. Run in this directory, or use an absolute path to the script. Commands return machine-readable JSON, except `export` which streams JSONL. Failures have a nonzero exit status. Never overwrite an existing release.

```sh
python tftdb.py build example/release.json demo.sqlite
python tftdb.py verify demo.sqlite
python tftdb.py verify-sources example/release.json --root example
python tftdb.py state demo.sqlite --game game-A --pov pA --at 100
python tftdb.py state demo.sqlite --game game-A --pov pA --at 150
python tftdb.py timeline demo.sqlite --game game-A --pov pA --at 200
python tftdb.py evidence demo.sqlite event evt-equip
python tftdb.py export demo.sqlite facts
python -m unittest -v test_tftdb.py
```

Choose a new output filename if `demo.sqlite` already exists.

At 100 ms the demo reports two **conflicting** gold readings, 1 and 10, with their separate claim IDs. At 150 ms shop data is **not visible**, not an empty shop. The inferred equip event appears at 200 ms and never earlier. The terminal placement label and the other player's private gold cannot be returned by the pA decision endpoint, even when querying after game end. `evidence` traces the item transition to 100 ms and 200 ms mock records. See `example/` for the source bytes.

## Build & exchange

```sh
python tftdb.py validate example/release.json
python tftdb.py build example/release.json NEW.sqlite
python tftdb.py inspect NEW.sqlite
python tftdb.py verify NEW.sqlite
python tftdb.py assign-splits release.json --salt cohort-v1 --out split-release.json
# Optional explicit out-of-distribution patch; use its exact patches.id:
python tftdb.py assign-splits release.json --salt cohort-v1 --holdout-patch PATCH_ID --out patch-holdout.json
```

- **release.schema.json**: generated JSON Schema (2020-12); normative shape, fields, scalar types, enums and nullability. **checks.py** implements mandatory relational, temporal and epistemic constraints JSON Schema alone cannot enforce.
- **schema.sql**: generated relational schema with 18 data tables, 1 metadata table, 10 explicit indexes, foreign keys and update/delete guards. Builder seals inserts **after** ingest; public CLI opens existing stores read-only. This is immutability by convention and checks, not a security boundary against the database owner.
- **contract.py** is the single-source field/DDL generator. **tftdb.py** implements build, verify, split, inspect, decision and evidence reads, terminal API import, source verification and JSONL export. **agent-tools.json** describes typed read operations and access scopes for tool-calling integrations.
- **Store fields exactly**, don't invent IDs/ranges from friendly display text. Use patch, queue, set and language context with catalogue keys. Raw unrecognized keys are preserved. IDs are scoped to their own tables. `entities.id` identifies an **instance**; `catalog_key` identifies a **kind**. Three identical items can be three instances. For evolving ownership, use item-location/holder claims and transfer events; a static owner must not silently replace dated claims.
- All `value` cells in a SQLite `facts` row use a JSON encoding; unknown cells are SQL `NULL`. Python API/JSON exports decode JSON correctly, including known empty lists and zeros. Run `inspect` for real vs synthetic game counts, evidence modes and partitions before consuming any release.

### What each table means

| Grain | Tables | Role |
|---|---|---|
| Immutable inputs and version | sources, patches, runs | Byte digest, use rights and note, source locator, synthetic/real tag; exact build/queue/locale; tool/config version. No implicit permission via a URL. |
| Match and split boundary | games, split_groups, equivalences | Canonical key, clocks; one partition per transitive group. Alternate POVs, mirrors and human-reviewed series/creator groupings stay together. |
| Identity and game timeline | participants, entities, rounds, segments | Anonymous per-game seats; player/unit/item/hex/etc instances; round windows; piecewise, positive-slope source time→game time including scale or trim. Model cuts/replays as separate segments, not one global frame number. |
| Observations with evidence | facts, evidence, fact_evidence | Bounded field value/status, POV and availability, observation method/confidence; exact source time and optional normalized xyxy box or one JSON pointer. Multiple sources can support the same claim. |
| Actions and event evidence | events, event_evidence, event_inputs | Interval-censored action, actor/target/item when known, POV, time first supportable, explicit inputs. Keep unobserved procurement or inferred equip separate from observed pixels. |
| Audit and alternatives | relations, lineage | Conflicts/corroboration/supersession retained, not overwritten; derived claims form an acyclic directed graph. Event-level ambiguous interpretations can be emitted as separate hypotheses and adjudicated in later releases; no built-in event adjudicator. |

### Time, uncertainty and unavailable data

Game clocks are nonnegative integer milliseconds using the documented `games.clock_definition`. Frame evidence uses **source** time. A source point may have the same start/end. Source segments are half-open: a point at a shared boundary belongs to the segment that starts there, not the one that ends there. A nonzero evidence span may end exactly at its segment end; a state is valid on **[start,end)**, an event happened within **[earliest,latest]**. When an aggregated terminal fact has no reliable clock, leave both bounds `null`, not 0. Do not use playback clock/nominal FPS as game time during cuts, pauses or speed changes. A split-screen/observer capture is not a player POV by default.

`available_ms` is when sufficient evidence was available **to the model of that player's information set**, not wall-clock annotation time. For decision claims the value must be explicit, supported by a confirmed player-view segment aligned to that POV; no supporting source span may extend past that time, and a derived input cannot be from a different POV, retrospective-only record or the future. For timeline queries the full event uncertainty interval must already have elapsed. Derived and inferred claims remain marked. A corrected offline annotation is eligible only if every required cue was already observable and the protocol forbids hindsight. Use retrospective access otherwise.

A bounded state lasts **only as long as supported**. One frame is a 1 ms assertion or documented frame-duration interval, not an until-next-observation hold by default. Reappearance after an occlusion may be a new instance. Missing rows mean **no assertion**; `unknown` = applicable but unresolved; `not_visible` = occluded/offscreen; `not_applicable` = field doesn't exist in this context; `redacted` = intentionally withheld; `ambiguous` = multiple unresolved readings (preserve alternatives separately). Unknown values require a note. `confidence:null` means uncalibrated or not scored; 0 is not a default. Only compare confidence over calibrated model/patch/field cohorts.

`state` returns all eligible active claims; `disagreement` detects distinct known values for the same entity and field. It does not turn the highest score into truth. It omits future end bounds, unrestricted evidence, future results, and other POVs. `evidence`, raw table export and full SQL are **research surfaces**: never expose them to a decision benchmark or an agent that must not see hindsight. Serve only whitelisted `state`/`timeline` queries per episode and enforce monotonically increasing cutoff and correct POV at the host. This local CLI is not a remote security sandbox.

### Offline Match-V1 normalization

When you already have a permitted local response, supply actual rights and scope. This command neither fetches matches nor asserts redistribution/training rights. Choose `--synthetic` for fixtures. Use `--out` to a new filename. Do **not** put names or credentials into the free-text rights note.

```sh
python tftdb.py import-match local_match_1.json local_match_2.json --rights permission --rights-note "Private analysis authorized; do not redistribute." --out terminal.json
python tftdb.py build terminal.json terminal.sqlite
python tftdb.py export terminal.sqlite facts
```

The importer emits terminal placement, level, raw last-round ID, available end-of-game economy, player damage/eliminations, unit stars/IDs, traits/tier counts, augments and item assignments **only when provided**. Missing lists stay unknown, observed empty lists remain empty, duplicate items remain separate. Numeric legacy item arrays and name arrays are retained separately and not blindly cross-walked. Instance creation uses name IDs if present, otherwise numeric IDs. No item-acquisition event, exact event timestamp, historical board state, inference about shop odds or causal action is reconstructed. Missing data versions are rejected; the conservative v1 path imports only historically reliable participant fields. Raw DTO extensions/new set mechanics need explicit mapping. Keys, PUUIDs, player names and actual match IDs are not exported; input digests are kept for local verification, and a stable **hash of the match ID is linkable**, not anonymization against someone with the original data. Seat index is input array ordinal, not visual seating or a stable player identity. Release fingerprint and receipts are not proof the source is truthful.

Optional sealed caller-attested receipt and explicit terminal source metadata: [Match-V1 receipt workflow](MATCH-V1-RECEIPT-REPORT.md). Use `--receipt` per local payload, `--require-receipts`, and `--terminal-metadata` for exact provider/routing scope assertions, payload binding, and wall-clock metadata kept separate from frame/game time. A seal is not provider authentication or a rights grant.

Sources: [Riot TFT documentation: historical Match-V1 variability and Data Dragon versioning](https://developer.riotgames.com/docs/tft); [Riot TFT Match-V1 API reference](https://developer.riotgames.com/apis#tft-match-v1). In particular, don't convert every patch's static IDs, stage hierarchy or image resolution using a single era's rules.

### Integrity, splits and scale

`verify` checks persisted DB integrity, foreign keys, full relational validation, and canonical release-payload digest. `verify-sources` separately reads **only** explicitly rooted local source paths, streaming their SHA-256; it does not download locators or consider a missing/remote object successfully verified. An entire release or source can be replaced together with its hash; compare a trusted external release digest for distribution.

All observations from the same match must share a split. Validator enforces common groups for declared equivalents, canonical match keys and reused exact source hashes (including multiple games in a single video). `assign-splits` deterministically assigns real unsplit groups using a hash-derived bucket (80/10/10 **target**, not guaranteed proportions); synthetic-containing groups remain unsplit. Explicit holdout patch sends the **whole group** to test. Splits are never silently reassigned. Review creator/series, near-duplicate clips and unrecognized alternate match IDs first, add equivalences and merge groups; exact hashes alone do **not** catch transcoding. Never report random-frame accuracy as held-out-game performance. If an asset is shared reference material rather than game evidence, keep it in the catalogue and not as a per-match source.

The CLI validates a single release in memory and intentionally does not train or host a service. Write bounded shards, not a single giant JSON for the full catalogue. Keep clock-aligned gameplay, static reference images, derivative candidates, official terminal reports and consensus human gold in distinct partitions. Per-shard validation is **not** proof of global deduplication; build a global canonical/near-duplicate manifest before releasing multiple shards. For large-scale model training, export JSONL as one row per table record, translate to typed columnar partitions externally, and verify row counts, source keys and release digests. Synthetic tests and successful schema validation tell you nothing about OCR accuracy or competitive performance.


### Using the agent adapter

`agent_query.py` is an executable JSON-in/JSON-out adapter, **not** an MCP daemon. Use `python agent_query.py --list` or the static `agent-tools.json` to discover four operations. The two decision operations accept only `at_ms`; they cannot choose database, opponent, arbitrary SQL, source locator or a later cutoff. Supply trusted host flags outside any agent-generated request:

```sh
printf '%s' '{"name":"state_at","arguments":{"at_ms":100}}' | python agent_query.py --db demo.sqlite --mode decision --game game-A --pov pA --cutoff 110
printf '%s' '{"name":"trace_evidence","arguments":{"kind":"event","id":"evt-equip"}}' | python agent_query.py --db demo.sqlite --mode research
python -m unittest -v test_tftdb.py test_agent.py
```

Validation receipts: `test-results.txt` (40 core checks) and `test-agent-results.txt` (7 tool-binding checks). The vision workstream separately exercises its candidate-only import into this contract. Neither group constitutes evaluation on real competitive footage.
