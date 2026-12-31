"""Fabricated schema-level unit fixtures, never actual qualification evidence."""
import unittest,copy
from evaluate_gate_v2 import assess,FIELDS,FLAGS,DIGESTS,STATES
def fixture():
    r={k:True for k in FLAGS}|{k:'a'*64 for k in DIGESTS}
    r.update(source_scope='real_heldout_native_authorized_recordings',distinct_source_frames=100,distinct_verified_matches=20,distinct_verified_creator_player_groups=5)
    for k in ('exact_duplicate_source_frames','near_duplicate_or_time_neighbor_leaks','prior_match_overlap','prior_creator_player_overlap','prior_capture_session_overlap','unresolved_source_ancestry','unresolved_patch_or_layout','missing_native_dimensions','missing_or_unverified_pts','unverified_rights_frames','static_preview_frames','synthetic_or_development_frames'):r[k]=0
    r['scene_strata_distinct_frames']={k:20 for k in STATES};r['by_field']={f:dict(readable=80,correct=76,wrong=0,abstain_readable=4,hidden=15,hidden_withheld=15,hidden_emitted=0,unknown=5,unknown_withheld=5,unknown_emitted=0) for f in FIELDS};r['frame_outcomes']=dict(all_scored_core_correct=91,any_scored_core_miss=4,contains_unknown_reference=5)
    r['warm_full_frame_timing']=dict(distinct_timed_source_frames=100,calls=100,cpu_threads=4,cpu_model='fabricated fixture CPU',device='cpu',p95_method='nearest_rank',includes_all_attempted_fields=True,decoded_rgb_to_structured_result=True,timing_trace_same_model_scope_verified=True,p50_ms=70,p95_ms=100,max_ms=120,cold_start_ms=1000)
    return r
class TestGateV2(unittest.TestCase):
    def test_fixture_exact_thresholds(self):self.assertTrue(assess(fixture())['qualified'])
    def test_abstention_not_selective_precision(self):
        r=fixture();d=r['by_field'][FIELDS[0]];d['correct']-=1;d['abstain_readable']+=1;r['frame_outcomes'].update(all_scored_core_correct=90,any_scored_core_miss=5);a=assess(r);self.assertFalse(a['qualified']);self.assertEqual(a['selective_precision'],1.)
    def test_unresolved_ancestry_even_exact_hash_unique(self):self.assertFalse(assess(fixture()|{'unresolved_source_ancestry':1})['qualified'])
    def test_creator_leak_block(self):self.assertFalse(assess(fixture()|{'prior_creator_player_overlap':1})['qualified'])
    def test_pts_and_rights_required(self):
        for d in (dict(missing_or_unverified_pts=1),dict(source_frame_pts_verified=False),dict(unverified_rights_frames=1),dict(rights_private_evaluation_verified=False),dict(static_preview_frames=1),dict(source_scope='public_static_previews')):self.assertFalse(assess(fixture()|d)['qualified'])
    def test_unknown_distinct_from_hidden(self):
        r=fixture();q=r['by_field'][FIELDS[0]];q['unknown_withheld']-=1;q['unknown_emitted']+=1;a=assess(r);self.assertFalse(a['qualified']);self.assertEqual(a['field_outcomes']['hidden_emitted'],0);self.assertEqual(a['field_outcomes']['unknown_emitted'],1)
    def test_hidden_emission(self):
        r=fixture();q=r['by_field'][FIELDS[0]];q['hidden_withheld']-=1;q['hidden_emitted']+=1;self.assertFalse(assess(r)['qualified'])
    def test_missing_field_or_incomplete_accounting(self):
        r=fixture();del r['by_field'][FIELDS[0]];self.assertFalse(assess(r)['qualified'])
        r=fixture();r['by_field'][FIELDS[0]]['unknown']+=1;self.assertFalse(assess(r)['qualified'])
    def test_repeats_not_unique_timing(self):
        r=fixture();r['warm_full_frame_timing'].update(distinct_timed_source_frames=5,calls=1000);self.assertFalse(assess(r)['qualified'])
    def test_timing_wrong_scope_and_p95(self):
        for q in (dict(includes_all_attempted_fields=False),dict(timing_trace_same_model_scope_verified=False),dict(p95_ms=100.01),dict(p95_ms=float('nan')),dict(p95_ms=10,p50_ms=20),dict(cpu_model=''),dict(device='gpu')):
            r=fixture();r['warm_full_frame_timing'].update(q);self.assertFalse(assess(r)['qualified'])
    def test_legacy_flags_do_not_qualify(self):self.assertFalse(assess({'source_scope':'real_heldout','readable_fields':1000,'correct_fields':1000,'independent_match_creator_split_verified':True})['qualified'])
    def test_minimum_groups_and_hashes(self):
        for q in (dict(distinct_verified_matches=19),dict(distinct_verified_creator_player_groups=4),dict(source_manifest_sha256='unknown'),dict(source_manifest_sha256=True),dict(exact_duplicate_source_frames=-1)):self.assertFalse(assess(fixture()|q)['qualified'])
    def test_scene_strata_and_unknown_coverage(self):
        r=fixture();r['scene_strata_distinct_frames']['scout']=0;self.assertFalse(assess(r)['qualified'])
        r=fixture()
        for d in r['by_field'].values():d.update(readable=69,correct=69,wrong=0,abstain_readable=0,hidden=15,hidden_withheld=15,hidden_emitted=0,unknown=16,unknown_withheld=16,unknown_emitted=0)
        r['frame_outcomes'].update(all_scored_core_correct=84,any_scored_core_miss=0,contains_unknown_reference=16);self.assertFalse(assess(r)['qualified'])
    def test_malformed_numbers_and_booleans(self):
        self.assertFalse(assess(None)['qualified']);r=fixture();r['distinct_source_frames']=True;self.assertFalse(assess(r)['qualified'])
if __name__=='__main__':unittest.main()
