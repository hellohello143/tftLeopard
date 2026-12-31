# Source-only multi-package preflight

This non-executing verifier joins explicit public release manifests across the project, verifies local source hashes/byte counts and Git-format blob IDs, and resolves pinned dependencies. It complements the regression runner and capability registry. It does **not** build, execute selected source, upload, change Git state, authenticate arbitrary sources, or authorize publication.

Python 3.9+ on POSIX with descriptor-relative no-follow file opens. From project root:

```sh
python tft-intelligence/release-preflight/verify_packages.py --root . \
  --manifest tft-intelligence/tool-discovery/PUBLIC-FILES.json \
  --manifest tft-vision-next/text-stockpile/agent-preflight/PUBLIC-FILES.json
```

Supply all selected package manifests as explicit **repository-relative** paths. Files in `files` are relative to the manifest's directory and cannot traverse upward. Supported keys are `scope`, `files`, optional `existing_dependency_pins` (relative paths, allowed parent-relative within an approved source root), and `existing_parent_dependencies` (legacy map relative to manifest's parent directory's parent). Entries carry SHA-256 and byte length; historical hash-only file entries reject by default. `--allow-legacy-hash-only` permits local hash checking with a warning count, but never full-success exit. The existing exact capability registry path, when present among selected files, automatically adds all its indexed pins as dependencies, including pending companion preflight files. Dependencies must be pinned and either selected in the same invocation or matched in the trusted tree. A pinned local file alone does not prove publication. Identical overlapping manifest entries are counted once; duplicate entries within one manifest, conflicting pins, symlinks, unsafe paths, case-fold collisions and malformed schemas reject.

## Optional tree comparison

If available, supply `--trusted-tree /local/trusted_recursive_tree.json`. This must be a complete, independently obtained trusted Git recursive tree JSON, with `sha`, `truncated:false`, and `tree` entries with `path`, `type`, `mode`, `sha` (optional size). The operator must verify it belongs to the exact intended upstream revision and refresh it immediately before publication. This tool does not fetch, authenticate, or establish freshness of that inventory; a fabricated/truncated inventory cannot establish a safe push. Shape checks require represented directory ancestors and valid object modes. If a candidate exists upstream, its blob SHA and length (if available) must be identical; different existing paths, symlinks/submodules, file/directory or case-insensitive conflicts all reject. The verifier permits genuinely new paths absent from the complete inventory. For a deliberate update to an existing source file, use a separately reviewed replacement workflow, not this additive release check.

Exit status **0**: local content matches declared hashes/sizes, complete tree supplied, no unresolved dependencies or legacy missing payload lengths. **3**: local hashes passed, but no trusted tree, dependency unresolved or legacy file length omitted. **2**: refusal/mismatch; no partial success. Even exit 0 is not permission, full regression validation, guarantee of absence of confidential content, authentication of manifest authors, or an upload. `publication_authorized` is always false.

Output is metadata only: selected manifest, payload and dependency paths, file bytes, SHA-256 and Git blob SHA-1, pin proof and local/tree verification flags. The manifest itself is a local verification sidecar, not an implicitly selected upload candidate. The output path list identifies every candidate for subsequent explicit review.

## Privacy and bounds

No raw media, datasets, SQLite, weights, receipts or archives are valid candidate extensions; approved roots and text types only, restricted path components rejected, UTF-8 checked (LFS pointers and embedded raster/audio/video in SVG rejected), JSON parsed with duplicate/nonfinite rejection. A source file or nominal JSON aggregate can nevertheless contain sensitive literal text; this tool does not certify the content or rights. Use trusted first-party manifests and independently inspect publication candidates for hidden raw rows or secrets. File opens use descriptor-relative `O_NOFOLLOW` for all path components and check regular-file status and read-time metadata; do not run against an actively modified workspace or use untrusted manifests. At most 24 explicit manifests, 512 distinct content files, 2 MiB each / 32 MiB combined, manifests 256 KiB, optional tree ≤16 MiB / 100,000 entries. No arbitrary filesystem expansion or external calls.

## Validation

Run `python -m unittest -v test_verify_packages` here. Eight tests passed covering both generated successful and failed tree comparisons, overlap and conflicts, published/selected/pending dependency resolution, capability registry pins, traversal, symlink, media and legacy rejection, case and malformed/incomplete tree checks. The separate `LOCAL-CHECK.json` records actual local verification of eight known manifests (five previously published packages and three pending companion components): 39 payload files, 28 dependency pins, all local hashes matching, 13 remaining dependencies requiring proof because a complete trusted tree was not supplied. Separately requested each of the five published packages' payload/dependency Git blobs at the exact baseline commit: 29/29 matched the locally computed Git blob IDs. These explicit per-file checks are not equivalent to a complete trusted tree inventory; no full-success result is claimed. No gameplay inputs, training, inference, accuracy or public deployment took place.
