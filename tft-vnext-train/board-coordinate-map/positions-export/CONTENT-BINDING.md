# Opt-in exact emitted content identity

The legacy positional exporter can emit distinct releases with the same release identifier when source-family grouping or registration viewport changes. Two generated regressions reproduce those collisions (a valid registration on either half of a synthetic double arena is one example).

The optional `export_content_bound` wrapper leaves the old exporter and default IDs unchanged; on its returned copy, validate the linked still/source/frame and evidence structure, hash canonical emitted position and Atlas payloads excluding their linked release identifiers, and update both release identifiers together. The receipt retains the full SHA-256 (the release ID is a 24-hex prefix). It binds emitted content, not all input bytes or verified source truth, and is not proof of independent semantic validation. Existing source, still, claim and evidence IDs are unchanged.

Use the module explicitly; do not replace previously frozen release IDs or migrate persisted records silently. Tests include the two collision regressions, idempotence and link/schema failures; the eight original generated export tests run alongside three new tests. No source rasters, model outputs or recognition claims are published.
