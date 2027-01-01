# Historical native bridge compatibility

At commit `9c16a3c0f555897ab7521bab9fc727c87ab91fdf`, the historical native-frame bridge rejects the live vision module before indexing, because the original pinned decoder source differs. For the original generated-test workflow, use a separate trusted checkout of `a479cb873e9322b9f3f9b5e8f986b686be0ce1e4`; its exact bridge, decoder, ingest, review-brackets and test source were verified against the historical repository and passed the six original generated bridge tests in the coordinator's compatible environment. This does not establish that the entire historical checkout or all historical workflows pass.

Do not edit the pin, substitute a newer decoder under its historical digest, or infer current recognition accuracy from the historical workflow.

An isolated source-only draft retaining the exact historical decoder bytes alongside the current live module restored 21 generated bridge/sharding/body-intake tests; selected raster and export receipt bytes matched the same generated historical-source test. The draft has not been published. Release requires a versioned provenance migration for discovery v1/v2/v3 and quickstart dependencies tied to older published baselines; do not rewrite those receipts or unverified cross-layer pins. No cross-layer, production-media or model-accuracy claim.
