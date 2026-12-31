"""Fabricated structural evidence fixtures, never actual qualification."""
import unittest
from evaluate_gate_v22 import assess,SCHEMA,ROI_POLICY
from test_evaluate_gate_v21 import extended
def fixture22():
    r=extended();r.update(source_bound_evidence_schema=SCHEMA,model_lock_sha256='b'*64,prior_exposure_ledger_sha256='c'*64,model_source_history_review_sha256='9'*64,reviewed_prior_source_records=10,unresolved_prior_source_records=0,prior_zero_history_proven=False,model_source_history_independently_reviewed=True,truth_manifest_sha256='d'*64,rater1_sha256='e'*64,rater2_sha256='f'*64,truth_isolation_review_sha256='1'*64,truth_isolation_evidence_sha256='2'*64,timing_review_sha256='1'*64,model_bound_prior_exposure_receipt_verified=True,asset_ancestry_receipts_verified=True,three_truth_digests_isolated_independently_verified=True,dual_review_roi_support_policy_frozen=True,hidden_reason_reviewed_or_unresolved=True,prior_source_sha_overlap=0,prior_decoded_rgb_overlap=0,prior_asset_overlap=0,roi_support_policy=ROI_POLICY.copy(),value_only_outcomes={'readable':240,'correct':228,'wrong':0,'abstain_readable':12},roi_evidence_outcomes={'value_only_correct_roi_unsupported':0,'readable_roi_unresolved':0,'emitted_roi_supported':228,'emitted_roi_unsupported':0},hidden_reason_outcomes={'verified_hidden_reason':45,'unverified_hidden_reason':0},evidence_supported_frame_outcomes={'all_evidence_supported':91,'contains_unknown_reference':5,'any_evidence_miss':4})
    return r
class TestGateV22(unittest.TestCase):
    def test_exact_fixture(self):self.assertTrue(assess(fixture22())['qualified'])
    def test_historical_report_cannot_qualify(self):self.assertFalse(assess(extended())['qualified'])
    def test_required_independent_isolation_and_ledger(self):
        for q in ({'three_truth_digests_isolated_independently_verified':False},{'prior_exposure_ledger_sha256':'x'},{'rater2_sha256':'e'*64},{'asset_ancestry_receipts_verified':False},{'prior_asset_overlap':1}):self.assertFalse(assess(fixture22()|q)['qualified'])
    def test_prior_zero_or_unknown_history_fails_closed(self):
        self.assertFalse(assess(fixture22()|{'reviewed_prior_source_records':0})['qualified'])
        self.assertFalse(assess(fixture22()|{'unresolved_prior_source_records':1})['qualified'])
        self.assertTrue(assess(fixture22()|{'reviewed_prior_source_records':0,'prior_zero_history_proven':True})['qualified'])
    def test_value_only_does_not_substitute_for_roi(self):
        r=fixture22();r['roi_evidence_outcomes']['value_only_correct_roi_unsupported']=1;self.assertFalse(assess(r)['qualified'])
    def test_hidden_reason_and_numeric_withheld_distinct(self):
        r=fixture22();r['hidden_reason_outcomes']={'verified_hidden_reason':44,'unverified_hidden_reason':1};self.assertFalse(assess(r)['qualified'])
    def test_missing_or_weakened_pre_frozen_roi_policy(self):
        r=fixture22();r['roi_support_policy']=r['roi_support_policy']|{'prediction_support_min_iou':.1};self.assertFalse(assess(r)['qualified'])
    def test_evidence_frame_contradiction(self):
        r=fixture22();r['evidence_supported_frame_outcomes']['all_evidence_supported']=90;self.assertFalse(assess(r)['qualified'])
if __name__=='__main__':unittest.main()
