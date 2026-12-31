# Source-only release preflight v2

A separately versioned extension of the original [release verifier](../release-preflight/README.md) (immutable v1 helper source is an explicitly pinned dependency). Same non-executing source-only checks and no publication authority; adds support for concrete manifests used by the lexical-level and body protocol audits.

From repository root:
```sh
python tft-intelligence/release-preflight-v2/verify_packages_v2.py --root . \
  --manifest tft-public-footage/native-direct/level-lexical-oracle-audit/PUBLIC-FILES.json
```

The two new optional manifest keys have intentionally different meanings:

- `existing_workspace_dependencies` is a map of exact **repository-root-relative approved source paths** to lowercase SHA-256. Entries are real source dependencies, subject to local source hashing, regular-file/no-symlink validation, collision detection, and either explicit package selection or confirmation against a trusted complete Git tree. Path traversal and private/media paths reject. Existing source bytes are measured, not independently pinned where the legacy map provides only SHA.
- `font_sha256` is a map of basename-only `.ttf` / `.ttc` / `.otf` names to SHA-256. These are declarations of external, non-publication **runtime prerequisites**. v2 does not search for fonts, open any font paths, check local font content, download, or publish them. They are reported separately as `not_checked`; conflicting names/digests or path separators reject.

## Individually reviewed protocol locks

v1 treated `.lock` as UTF-8 text; v2 strictly refuses selected lock files unless every such file is named `PROTOCOL.lock` and explicitly pinned to the checksum of its individually reviewed contents:

```sh
python tft-intelligence/release-preflight-v2/verify_packages_v2.py --root . \
  --manifest tft-vnext-train/entity-localization/body-anchor-profile-audit/PUBLIC-ALLOWLIST.json \
  --reviewed-lock 'tft-vnext-train/entity-localization/body-anchor-profile-audit/PROTOCOL.lock=<actual individually reviewed exact SHA256>'
```

Before supplying the pin, separately review the exact lock text and confirm its path/hash references are appropriate for the intended audience. An automated digest lookup is not content review or permission to publish private ledger metadata. v2 enforces the reviewed bytes, bounded ASCII LF records of exactly 64 lowercase hex + two spaces + constrained relative path, unique path references, and contained paths. Public source references are added to the normal dependency set. Exact `private` path components with JSON suffix are classified as protected ledger declarations and **never opened or dereferenced**; neither those paths nor their hashes appear in the output. Other protected types or traversal reject. Lock itself is a selected source text file: it still contains the reviewed ledger-reference metadata, so if that metadata cannot be shared, exclude the lock and do not publish that package under an unchanged manifest. v2 does not consider passing structure or a checksum to be a rights or audience determination.

The checker does not verify source referenced by protected ledger declarations, create or copy ledgers, resolve real media, or attempt runtime validation. `runtime_prerequisites_verified:false` is always explicit. As before, `verified_against_tree_and_dependencies` relates only to selected public source files and public source dependencies, not runtime prerequisites, private ledgers, evidence truth, or publication. No complete trusted tree means exit 3 even when all local pins match; malformed/unreviewed/stale locks, source pins, or invalid manifests exit 2. No policy change to upstream overwrite refusal.

## Validation

`python -m unittest -v test_v2` from this directory: seven generated tests pass (v1-format compatibility, workspace dependencies, missing private ledgers remain unread, runtime-font separation, review SHA gate, malformed/escaped/private media refusal, stale source). `LOCAL-CHECK.json` records metadata-only verification of five actual upcoming package manifests: 34 public source payload files and 18 public dependency pins all matched locally; four lock texts individually format/path-class reviewed and pinned, eight protected JSON references explicitly not checked, two runtime font declarations not checked. Ten upstream public dependencies still need proof without a complete trusted tree. No private ledger, font, data row, image, model or other runtime input was opened. No build, accuracy, licensing or publication claim follows.
