# Player-only decision-time context

The validator now requires the participant linked to a player-view segment or POV fact/event to have role `player`. The existing read-only `state` and `timeline` context guard also requires player role, including legacy databases created before the validation fix. Observer/broadcast retrospective material remains valid and research evidence remains queryable; no new decision-time visibility is granted.

The generated reproducer changed an existing player participant to observer while preserving its player-view segment and POV claims. This was previously accepted and exposed a decision-time claim to that observer. Three new generated regressions and all 40 original schema tests pass; 4,004 exact before/after comparisons for legitimate player state/timeline queries at every millisecond from 0 to 1000 match the prior results. No database format change, media or accuracy claim.
