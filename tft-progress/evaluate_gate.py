"""Assess readiness for a locked 1,000-image benchmark using aggregate evidence.
This checker cannot authenticate source independence or hardware timing; a reviewer must
supply the corresponding verified evidence flags. It never launches acquisition itself.
"""
import argparse
import json
import math
from pathlib import Path

def assess(report):
    errors=[]
    def count(key):
        value=report.get(key)
        if isinstance(value,bool) or not isinstance(value,int) or value<0:
            errors.append(f"{key}: invalid nonnegative integer")
            return 0
        return value
    visible=count("readable_fields")
    correct=count("correct_fields")
    wrong=count("incorrect_fields")
    withheld=count("abstained_readable_fields")
    hidden=count("hidden_fields")
    false_accept=count("hidden_false_accepts")
    samples=count("timed_frames")
    if visible==0 or correct+wrong+withheld!=visible:
        errors.append("nonzero readable-field denominator and exhaustive outcome accounting required")
    if false_accept>hidden:
        errors.append("hidden false accepts exceed hidden opportunities")
    latency=report.get("p95_warm_full_frame_hud_ms")
    if isinstance(latency,bool) or not isinstance(latency,(int,float)) or not math.isfinite(latency) or latency<0:
        errors.append("valid warm p95 full-frame HUD latency required")
        latency=None
    scope=report.get("source_scope")
    independent=report.get("independent_match_creator_split_verified") is True
    frozen=report.get("model_and_truth_frozen_before_evaluation") is True
    full_frame=report.get("full_frame_scene_layout_ocr_fusion_timed") is True
    representative=report.get("representative_target_layout_and_patch_verified") is True
    accuracy=correct/visible if visible else None
    reasons=list(errors)
    if scope!="real_heldout":reasons.append("not an independently held-out real image experiment")
    if not independent:reasons.append("source/match/creator separation not verified")
    if not representative:reasons.append("representative target patch/layout not verified")
    if not frozen:reasons.append("model and truth not frozen before evaluation")
    if not full_frame or samples<1:reasons.append("full-frame HUD pipeline timing not verified")
    if accuracy is None or accuracy<.95:reasons.append("readable-field correctness below 95%, including abstentions")
    if latency is None or latency>100:reasons.append("warm p95 HUD latency exceeds 100 ms or is unknown")
    if hidden==0:reasons.append("no hidden-state test opportunities included")
    if false_accept:reasons.append("hidden field false accepts observed; investigate before benchmark qualification")
    return {"qualified":not reasons,"readable_field_correctness":accuracy,
            "selective_precision":correct/(correct+wrong) if correct+wrong else None,
            "hidden_false_accepts":false_accept,"hidden_opportunities":hidden,
            "p95_warm_full_frame_hud_ms":latency,"reasons":reasons,
            "next_action":"freeze model and assign two acquisition workers" if not reasons else "continue development; do not start locked benchmark",
            "scope":"aggregate reviewer-provided evidence; not a proof of source identity or production accuracy"}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("aggregate_report",type=Path)
    args=ap.parse_args()
    print(json.dumps(assess(json.loads(args.aggregate_report.read_text())),indent=2))
if __name__=="__main__":main()
