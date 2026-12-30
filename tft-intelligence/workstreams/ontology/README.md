# TFT state and action ontology · v1.0.0

This is an **annotation specification**, not 359 recorded game observations and not 359 functioning detectors. The 21 semantic domains include 11 intentionally unobservable fields. Use this to plan annotation, build adapters, audit extraction coverage, and teach agents which questions the dataset can answer. `fixtures.jsonl` contains **only invented examples** for software regression tests. There is no real footage in this workstream.

## Quick use

```bash
python ontology.py stats
python ontology.py find "interest" --domain economy
python ontology.py find "" --role forbidden
python ontology.py validate fixtures.jsonl
python ontology.py history fixtures.jsonl --segment fixture-segment-a --pov slot-1 --cutoff-ms 2250 --include-synthetic
python -B -m unittest -v test_ontology
```

The fourth command returns eight structurally valid fixture records. The fifth returns only `g1` and `s1`. The counter showing 18 gold at 2200 ms is intentionally unknown until 2300 ms; the target action at 2100 ms, the second player's gold, and the terminal placement are not inputs. Without the explicit synthetic switch, this file produces no eligible records.

## Files

* **fields.json**: stable field IDs, type, grain, default evidence method, role, scope, definitions and source IDs. A domain is a namespace, not a rectangular row with every field populated.
* **contract.json**: scalar encodings, null vocabulary, status, patch compatibility notes and linked original sources (R01–R11). A linked source supports a game concept or historical scope, not a vendor promise to expose our proposed fields.
* **patch_cases.json**: seven mutually scoped tests for patch/queue drift. These are documented context, not footage-derived action instances.
* **agent_tasks.json**: eight machine-readable question patterns with required field IDs, temporal/POV guards, hindsight labels and an explicit abstention/output contract. These are query plans, not scored demonstrations.
* **ontology.py**: offline catalog lookup, evidence-row validation, and a conservative single-segment as-of history query. The JSONL example is an optional standalone envelope, **not** a required replacement for the project's canonical schema. Map fields explicitly into the release's core API. Handheld or evolving schemas should retain raw ID + vocabulary release on unresolved values.
* **test_ontology.py**, **fixtures.jsonl**: positive and counterexample tests; no trained classifiers or fabricated evaluation scores.

## How an agent should read a VOD

Think in **intervals and entities**, not screenshots and player IDs. An owned unit instance is not a champion archetype. A second one-star copy of the same champion on your bench has its own track. When three copies appear to merge across a camera cut, the destination's two stars may be observed; which parents merged is unknown. A postfight summary can corroborate an end state but cannot tell when the owner purchased, moved or upgraded that unit. Similarly, a two-gold drop could be a reroll, purchase, or simultaneous income/expenditure. Report the net delta; name the action only with temporally discriminating evidence.

1. Partition a VOD into match episodes, POVs and contiguous source-clock segments; preserve PTS and timebase, relative screen coordinates and layout version. An editor's replay may show an earlier fight at a newer media timestamp. Do not assign one game ID per video or align different POVs by upload time. Treat mixed broadcast feeds as different information sets.
2. Resolve rules from trusted build, queue and patch evidence. Record exact **public patch namespace**, set, region, variant, build, micropatch and content-bundle digest separately. If multiple rulesets fit, mark the mapping uncertain and abstain on rules that differ. Record match region only if needed; do not infer it from language.
3. Emit facts at their native grain. A board cell read at 10:00 is not the whole board at 10:00. For a partial unit row, distinguish confirmed empty, definitely present but unreadable, and offscreen. Enumerate canonical numeric IDs only with positive evidence. Never convert a blank panel or unreturned API property to zero, false or [].
4. Bracket action timing with last contrary/first supporting evidence. Mark attempt, confirmed result, automatic movement, and unknown cause separately. A cursor motion may be an attempt; without visible completion it need not have succeeded. Showing an offered augment is not choosing it. Pin item **instance** identity and acquisition/equip/craft/removal lifecycles separately from static recipes.
5. Keep `at_ms` (claimed event/state time), `evidence_until_ms` (last supporting evidence) and `available_ms` (earliest time known) distinct. A hand label requiring future frames is not available before those frames. Store UTC separately for postmatch sources. All relative times here are within one segment, not comparable across POVs. For true trainer inputs filter on **decision cutoff, POV, source visibility, permitted role and transitive dependencies**, not just event start. Exclude target/postmatch sources from feature tables. A later adjudication can correct a historical claim but must not retroactively make it observable.
6. The `history` command emits **historic observations**, not guaranteed present state. Qualify each with observation age and expire on camera cuts/occlusion. To build a current-state vector at time t, require a supported validity interval at t and explicit visibility rules. Critical comparisons include empty vs invisible slots, nominal vs actual gold paid, offer vs selection, and summon/temporary form vs purchased board unit.
7. Use map geometry declared by mode. For a standard board, one consistent convention is row 0 closest to that board owner's back line and column 0 at owner-left looking toward the center; keep renderer-to-board transformation, row parity, side and geometry ID. Never mirror pixels into a made-up opponent cell when orientation is unknown.
8. Manually adjudicate identity/confusion classes across overlays, scale, languages, frame rates, UI themes and duplicate copies. When confidence is uncalibrated omit it; classify observable coverage by domain/layout and calibrate on independent completed matches. Split by match, creator/recording source and patch, merging reuploads/multi-POV before splitting. Measure rare-class detection and abstention against human labels rather than declaring ceilings from synthetic fixtures.
9. Keep private overlays outside the extraction mask. Operate **postgame only** and never infer private communications, RNG seeds, hidden pool contents or censored remote shops. Completeness of the negative catalog is more valuable than false precision. Recheck terms and authorization before any public dataset release, especially augment-linked outcomes and rehosted media; Riot explicitly restricts Legend/Legend-based augment win rates and dynamic in-game coaching [R01].

## Why version pinning matters now

Riot's [TFT Developer Portal](https://developer.riotgames.com/docs/tft) documents partial historical match payloads, champions gaining character IDs in data version 2, and a material Data Dragon schema change at 19.1, including removal of sprite metadata, revised identifiers, individual champion icons and live-set-only releases. These are **different version axes**. [Cyber City 14.1](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-14-1-notes-2025/) contains schedule/shop exceptions; [16.6](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-16-6/) changes unlock requirements during one set; [19.2](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/) changes Double Up and fixes an interaction between a locked shop and a guaranteed unlock. Tests should cover those distinctions, not memorize unversioned costs or timestamps.

The catalog is extensible. For a new mechanic add a namespaced payload with keyed units/thresholds, first known release and confirmed expiry, then register a new typed field only after independently repeatable observations justify it. Never fill legacy fields with non-equivalent data just to preserve coverage.

## Deliberate limits

The validator checks types, known source methods, time direction, missing-vs-zero, cycles, single-segment lineage, postmatch provenance and forbidden labels. It does not certify legal permission, ROI correctness, detector accuracy, presence of an actual frame, field-specific enum membership, exhaustive match coverage or camera synchronization. Verify source bytes/resolution/permissions in the release integrator. To add multicamera or external alignment implement a reviewed clock-map/evidence bridge; the standalone filter deliberately excludes it instead of guessing. Raw API account identifiers, full media and restricted text/assets are not included here.
