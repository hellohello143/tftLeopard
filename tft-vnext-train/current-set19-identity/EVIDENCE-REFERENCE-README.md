# Patch-aware candidate evidence contract

This module supplements the failed raw 3D visual identity matcher without pretending a team trait or unit icon uniquely identifies a visible body.

- 94 current canonical unit IDs mapped to 50 official static Riot 16.24.1 trait IDs and names. Forty-seven trait keys appear in the documented CommunityDragon champion membership records. Official traits metadata and exact 19.2 champion-key metadata are hash-verified; standalone CommunityDragon trait-count metadata was unavailable (403), so count semantics are deliberately never inferred.
- An unverified patch or missing patch evidence ID disables static inference.
- Every asserted name/association/trait/count/trace must have a verified flag and an externally established evidence-ID pointer. The module does not inspect screenshots or prove these claims; callers must keep raw observations/provenance and use null for unknown.
- Raw visual ranks remain unchanged. The combined shortlist and separate evidence-only shortlist contain transparent utility scores, not probabilities.
- Verified, source-visible, directly printed unique unit-panel names may be recorded as a **direct name observation** when their association and patch are established and there is no conflicting trace. This is not a validated visual-model identity output.
- Duplicate names (e.g. Akali) remain variant ambiguous; even visible static traits do not automatically grant identity. Trace evidence is corroboration only.
- Whole-team trait counts are not target-unit traits. Only verified exact distinct-unit counts on a fully established board without modifiers can provide soft residual candidates; hidden/partial boards, active trait thresholds, star counts, unknown modifiers, variable traits and contradictory counts remain untrusted. Never infer opponent information unavailable in the source.
- All candidate-only rows retain canonical_id null. No automation, scouting or live-match decision support.

## Try the public example

Run these commands from this directory with Python 3.10 or newer. The three static catalogs are included. No downloads or catalog rebuilds are required.

```bash
python candidate_evidence.py example-akali.json
python test_evidence_boundaries.py
python test_candidate_evidence.py
```

The synthetic panel says Akali. Two roster entries share the name, so the output keeps both candidates and leaves `canonical_id` null. A verified trace with an unmapped name also prevents a direct assignment. For team counts, supply `other_verified_canonical_ids` explicitly. An empty array records a verified single-unit board. An omitted or malformed roster disables team deductions.

The last command regenerates the published aggregate. Run `build_trait_catalog.py` only when intentionally rebuilding reference data from its upstream inputs.

See EVIDENCE-INPUT-SCHEMA.json for the input contract. 1,057 deterministic simulated cases passed, including hidden/ambiguous/modified traits, name conflicts, missing provenance and explicit unknown. In 150 artificial complete-board residual simulations constructed from the same factual trait membership, the candidate pool contained the target in 146; the separate context-only top-three included 145 and top-ten included 146. The combined visual top-three deliberately remains unmodified in a simulation with all three visual distractors wrong; no actual body-recognition accuracy or real-game trait-counter accuracy is claimed. No source screenshots or private observation rows are included.
