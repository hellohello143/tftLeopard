# Local agent capability discovery (v1)

A small, curated **non-executing** registry of 11 project tool surfaces. This complements the Atlas ontology/catalog and its existing `agent-tools.json` temporal query contract; neither is replaced. A coding or research agent can locate the appropriate workflow without guessing from a large repository, invoking predictions, exposing private evidence, or promoting an experiment to a default.

From repo root (Python 3.9+, standard library only):
```sh
python tft-intelligence/tool-discovery/discover.py
python tft-intelligence/tool-discovery/discover.py --task query_terminal --verify
python tft-intelligence/tool-discovery/discover.py --id body-editor --verify
python tft-intelligence/tool-discovery/discover.py --task evaluate_hud --include-rejected --verify
```
All filters are exact conjunctions; an empty selection means no curated entry matched, not absence of a capability across the whole repository. Available filter enum values are in the CLI help and `FIELDS` in discover.py. Rejected experiments are hidden unless explicitly included. Without `--verify` the command only reads its own registry JSON and withholds every template.

## Contract

`registry.json` is the versioned static manifest. Its strict schema (required keys, enums, bounded lengths and unique references) is enforced in `validate()`. The top-level fields are `schema_version`, `baseline_commit`, `pins`, `tools`. Each record describes:
- `id`, `task`: stable tool surface and capability.
- `status`: supported local research adapter, explicitly pending companion dependency, workflow producing drafts, experimental opt-in, or rejected archival experiment.
- `permission`: separate prerequisite, never a determination or grant.
- `access`: local read-only vs writing private local outputs.
- `evidence`: reference/catalog, mixed source schema, historical source-terminal variants, generated software tests, or previously retained diagnostic stills. This specifies the type of existing substantiation, not approval for training or current-game accuracy.
- `required_inputs`, `limitations`, `depends_on`, `source_files`: bounded descriptive contract. Dependencies are workflow relationships, not an exhaustive Python runtime graph.
- `read_only_argv_template`: fixed array for a few already-documented local read-only operations; other tools link to their pinned docs without commands. Null never implies the tool itself is absent.

The discovery response returns the same tool records, source pin status (or null if unverified), and pending-release dependency flags. With `--verify`, it checks only explicitly indexed source files and any indexed workflow dependencies, at most 128 distinct files capped at 2 MB each; it compares SHA-256, byte length and Git blob SHA-1. Symlinks are rejected. Missing, mismatched, inaccessible or symlinked sources withhold the tool's command template. Only metadata about source checks is returned. No inputs are opened, no tool imported, no code executed, and no data rows ever retrieved by discovery.

The 23 baseline source/doc blobs were independently matched to the repository at commit `a479cb873e9322b9f3f9b5e8f986b686be0ce1e4`. Two additional pinned files comprise the pending companion terminal preflight component; distribute that component with this registry. A source pin match is not a verification of every transitive dependency, executable environment, input dataset, permission, or provenance of the registry itself. Use a trusted repository checkout and verify newly changed tools before updating pins.

**Templates are descriptive only.** They are not shell commands and must never be automatically executed. After independently approving the local evidence scope, environment and actual inputs, map placeholder tokens to explicit trusted local paths, then invoke the reviewed array with `shell=False` from the repo root. The preflight also expects a separate typed JSON input on stdin. Read-only operations can emit private data or read entire local databases (Atlas verification), so do not publish their outputs by default. Destination and data permissions remain the operator's responsibility. For tools that write private draft media or annotations, review the pinned instructions and prerequisites independently. No live play, rights inference, public redistribution or training authorization is supplied by this index.

## Validation

`python -m unittest -v test_discover` from this directory checks default zero source reads, conjunctive filters, explicit rejected-status discovery, actual 25 source pin matches, stale/missing masking, symlink rejection and malformed metadata/dependency/template rejection. All six tests passed locally. This is a source discovery and integrity check, not a gameplay/model benchmark. Nothing accesses private images, game rows, identifiers or license text.
