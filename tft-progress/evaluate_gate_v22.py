"""Evidence-backed V2.2 qualification extension of frozen aggregate gate V2.1.
Exact values at incorrect ROIs are not evidence-supported correctness.
"""
from __future__ import annotations
import argparse,json,re
from pathlib import Path
from evaluate_gate_v21 import assess as assess_v21
SCHEMA='leopard-local-hud-benchmark/2.2'
ROI_POLICY={'metric':'original_source_xyxy_iou','reviewer_agreement_min_iou':.5,'consensus_support_min_iou':.5,'prediction_support_min_iou':.5}
def assess(report):
    result=assess_v21(report);report=report if isinstance(report,dict) else {};errors=result['errors'];total=result['field_outcomes'];n=result['source_frames']
    def integer(d,k):
        q=d.get(k)
        if type(q)is not int or q<0:errors.append(k+': nonnegative integer required');return 0
        return q
    def obj(k):
        d=report.get(k)
        if not isinstance(d,dict):errors.append(k+': exact aggregate object required');return {}
        return d
    def sha(k):
        s=report.get(k)
        if not isinstance(s,str) or re.fullmatch('[0-9a-f]{64}',s) is None:errors.append(k+': exact evidence SHA-256 required');return None
        return s
    if report.get('source_bound_evidence_schema')!=SCHEMA:errors.append('V2.2 source-bound evidence schema required')
    for k in ('model_lock_sha256','prior_exposure_ledger_sha256','model_source_history_review_sha256','truth_isolation_review_sha256','truth_isolation_evidence_sha256','timing_review_sha256'):sha(k)
    if report.get('truth_isolation_review_sha256')!=report.get('timing_review_sha256'):errors.append('truth isolation attestation not bound to same independent execution review')
    truth=(sha('truth_manifest_sha256'),sha('rater1_sha256'),sha('rater2_sha256'))
    if None in truth or len(set(truth))!=3:errors.append('three distinct pre-frozen consensus and rater digests required')
    for k in ('model_bound_prior_exposure_receipt_verified','model_source_history_independently_reviewed','asset_ancestry_receipts_verified','three_truth_digests_isolated_independently_verified','dual_review_roi_support_policy_frozen','hidden_reason_reviewed_or_unresolved'):
        if report.get(k) is not True:errors.append(k+': unverified')
    previous=integer(report,'reviewed_prior_source_records');unresolved_history=integer(report,'unresolved_prior_source_records')
    if unresolved_history:errors.append('model prior source history unresolved')
    if not previous and report.get('prior_zero_history_proven') is not True:errors.append('empty model source history not independently proven')
    for k in ('prior_source_sha_overlap','prior_decoded_rgb_overlap','prior_asset_overlap'):
        if integer(report,k):errors.append(k+': overlap with exact model-bound prior exposure ledger')
    if report.get('roi_support_policy')!=ROI_POLICY:errors.append('exact pre-frozen original source dual-reviewed ROI support policy required')
    v=obj('value_only_outcomes');vc,vw,va,vr=(integer(v,k) for k in ('correct','wrong','abstain_readable','readable'))
    if vr!=total['readable'] or vc+vw+va!=vr or va!=total['abstain_readable']:errors.append('value-only field outcomes do not exhaust same readable denominator')
    roi=obj('roi_evidence_outcomes')
    unsupported=integer(roi,'value_only_correct_roi_unsupported');unresolved=integer(roi,'readable_roi_unresolved');supported=integer(roi,'emitted_roi_supported');other_unsupported=integer(roi,'emitted_roi_unsupported')
    if vc-total['correct']!=unsupported or total['wrong']!=vw+unsupported:errors.append('evidence-supported outcomes inconsistent with value-only and ROI unsupported counts')
    if unresolved>vr or supported+other_unsupported>vr-va or total['correct']>supported:errors.append('ROI outcome accounting inconsistent')
    h=obj('hidden_reason_outcomes');hv,hu=(integer(h,k) for k in ('verified_hidden_reason','unverified_hidden_reason'))
    if hv+hu!=total['hidden_withheld']:errors.append('hidden reason outcomes do not exhaust actually withheld hidden opportunities')
    if hu:errors.append('hidden abstention reason unverified: generic null is not a verified hidden routing reason')
    fo=obj('evidence_supported_frame_outcomes');good,unk,miss=(integer(fo,k) for k in ('all_evidence_supported','contains_unknown_reference','any_evidence_miss'))
    old=report.get('frame_outcomes',{})
    if good+unk+miss!=n or unk!=old.get('contains_unknown_reference') or good>old.get('all_scored_core_correct',-1):errors.append('evidence-supported frame accounting inconsistent with core frame denominator')
    if not hu and (good!=old.get('all_scored_core_correct') or miss!=old.get('any_scored_core_miss')):errors.append('evidence-frame outcomes differ despite no unverified hidden reason')
    result['qualified']=not errors
    result['thresholds']['roi_support_min_iou']=.5;result['thresholds']['unverified_hidden_reasons']=0
    result['value_only_readable_correctness']=vc/vr if vr else None;result['all_evidence_supported_frame_rate']=good/n if n else None
    result['next_action']='model frozen; acquire separate 1,000 locked screenshots under reviewed plan' if result['qualified'] else 'do not start locked benchmark; continue independent development or resolve evidence'
    return result
def main():
    ap=argparse.ArgumentParser();ap.add_argument('aggregate_report',type=Path);a=ap.parse_args();print(json.dumps(assess(json.loads(a.aggregate_report.read_text())),indent=2))
if __name__=='__main__':main()
