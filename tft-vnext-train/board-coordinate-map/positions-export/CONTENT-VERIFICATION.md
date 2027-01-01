# Verify a complete bound position/Atlas pair

The optional content binding producer emits a synchronized release identifier and full payload SHA-256. Matching identifiers alone cannot detect a changed polygon or an accidentally paired Atlas. `verify_bound_content(doc, atlas, expected_receipt)` recomputes the commitment and requires the original inputs to carry the matching linked IDs, rejecting stale links instead of silently re-binding. The expected full receipt must come from an independently trusted source; this is not authentication or semantic validation.

`verify_bound_sqlite` reconstructs the sealed Atlas from its SQLite file, retaining the existing explicit private-local gate. Generated tests exercise an actual SQLite round trip, changed payload, stale IDs, substitution of a different source-family receipt, truncated-prefix collision and synthetic private gate. No changes to the producer or reader defaults; no gameplay data, model outputs or accuracy claim.
