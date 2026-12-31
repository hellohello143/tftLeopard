# Historical full-tree source verification — 112623f4

An independent run of the v3 non-executing release preflight against the **historical** trusted repository inventory returned exit 0. Exact commit: `112623f43c1e7cc19dcada1d8cc837d11f27f18b`; exact recursive tree: `3a190e1118f2e5728f11fa23f03b3813c24564d9`, 2,140 entries, nontruncated. The input inventory was supplied through the repository connector. This report intentionally contains no raw tree, individual payload list, private runtime data, or access secrets.

Six manifests (exact sidecar SHA-256s in `AGGREGATE.json`):
- supervised-body-anchor-ablation
- supervised-center-head
- body-review-triage-budget-v2
- tool-discovery-v2
- release-preflight-v3
- level-lexical-oracle-audit

From the project root, obtain and independently verify that exact trusted, complete recursive tree JSON. Run the existing `tft-intelligence/release-preflight-v3/verify_packages_v3.py --root . --trusted-tree <local-tree-json>`, passing the six exact repository-relative manifest IDs from the aggregate as repeated `--manifest` arguments. Separately review the three selected `DEPENDENCIES.lock` texts in the first three packages and pass each actual exact reviewed lock checksum using `--reviewed-lock <repo-relative-lock-path>=<reviewed-sha256>`. Do not infer review from an untrusted manifest hash. The original run personally reviewed the public-only lock text shape and reference paths (16 refs, no private ledger refs) before supplying the exact local pins.

Result: 41 payloads (25 absent/new paths, 16 existing identical blobs); 71 distinct public dependencies (67 exact trusted-tree matches, 4 satisfied by included candidates), zero unresolved. Two external font declarations remained unchecked. Runtime readiness, source truth, model quality, rights and publication authorization were not established. Exit 0 applied strictly to source/dependency checks at this historical tree; never use it as proof for another HEAD. No code executed, Git state changed or artifact published by the verifier.
