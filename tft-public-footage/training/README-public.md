# Optional real still-image adaptation pipeline

This source is the original research implementation, not a released real-data model or public dataset. The aggregate experiment in PUBLIC-SAFE-aggregate-report.md is reproducible only by an authorized holder of the original input and reviewed manual annotations. This public source distribution deliberately does not include the raw media, individual labels, prior private diagnostic truth, or privately fine-tuned weights.

The trainer requires an explicit caller-provided hash-only exclusion manifest, e.g. a JSON object with an excluded_sha256 array of lower-case SHA-256 strings. It does not silently substitute or load prior diagnostic labels. Verify upstream rights before preparing any source. An independently reviewed source manifest must contain original dataset partition, pinned revision/license, source digest, explicit date group and split, three field ROI rectangles, and manual value/visibility. All linked source/date groups must stay in a single split. The original experimental date groups do not establish actual match/creator independence.

Example commands (placeholders refer to files the operator supplies lawfully):

    python finetune_stills.py --manifest /your/reviewed-label-manifest.json --images /your/authorized-local-stills --exclude-hashes /your/prior-source-sha256-list.json --output /your/private-new-model-directory

    python recheck_old_diagnostics.py /your/private-new-model-directory --diagnostic old-dev /your/private-old-manual-labels.json /your/private-old-local-stills

Model dependencies consist of the existing synthetic OCR trainer and approved local font packages. The experiment used two CPU threads, fixed seeds, ten epochs per field, and procedural replay. The newly adapted arrays were saved privately. Inference is candidate-only; no production risk calibration was established. The optional predictor wrapper requires privately supplied authorized fine-tuned weights; if absent it cannot load the model. Do not replace them with a separately sourced model and claim this experiment was reproduced.

The native video annotation pipeline is a separate extension: it requires a verified local rights registry, explicit source plans, train/calibration/test scope, exact presentation timestamps, native pixel boxes and independently reviewed test labels. The video path was tested using the original generated fixture only, not a real game video. Raw private review frames, audio, individual labels, prior truth, and real-image derived weights do not belong in an unreviewed public repository.
