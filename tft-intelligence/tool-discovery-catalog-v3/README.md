# Opt-in local catalog discovery extension v3

This additive catalog-only extension links the unchanged v2 registry/checker
and AGENT_GUIDE by exact bytes. V1/v2 remain the default discovery surfaces.
This extension is **source-only metadata**: it never opens runtime databases,
private archived rows, gameplay evidence, media or weights, imports a model,
executes an argv template, proves an exact live TFT patch, or grants access.

Five precise tools are discoverable:

| Tool | Exact scope | What it returns |
|---|---|---|
| static-semantic-query | DataDragon 14.24.1/16.24.1 en_US, per available type | Typed exact static-definition coverage and explicit unresolved counts |
| trait-locale-parity | DataDragon 16.24.1 trait en_US/ko_KR | Unique exact source-bound bilingual static trait candidate |
| static-version-diff | Fixed 16.1.1..16.24.1 en_US, all three entity kinds | Aggregate adjacent archived ID/type coverage, not live roster changes |
| current-static-relationships | DataDragon 16.24.1 en_US champion/item | Publisher relationship unknown; separately scoped external candidate or count |
| recipe-index-opt-in | CommunityDragon 16.24 en_US item_recipe | Private archived exact multiset/mutator candidate or unknown/no archive candidate |

The version-range token in the diff row is discovery metadata, not an
accepted arbitrary query version; that tool runs its fixed full audit.
Relationship route scope is discovery metadata; actual JSON stdin uses
`scope: "DataDragon"`. Other tools' examples similarly preserve their own
actual CLI contracts. Unlisted Set 19, other versions/locales, no verified
publisher links, and unobservable gameplay cannot be resolved by this registry.

From repo root:
```sh
python -B tft-intelligence/tool-discovery-catalog-v3/discover.py
python -B tft-intelligence/tool-discovery-catalog-v3/discover.py --verify
python -B tft-intelligence/tool-discovery-catalog-v3/discover.py --verify --tool recipe-index-opt-in --route-json '{"scope":"external_static_recipe_candidate","provider":"CommunityDragon","version":"16.24","locale":"en_US","kind":"item_recipe","operation":"query"}'
```
Without a route, the extension returns only capability/coordinate metadata.
Only an **explicit exact matched route plus matching verified source pins**
can produce descriptive argv and typed stdin example. This supplies
placeholders for exact archived local IDs, authorized files, or independently
trusted runtime digests as needed. Do not run examples literally before
replacing placeholders and verifying permission. The extension chooses
aggregate coverage for semantic queries by default; the underlying tool's
authorized private row mode is not advertised as an automatic option.

The fixed registry is hash-validated, then the exact unchanged v2/guide file
pins are checked. With `--verify`, package manifest pins, full source-safe
allowlists and declared source dependencies are checked; the recipe index
also requires the graph audit packet. No claim of package publication is made
by this local check. Missing/changed pins withhold commands. Runtime data
scope, local inputs and results remain the called tool's responsibility;
discovery never authorizes them.

Seven tests pass: real source checks across all five tools, default
metadata-only, tailored examples, wrong scope/locale/version refusal,
stale/missing dependency withholding, immutable base/registry checks and no
private data path reading. They are discovery regressions only; no gameplay,
model accuracy or runtime benchmarks were rerun.
