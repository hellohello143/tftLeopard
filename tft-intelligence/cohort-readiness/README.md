# Prospective cohort readiness: fixed roles and joint source coverage

The broader data-program plan defines uncollected marginal game quotas; the paired HUD audit handles scored-frame dependence, and body triage schedules review work on admitted sources. This additive planner instead lints the **future acquisition manifest before consuming footage**, using caller-declared source metadata to answer whether fixed independent-group reserves and joint locale/build/scene targets are plausible. It does not select frames, score a model, schedule annotation, allocate or change splits, run a benchmark, or establish that a source is legally approved or that grouping metadata is accurate.

## Request

Python 3.9+, standard library. Run `python cohort.py < /local/prospective_manifest.json`.

Top-level exact keys:
- `schema_version:1`, `purpose:"prospective_cohort_readiness"`, `dataset_class` (real or synthetic, never mixed for target counts).
- `allowed_platforms`: unique explicit subset of windows_desktop, macos_desktop, ios, android. The curated channel is global_live only; CN/PBE or unknown channel records cannot satisfy targets.
- `min_role_components`: exact nonnegative requested dependence-component reserve for each fixed role `train`, `dev`, `sealed_iid`, `sealed_forward`. These match data-program role terms; do not silently translate other partition labels.
- `joint_targets`: explicit role, locale (exact language-region token such as ja_JP), set_id, exact declared game_build, scene and positive min_components. Up to 128 nonduplicated targets. Available scenes: planning_hud, board_visible, bench_visible, shop_visible, items_visible, combat, postfight, results_screen, overlay_or_occluded, non_game. The latter two can be predeclared negative/control strata but are not assumed to contain gameplay.
- `sources`: up to 5,000 caller-supplied **metadata records only**. No actual raw source, paths, locator, annotation truth, prediction, private identities or rights-file content. Each exact record has:
  - asset_sha256; role; dataset_class; platform (or null); channel (global_live, cn, pbe, unknown); locale (exact or null); set_id (exact token or null); game_build (exact numeric version token or null); scenes (distinct curated tokens).
  - match_group, creator_group, video_group, duplicate_family: opaque, source-local reviewed grouping tokens or explicit null. Placeholder guesses are not accepted.
  - literal boolean declarations: local_analysis_declared, training_declared, evaluation_declared, group_review_declared, patch_binding_review_declared, locale_review_declared, scene_review_declared.

The local metadata caller must separately verify permission, group ancestry, exact patch and locale, and independent scene review against actual authorized assets. The declaration flags do not perform that work. Explicit role assignment and joint targets should be committed before prediction or looking at results. No request accepts video/image paths or invokes any source loader. Input JSON max 4 MB.

## Report semantics

Identical metadata entries for the same exact asset SHA are collapsed; contradictory metadata for the digest refuses the whole report. Namespaced match, creator, video and duplicate-family tokens connect sources transitively into conservative dependence components. Any such component crossing two fixed roles refuses the whole report, **even if one source is otherwise excluded**; it never repairs the split by silently moving or excluding an inconvenient group. A component containing unreviewed or null grouping tokens is not counted toward reserves. This is only known declared ancestry; undiscovered duplicates or unknown connections remain a limitation.

Source records of the wrong class/platform/channel, with missing role-appropriate permission declaration, unknown/unreviewed exact locale or build, unknown scenes, or reviewed no curated scene cannot count. Reasons are nonexclusive. No label is inferred from locale/patch, source metadata or absence. Even known declared forward-build overlap with another role refuses, including when scene metadata is missing; unreviewed build metadata cannot establish that a forward source is independently unseen.

Per-role reserves and requested joint strata report distinct **declared dependence components with eligible metadata**, not frames, unique games, actual independent groups, or verified field coverage. One component can contribute to multiple joint strata; do not add those counts as if independent. Exact locale, set, game build, scene and role must all match the joint target. Unrequested strata are counted only as a number, not used to fill deficits. `all_declared_role_and_joint_minima_met` is a metadata arithmetic result, not qualification, scheduling or permission to begin any large benchmark. No 1,000-game/screenshot benchmark is authorized or run by this tool. `independent_groups_actually_verified`, `rights_verified`, `benchmark_qualification_established` and `benchmark_run_authorized` always remain false.

The report emits aggregate counts and requested strata, never asset SHA or grouping identifiers. Locale/patch composition may still be sensitive; review local aggregates before public sharing. No source file or protected row is opened.

## Verification

Ten generated tests pass via `python -m unittest -v test_cohort`: exact duplicate vs conflict, namespaced/transitive leakage, unknown grouping exclusions, unknown/excluded strata, forward-build contamination, joint target counts versus files, explicit role reserves and no benchmark promotion, and invalid input refusal. `GENERATED-CHECK.json` is an entirely fictional international planning example: 11 input entries -> 10 distinct digests -> nine declared dependence components; six eligible metadata sources, four excluded, joint reserve still deficient. No real data, rights, independent groups, or actual benchmark evaluated.
