# Sidecar and v0.1 adapter boundary

The only accepted source class here is `synthetic_observation` and scope `generated_original_local_training`. A fixed grant string is sufficient *only* because simulator packets are generated original structured data, not rights-bearing reproductions. Do not set these strings on actual media. For real data, the registry grant must authorize the exact asset and each operation, the true source must carry its reviewed SHA-256, and source pixels must carry the deterministic RGB crop hash from v0.1.

| Input / output key | Meaning here | Required real-media extension |
|---|---|---|
| episode_id / source_sha256 | deterministic generated family and canonical packet digest | reviewed match family, media SHA, separate source & match clock mapping |
| pts, time_base | integer media presentation, [1,1000] in toy simulator | actual decoder PTS rational; convert for model windows without destroying original |
| shot_id, cut, view_role, view_subject, hud_subject, phase | simulator metadata, used as mandatory reset/gates | independently validated scene/subject classifier and manual temporal anchors; unknown until reliable |
| visibility | visible/hidden/occluded/unreadable/foreign_or_unknown | independent field-specific mask; never detector-miss = empty |
| candidates.value/score | finite, ordered synthetic candidates | patch-qualified canonical value, unknown alternatives, raw sensor score and version |
| evidence.signal_sha256 | digest of generated sensor packet | source pixel ROI RGB hash, geometry version, crop size, true source asset and frame PTS |
| current_evidence, evidence | same-frame pointer plus prior contributing observations, not independent if same signal hash | retain all raw claim IDs, evidence IDs, transform version; audit duplicate/correlated votes |
| context_ref, auxiliary_cue_evidence | current visible-context and explicit simulated cue pointer | source-linked context and candidate cue evidence, validated actor and event interval |
| availability_pts | current decoded observation time, toy processing time omitted | actual processing delay, review latency, player-time visibility eligibility; retrospective output remains retrospective |
| event.lower/upper/available_pts | last old positive, first new accepted, confirmation time | bracket with uncertainty, not exact actions; maintain parent and clock bounds |
| event.action_hypothesis | optional explicitly cued proposed type | separate hypothesis tier with unresolved alternatives; never silently promote to fact |
| action_confirmed=false | always false | only external adjudicated evidence can create a distinct observed fact under existing contract |

The prototype accepts no external sensor source, does not touch real media, and cannot publish into normative fields. Adapt its feature/ranking logic after validating real registry, scene and geometry data. Preserve v0.1 immutable candidate facts and masks. Candidate temporal output belongs in a staging sidecar / `perception.candidate.*` until reviewed; never write agent ground truth from these classifiers. No future/terminal API joins into decision-time features. Real validation must include human-unanswerable field cases and incorrect upstream scene/visibility (currently simulator supplies the masks), duplicate broadcasts and identical-copy ambiguity.
