"""Check aggregate readiness for a locked 1,000-image HUD benchmark.

The reviewer supplies the evidence flags. This checker cannot authenticate
source independence or timing, and never starts acquisition.
"""
import argparse
import json
import math
from pathlib import Path

MAX_P95_MS = 100
MIN_CORRECT_PERCENT = 95
REQUIRED_FLAGS = {
    "independent_match_creator_split_verified": "source/match/creator separation not verified",
    "representative_target_layout_and_patch_verified": "representative target patch/layout not verified",
    "model_and_truth_frozen_before_evaluation": "model and truth not frozen before evaluation",
}


def assess(report: dict) -> dict:
    if not isinstance(report, dict):
        raise ValueError("expected a JSON object with aggregate HUD evidence")
    reasons = []

    def count(key):
        value = report.get(key)
        if type(value) is not int or value < 0:
            reasons.append(f"{key}: invalid nonnegative integer")
            return 0
        return value

    visible = count("readable_fields")
    correct = count("correct_fields")
    wrong = count("incorrect_fields")
    withheld = count("abstained_readable_fields")
    hidden = count("hidden_fields")
    false_accept = count("hidden_false_accepts")
    samples = count("timed_frames")
    if not visible or correct + wrong + withheld != visible:
        reasons.append("nonzero readable-field denominator and exhaustive outcome accounting required")
    if false_accept > hidden:
        reasons.append("hidden false accepts exceed hidden opportunities")

    # Never report ratios from inconsistent denominators. Hidden accepts are
    # errors in selective precision, just as in modern-hud-qa/audit_contract.py.
    accuracy = precision = coverage = None
    if not reasons:
        accuracy = correct / visible
        coverage = (correct + wrong) / visible
        accepted = correct + wrong + false_accept
        precision = correct / accepted if accepted else None

    latency = report.get("p95_warm_full_frame_hud_ms")
    if type(latency) not in (float, int) or latency < 0 or (
        type(latency) is float and not math.isfinite(latency)
    ):
        reasons.append("valid warm p95 full-frame HUD latency required")
        latency = None
    if report.get("source_scope") != "real_heldout":
        reasons.append("not an independently held-out real image experiment")
    for flag, message in REQUIRED_FLAGS.items():
        if report.get(flag) is not True:
            reasons.append(message)
    if report.get("full_frame_scene_layout_ocr_fusion_timed") is not True or samples < 1:
        reasons.append("full-frame HUD pipeline timing not verified")
    if accuracy is None or correct * 100 < visible * MIN_CORRECT_PERCENT:
        reasons.append("readable-field correctness below 95%, including abstentions")
    if latency is None or latency > MAX_P95_MS:
        reasons.append("warm p95 HUD latency exceeds 100 ms or is unknown")
    if not hidden:
        reasons.append("no hidden-state test opportunities included")
    if false_accept:
        reasons.append("hidden field false accepts observed; investigate before benchmark qualification")

    return {
        "qualified": not reasons,
        "readable_field_correctness": accuracy,
        "readable_field_coverage": coverage,
        "selective_precision": precision,
        "hidden_false_accepts": false_accept,
        "hidden_opportunities": hidden,
        "p95_warm_full_frame_hud_ms": latency,
        "reasons": reasons,
        "next_action": (
            "freeze model and assign two acquisition workers" if not reasons
            else "continue development; do not start locked benchmark"
        ),
        "scope": "aggregate reviewer-provided evidence; not a proof of source identity or production accuracy",
    }


def unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON key: {key}")
        fields[key] = value
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("aggregate_report", type=Path)
    parser.add_argument(
        "--require-qualified", action="store_true",
        help="exit 1 when the report does not qualify (default: print the assessment only)",
    )
    args = parser.parse_args()
    try:
        raw = args.aggregate_report.read_text(encoding="utf-8")
        result = assess(json.loads(raw, object_pairs_hook=unique_fields))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 1 if args.require_qualified and not result["qualified"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
