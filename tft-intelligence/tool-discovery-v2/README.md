# Local agent capability discovery v2

Additive extension of [v1](../tool-discovery/README.md), preserving its 11 tool surfaces, commands and pinned files. v2 combines the exact pinned v1 registry with 12 newer surfaces: scoped Atlas availability, two source-package verifiers, paired/track/terminal roster audits, private review triage, generated lexical oracle, and four retained-partial-body geometry diagnostics. The earlier terminal-preflight package is now confirmed published, while release-preflight-v2 is a **pending companion dependency** at this registry's baseline. Rejected spatial reranking and recovery-only cache are archive entries, hidden by default. Diagnostic-only results do not qualify models.

From repo root (Python 3.9+, standard library):
```sh
python tft-intelligence/tool-discovery-v2/discover_v2.py
python tft-intelligence/tool-discovery-v2/discover_v2.py --task validate_evidence --verify
python tft-intelligence/tool-discovery-v2/discover_v2.py --task verify_source_release --verify
python tft-intelligence/tool-discovery-v2/discover_v2.py --task evaluate_body_geometry --include-rejected --verify
```

Exact filter conjunctions are preserved; new task, status (`diagnostic_only`), permission and evidence enums appear in the CLI help. Metadata identifies required inputs, private-evidence prerequisites, status, limitations and indexed source files. Only a few read-only query templates exist; templates are descriptive arrays, never auto-executed. No command template is emitted without source verification or if any indexed dependency pin is missing or stale. Tool existence, a source hash match or a private reference is never a grant to read/use the input. No external media, player rows, source ledger, model weights, fonts, or arbitrary source execution is involved.

## Exact source pins and companion dependencies

`extension.json` records **55** source/doc pins, including the v1 registry and checker. 53 were independently matched against the exact repository Git blobs at baseline commit `5bd233458099223bd52ac965b2c4e7a47781c9eb`; 2 files from the upcoming verifier-v2 component were not published there, and are marked `pending_dependency`. They were pinned by exact local byte length, SHA-256 and Git blob ID. A compatible release must distribute them together with this extension; the pending status is a historical baseline statement, not evidence they remain unpublished at a future HEAD. V1 pin bytes/length/blob values are retained exactly, with only publication provenance and the now-published terminal-preflight status updated in v2's derived view. V1 itself is unchanged.

On load, v2 verifies the two exact base source pins (reported separately as `base_registry_source_pin_checks:2`) and checks the base registry before merging. Without `--verify` no indexed tool source files are read (separate from those base pin checks), no templates returned. With verification, the pin checker reads only bounded indexed first-party source/docs and workflow dependencies, not all transitive runtime libraries. Source-check output is bounded metadata; a source pin is not an authentication of every runtime/input or result. The manifest explicitly lists source dependencies for the newer workspace-aware release verifier; supplying the full bundle is a separate release action. No public artifact or model accuracy claim is made by this registry.

## Tests

`python -m unittest -v test_discover_v2` inside this directory. Seven tests passed: actual 55 exact source pins matched local bytes, v1 immutability/new publication status, pending vs rejected distinction, default no tool-source reads/commands, missing dependency masks template, changed base refuses loading, invalid status/template/dependency rejection. These are source-discovery software checks only.
