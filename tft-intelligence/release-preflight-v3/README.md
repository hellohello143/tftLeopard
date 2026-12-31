# Release preflight v3: public-only dependency locks

A narrowly scoped separate extension of the [v2 verifier](../release-preflight-v2/README.md). Neither v1 nor v2 is changed; their exact source files are pinned dependencies. All v2 source-only manifests, workspace source pins, external font declarations and separately reviewed `PROTOCOL.lock` semantics remain unchanged.

This version additionally accepts the specifically named **`DEPENDENCIES.lock`** as a selected source payload, with exactly one individually reviewed matching SHA pin for each selected lock. Example from repository root:

```sh
python tft-intelligence/release-preflight-v3/verify_packages_v3.py --root . \
  --manifest tft-vnext-train/entity-localization/supervised-body-anchor-ablation/PUBLIC-ALLOWLIST.json \
  --reviewed-lock 'tft-vnext-train/entity-localization/supervised-body-anchor-ablation/DEPENDENCIES.lock=<actual individually reviewed exact SHA256>'
```

Do not produce the checksum as a substitute for individually reviewing the text and its audience. The lock must be ASCII LF-delimited, at most 64 records and 16 KiB, each exactly a lowercase 64-hex SHA-256 followed by two spaces and a contained relative source path. Only public Python `.py` files and named `requirements.txt` / `requirements-*.txt` dependency text files are supported by this new lock type. Private references, ledger JSON, other text types, fonts/runtime binaries, unknown lock names, absolute/escaping paths, hidden or restricted components, case-fold duplicates and conflicting declarations all fail closed. These narrower rules deliberately do not inherit the protected-ledger exception of the separately named `PROTOCOL.lock` type.

Every admitted public dependency is verified against its exact source SHA and, for full verification, must be included in the selected packages or matched in the independently trusted complete Git tree. Requirements files are hashed as text, never interpreted or installed. The output lists `dependency_locks` independently of `protocol_locks`, with only lock path, exact checksum and number of public source references. No protected ledger access, external runtime prerequisite verification, training, media reads, execution or authorization. A full source verification is not permission to deploy or proof of model accuracy. `runtime_prerequisites_verified:false` and `publication_authorized:false` are always retained. Exit codes, tree trust/freshness requirements, no-follow source opens and existing overwrite refusal remain v2 behavior.

## Verification

`python -m unittest -v test_v3` from this directory: seven generated tests pass, including scope/refusal, lock approval and digest mismatch, stale/missing/conflicting pins, requirements support, generated complete-tree success with dependencies included, and unchanged protected-ledger protocol behavior.

`LOCAL-CHECK.json` records actual local package checks on the compact-anchor and newer center-head manifests: 19 selected source files and eight distinct public dependencies hash-matched; the two individually reviewed public lock texts contain 13 total refs before deduplication. Six upstream dependencies remain unresolved without a complete trusted tree. An independent connector check of the compact-anchor package and its six lock refs at the exact published baseline `112623f43c1e7cc19dcada1d8cc837d11f27f18b` matched all 16 Git blobs. No complete upstream tree was available via the connector, so these per-file checks do not yield full verifier success. No protected ledger, runtime binary, or media input was opened.
