# Non-mutating tool publication revalidation

The pinned capability registry records what was published at its original baseline. Its normal discovery command compares local source bytes, not a later repository tree. This standalone report closes that distinction without rewriting the immutable registry, changing a status, or running any listed tool.

From project root, with an independently obtained complete recursive Git tree and independently verified exact relationship between commit and tree:
```sh
python tft-intelligence/tool-publication-revalidation/revalidate.py --root . \
  --trusted-tree /local/trusted-recursive-tree.json \
  --head <exact-commit-sha> --expected-tree <exact-tree-sha>
```
Both SHA IDs must be explicit. The caller is responsible for the independently verified head/tree binding and freshness. This utility validates tree shape, nontruncation and supplied expected tree SHA, but makes no external calls and cannot authenticate an arbitrary tree JSON or determine the current branch HEAD.

For each curated tool, the report checks exact Git object ID, regular blob mode, optional size, and case/file-directory conflicts of every unique indexed source pin, including its transitive indexed workflow dependencies. Output:
- `publication_state:all_indexed_sources_current`, `missing_source_pins`, or `stale_or_conflicting_source_pins`.
- Existing `registry_status_unchanged`; a rejected or diagnostic-only tool stays that way even if its sources are present.
- Prior pending pin count, number now exact in the trusted tree, and explicit `prior_pending_publication_resolved` only when all that tool's indexed source pins match. This resolves a **source publication dependency**, not a new model/runtime/rights decision.
- Separate provenance of the local v2 registry descriptor/checker, the pinned v1 base registry/checker and aggregate unique source pin counts. A local descriptor itself may be unpublished even when all described tools' sources are current.

No paths of raw data, source contents, external URLs or arbitrary tree contents are emitted. The report is bounded by the existing registry and tree limits, reads only its own trusted descriptor texts and base registry/checker pins, and does **not** read indexed tool source files or local datasets. For local tool integrity, run regular discovery with `--verify`; for package selection/no-overwrite verification, use the release verifier. This is an informational publication overlay, not a security sandbox, release gate, execution approval, runtime verification, or qualification. Exit 0 means a report was generated (even if it reports absent/conflicting pins); inspect per-tool states. Invalid/truncated tree or invalid descriptor fails exit 2. Neither the registry nor Git state is changed. `publication_authorized` and `model_or_runtime_qualified` always remain false.

## Verified historical example

At the independently supplied historical commit `112623f43c1e7cc19dcada1d8cc837d11f27f18b` / tree `3a190e1118f2e5728f11fa23f03b3813c24564d9` (2,140 entries), all 55 unique indexed source pins match and all 23 tool surfaces have current indexed sources at that tree. The two previously pending verifier-v2 sources are now present, so its publication dependency has resolved without rewriting its original recorded status. The v2 descriptor/checker themselves are absent at that historical tree, explicitly distinguished from the source pins they describe. This result makes no claim about a later HEAD. See `HISTORICAL-CHECK.json`; no raw tree retained in the package.

Run `python -m unittest -v test_revalidate` here. Six generated-tree tests passed: pending resolution without promotion, missing pending hold, transitive stale pin detection, mode/size discrepancy, exact tree mismatch/truncated rejection, and rejected-status/descriptor separation.
