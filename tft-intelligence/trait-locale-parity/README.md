# Exact archived provider trait locale bridge

The existing static semantic query supports an exact provider reference snapshot in
`en_US`; this opt-in bridge handles only the **two locally archived trait endpoints**
for `16.24.1`, in English (US) and Korean. It verifies the exact archived byte
digests, exact provider endpoint/version, both independent provider keys and IDs,
unique IDs in both namespaces, complete typed names, and equal image metadata.
No normalization, name-based cross-locale heuristic, nearest patch, graph join,
asset retrieval, runtime registration, or gameplay inference occurs.

Run the actual corpus audit from this directory:
```sh
python -B bridge.py
python -B -m unittest -v
```

`LOCAL-AGGREGATE.json` records 50/50 exact keys, IDs and image metadata
matches, no key gaps/duplicate IDs, and 45 different vs 5 equal displayed names.
All 50 pairs meet the narrow static bridge contract. Name equality alone is not
identity. This result is not a cross-language OCR accuracy assessment. No other
entity kinds or locales were available in these two archived inputs.

In the approved private local installation, `bridge.py --query` accepts a JSON
object on stdin with `version`, `locale`, `kind:"trait"`,
`key_type:"provider_id"|"provider_key"|"exact_local_name"`, and `value`.
It returns an exact provider ID plus other-locale label only if independently
supported by the strict pair. A missing/invalid namespace field refuses unique
name/ID identification; ambiguous target display names remain null. Missing
keys, conflicts, unknown versions/locales and other kinds return explicit
unknown rather than fallback. A query result is local private reference
material; no raw rows are included in this package.

The digest constants refer to the already retained local provider snapshots,
not live HTTP payload or an independently verified PC TFT Set 19, 19.2 patch,
post-hotfix, or queue-specific build. The locale coordinate is established by
the recorded acquisition files; the provider payload itself contains no locale
label. No licensure or training/redistribution clearance is asserted. Source
material/rows are runtime inputs already available privately, not package files.
Seven tests include actual local aggregate verification plus generated
malformed, missing/null/invalid type/invalid value, identity conflict and ambiguous cases.
