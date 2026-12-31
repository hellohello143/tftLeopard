# Public release inventory and boundaries

This curated source release is deliberately distinct from the private research working directory. Public does not mean public-domain or a grant of permission to use third-party content. The source remains a research prototype. All synthetic benchmark claims are labeled as such.

## Included

* First-party acquisition, reference import, schema/query, annotation/evaluation and vision source, tests, docs, declarative contracts and reviewed reference manifests.
* Research, benchmark and training source from the vision-next and training lanes, model manifests and relevant notices, synthetic metrics and compact original synthetic fixtures.
* Original snow-leopard vector artwork generated for this project.

## Not included

* Raw or embedded real gameplay footage/screenshots, thumbnail assets, historical source data rows and per-image historical truth/prediction files, user identities, private storage links, credentials or local caches/logs.
* Downloaded historical match databases, static Riot or community catalog database dumps, provider-owned prose and image corpora, external benchmark source media and question text. These stay in the owner's private environment or must be accessed independently under applicable terms. Source pointers, checksums and aggregate statistics are not media rights.
* Third-party PP-OCR ONNX weights and dependencies. Exact pinned source, hashes and licensing attribution are in the pretrained-ocr registry. Fetch lawful copies according to applicable licenses and terms.
* Most larger original synthetic media and generated databases; regenerate from the fixture scripts. Oversized generated JSONL and checkpoints may also be omitted from Git transport and reproducible from seed/model manifest. The presence of an experiment in the research documentation is not a claim that its private inputs are packaged here.

Original workstream README commands sometimes refer to the full research directory rather than this curated release. Tests depending on omitted resources require authorized local inputs or generated fixtures; do not infer the entire private release's test count as a verified public-checkout test run.

## Reproducing

Read each workstream's README and requirements. The acquisition registry explicitly binds media to reviewed scoped permissions and completed-game status; the research scripts intentionally do not turn public viewing links into training files. Historical metrics are development diagnostics with unknown match independence, not a claim of real gameplay accuracy; the exact historical source revision and locally owned diagnostic assets are required to reproduce any external readback benchmark. Modern public VOD/video/clip preview JPEGs have been retained only for private diagnostic review; no training or redistribution permission is inferred. Automated/mass VOD-preview acquisition is paused. Use [consent-based source intake](tft-vnext-train/modern-global-acquisition/SOURCE-CONSENT-INTAKE.md) for new authorized material. Do not scrape or redistribute recordings.

If you need a large synthetic model artifact not bundled here, train it from the supplied code with the documented versions and seeds. Numeric equality across dependency/hardware changes is not guaranteed. Check pinned hashes for identical artifacts. Original models stored using Python joblib serialization must only be loaded from trusted, verified sources.

All third-party trademarks and copyrights remain with their respective holders. No blanket license for Riot IP, underlying benchmark media, provider databases, service assets or fonts is asserted by this repository.

## Checkpoint update

This release now includes nine numeric-only synthetic model NPZ checkpoints (two glyph, five sequence OCR, two entity-localization) and both original synthetic layout checkpoints. The larger base layout checkpoint is split into three byte-exact transport parts because the connector has a 16 MiB request body limit. From the layout-gate directory, run python reassemble_layout.py to recreate layout-gate.joblib, with all part hashes and full SHA-256 checked. The regional joblib needs that reconstructed base. No raw real-media training examples are bundled. See CHECKPOINTS.json for exact uploaded file hashes. Checkpoint portability and generation instructions remain in lane documentation.
