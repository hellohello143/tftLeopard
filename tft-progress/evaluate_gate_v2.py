"""Conservative aggregate qualification audit for the locked 1,000-screen plan.

A report is supplied by a trusted reviewer. SHA-256 digests and flags make
the scope explicit, but this function cannot independently authenticate
recordings, permissions, identity ancestry or hardware traces. It fails
closed on missing/unresolved evidence; never launches acquisition.
"""
from __future__ import annotations
import argparse,json,math,re
from pathlib import Path
FIELDS=('phase.round_raw','lobby.level','economy.gold')
OUTCOMES=('readable','correct','wrong','abstain_readable','hidden','hidden_withheld','hidden_emitted','unknown','unknown_withheld','unknown_emitted')
STATES=('planning','combat','scout','choice_or_overlay','transition_or_occlusion')
FLAGS=('rights_private_evaluation_verified','native_source_dimensions_verified','source_frame_pts_verified','match_identity_verified','creator_player_session_ancestry_verified','all_prior_training_calibration_development_exposure_audited','exact_and_near_duplicate_screening_verified','representative_target_patch_layout_verified','representative_visibility_strata_verified','source_selection_and_metric_frozen_before_predictions','model_and_code_frozen_before_predictions','dual_independent_truth_frozen_before_predictions','reviewer_disagreements_adjudicated_or_unknown','full_frame_scene_layout_ocr_fusion_timed','all_fields_from_same_model_and_scope')
DIGESTS=('source_rights_ledger_sha256','source_manifest_sha256','split_exposure_audit_sha256','selection_plan_sha256','truth_manifest_sha256','model_manifest_sha256','code_manifest_sha256','timing_trace_sha256')
def assess(r):
    errors=[]
    if not isinstance(r,dict):r={};errors.append('report must be object')
    def integer(d,k,where='',minimum=0):
        x=d.get(k)
        if isinstance(x,bool) or not isinstance(x,int) or x<minimum:errors.append(f'{where}{k}: expected integer >= {minimum}');return 0
        return x
    def obj(k):
        d=r.get(k)
        if not isinstance(d,dict):errors.append(k+': object required');return {}
        return d
    def real(d,k):
        x=d.get(k)
        if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0:errors.append(k+': finite nonnegative number required');return None
        return float(x)
    if r.get('source_scope')!='real_heldout_native_authorized_recordings':errors.append('source_scope: require independently held-out actual native authorized timed recordings, not public static previews or synthetic')
    for k in FLAGS:
        if r.get(k) is not True:errors.append(k+': unverified')
    for k in DIGESTS:
        if not isinstance(r.get(k),str) or re.fullmatch('[0-9a-f]{64}',r[k]) is None:errors.append(k+': missing exact SHA-256 evidence pin')
    n=integer(r,'distinct_source_frames',minimum=1);matches=integer(r,'distinct_verified_matches',minimum=20);creators=integer(r,'distinct_verified_creator_player_groups',minimum=5)
    # Twenty match groups follows the locked benchmark plan's proposed initial
    # qualification cohort. Five creator groups is an explicit conservative
    # minimum for this checker, not a substitute for representative review.
    if matches>n or creators>matches:errors.append('source hierarchy counts inconsistent')
    for k in ('exact_duplicate_source_frames','near_duplicate_or_time_neighbor_leaks','prior_match_overlap','prior_creator_player_overlap','prior_capture_session_overlap','unresolved_source_ancestry','unresolved_patch_or_layout','missing_native_dimensions','missing_or_unverified_pts','unverified_rights_frames','static_preview_frames','synthetic_or_development_frames'):
        if integer(r,k)>0:errors.append(k+': nonzero disqualifier')
    strata=obj('scene_strata_distinct_frames');ss=0
    for k in STATES:ss+=integer(strata,k,'strata.',1)
    if set(strata)!=set(STATES) or ss!=n:errors.append('scene strata must exactly partition distinct source frames (one primary stratum per frame)')
    bf=obj('by_field');total={k:0 for k in OUTCOMES};field_correctness={}
    if set(bf)!=set(FIELDS):errors.append('by_field must contain exactly three core fields')
    for f in FIELDS:
        d=bf.get(f)
        if not isinstance(d,dict):errors.append(f+': missing field outcome evidence');d={}
        vals={k:integer(d,k,f+'.') for k in OUTCOMES}
        for k,x in vals.items():total[k]+=x
        v,c,w,a,h,hw,he,u,uw,ue=(vals[k] for k in OUTCOMES)
        if v+h+u!=n or c+w+a!=v or hw+he!=h or uw+ue!=u:errors.append(f+': reference visibility/outcomes do not exhaust source frames')
        if not v:errors.append(f+': no readable field opportunity')
        if not h:errors.append(f+': no verified hidden field opportunity')
        field_correctness[f]=c/v if v else None
    v,c,w,a,h,hw,he,u,uw,ue=(total[k] for k in OUTCOMES)
    acc=c/v if v else None
    if acc is None or acc<.95:errors.append('readable micro correctness below 95%, including abstention misses')
    if he:errors.append('verified hidden field false emissions')
    # Unknown is unscored, not hidden. A prediction on an independently
    # unadjudicable field is not necessarily wrong, but cannot certify
    # qualification. Do not let unknown exclusions hide unsupported values.
    if ue:errors.append('unscored unknown field emissions; not a measured false emission, but unresolved qualification evidence')
    # Preserve unknown coverage without reclassifying it as hidden or readable.
    if n and u/(3*n)>.10:errors.append('unknown reference coverage >10%; qualification representativeness unresolved')
    frames=obj('frame_outcomes')
    all_correct=integer(frames,'all_scored_core_correct','frames.')
    any_miss=integer(frames,'any_scored_core_miss','frames.')
    unscored=integer(frames,'contains_unknown_reference','frames.')
    if all_correct+any_miss+unscored!=n:errors.append('disjoint frame outcomes must exhaust distinct frames; unknown-reference scenes separate')
    if unscored>u or (u and unscored<math.ceil(u/3)) or all_correct>n:errors.append('frame unknown count inconsistent with field outcomes')
    if any_miss>w+a+he or (w+a+he and any_miss+unscored<math.ceil((w+a+he)/3)):errors.append('frame misses inconsistent with field outcomes')
    timing=obj('warm_full_frame_timing');unique=integer(timing,'distinct_timed_source_frames','timing.',1);calls=integer(timing,'calls','timing.',1);threads=integer(timing,'cpu_threads','timing.',1)
    if unique!=n or calls<unique:errors.append('timing must cover every distinct source frame of same accuracy cohort; repeat calls are not distinct scenes')
    if not isinstance(timing.get('cpu_model'),str) or not timing['cpu_model'].strip():errors.append('CPU model missing')
    if timing.get('device')!='cpu' or timing.get('p95_method')!='nearest_rank' or timing.get('includes_all_attempted_fields') is not True or timing.get('decoded_rgb_to_structured_result') is not True or timing.get('timing_trace_same_model_scope_verified') is not True:errors.append('full-frame CPU timing provenance incomplete')
    p50,p95,mx,cold=(real(timing,k) for k in ('p50_ms','p95_ms','max_ms','cold_start_ms'))
    if all(x is not None for x in (p50,p95,mx)) and not p50<=p95<=mx:errors.append('timing percentiles inconsistent')
    if p95 is None or p95>100:errors.append('warm p95 CPU full-frame latency exceeds 100ms or unknown')
    return dict(qualified=not errors,readable_field_correctness=acc,selective_precision=c/(c+w) if c+w else None,by_field_readable_correctness=field_correctness,field_outcomes=total,source_frames=n,verified_match_groups=matches,verified_creator_player_groups=creators,all_scored_core_correct_frame_rate=all_correct/n if n else None,unknown_reference_frame_count=unscored,p95_warm_full_frame_hud_ms=p95,errors=errors,
      next_action='model frozen; acquire separate 1,000 locked screenshots under reviewed plan' if not errors else 'do not start locked benchmark; continue independent development or resolve evidence',
      thresholds={'visible_micro_accuracy':.95,'warm_p95_ms':100,'minimum_verified_match_groups':20,'minimum_verified_creator_player_groups':5,'max_unknown_reference_fraction':.10,'hidden_emissions':0},
      scope='Reviewer-authenticated aggregate structure only. Valid syntax does not authenticate source rights, match/creator ancestry, truth or timing trace.')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('aggregate_report',type=Path);a=ap.parse_args();print(json.dumps(assess(json.loads(a.aggregate_report.read_text())),indent=2))
if __name__=='__main__':main()
