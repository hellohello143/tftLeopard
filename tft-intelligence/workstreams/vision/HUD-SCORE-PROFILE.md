# Optional single-profile diagnostic replay scoring

The existing diagnostic scorer checks asset and timestamps but does not ensure each emitted row uses the same calibration digest, source class and replay schema. It can accidentally pool rows from different configurations and assign the combined result to one profile.

`score_profile(rows, truth, calibration_sha256, source_class)` requires an explicit supported source class and expected calibration SHA-256, validates each row's declared context, and preserves the original scorer's counters for a consistent stream. The result includes the expected context and `qualification: false`. The two generated tests cover exact counter preservation and four distinct mixtures/refusals. This does not authenticate declared metadata, infer truth, prove rights, establish independent source labels, or change existing score defaults.
