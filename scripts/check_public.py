"""Exercise the public checkout without downloading models or modifying results."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
IDENTITY = ROOT / "tft-vnext-train/current-set19-identity"
CORE = (
    "tft-intelligence/workstreams/vision/test_hud_score.py",
    "tft-intelligence/workstreams/ontology/test_ontology.py",
    "tft-intelligence/workstreams/quality/test_quality.py",
    "tft-intelligence/workstreams/schema/test_agent.py",
    "tft-intelligence/workstreams/schema/test_tftdb.py",
    "tft-progress/test_evaluate_gate.py",
    "tft-progress/test_evaluate_gate_v2.py",
    "tft-progress/test_evaluate_gate_v21.py",
    "tft-progress/test_evaluate_gate_v22.py",
    "tft-vnext-train/still-evidence-atlas/test_still_evidence.py",
    "tft-vision-next/data-program/test_plan.py",
    "tft-vnext-train/current-set19-identity/test_evidence_boundaries.py",
    "tft-vnext-train/modern-hud-qa/code/test_audit_contract.py",
)
VISION = (
    "tft-intelligence/workstreams/vision/test_ocr_cache.py",
    "tft-intelligence/workstreams/vision/test_board_grid.py",
    "tft-intelligence/workstreams/vision/test_icon_search.py",
    "tft-intelligence/workstreams/vision/test_calibrated_fields.py",
    "tft-progress/test_hud_benchmark_contract_v1.py",
    "tft-progress/test_local_hud_benchmark.py",
    "tft-progress/test_local_hud_benchmark_v2.py",
    "tft-progress/test_local_hud_benchmark_v22.py",
    "tft-vnext-train/entity-localization/native-body-v3/code/test_replay.py",
    "tft-vnext-train/first-video-diagnostic/test_video_hud_bench.py",
    "tft-vnext-train/temporal-roi-v6/test_roi_artifacts.py",
    "tft-vnext-train/runtime-demo/test_runtime.py",
    "tft-public-footage/integration-qa/code/test_contracts.py",
    "tft-vnext-train/entity-localization/modern-qa/code/test_benchmark_modern.py",
    "tft-vnext-train/temporal-roi-v6/test_roi.py",
)
VIDEO = (
    "tft-intelligence/workstreams/vision/test_hud_ocr.py",
    "tft-intelligence/workstreams/vision/test_calibration_demo.py",
    "tft-intelligence/workstreams/vision/test_vision.py",
    "tft-intelligence/workstreams/vision/test_integration.py",
    "tft-intelligence/workstreams/vision/test_grant_pipeline.py",
    "tft-vnext-train/temporal-filter/integration/test_adapter.py",
)


def run(script, *args, capture=False):
    # Each experiment uses local module names. Keep their imports isolated.
    path = ROOT / script
    print(f"\nRunning {path.name} in {path.parent.name}", flush=True)
    return subprocess.run(
        [sys.executable, "-B", "-E", "-X", "utf8", str(path), *args],
        cwd=path.parent, check=True, stdout=subprocess.PIPE if capture else None,
    ).stdout


def check_identity():
    # The original research script writes its results beside the source file.
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in (
            "candidate_evidence.py", "test_candidate_evidence.py", "TRAIT-CATALOG.json",
            "PATCH-LANGUAGE-ALIASES.json", "3D-REFERENCE-CATALOG.json",
        ):
            shutil.copyfile(IDENTITY / name, work / name)
        run(work / "test_candidate_evidence.py", capture=True)
        name = "PUBLIC-EVIDENCE-CONTRACT-AGGREGATE.json"
        expected = json.loads((IDENTITY / name).read_text(encoding="utf-8"))
        actual = json.loads((work / name).read_text(encoding="utf-8"))
        if actual != expected or actual.get("all_passed") is not True:
            raise ValueError("identity contracts differ from the published aggregate")
        print(f"Matched {actual['total_assertion_cases']:,} synthetic evidence cases.")


def check_demo():
    data = run("tft-vnext-train/runtime-demo/ocr_runtime.py", "demo", capture=True)
    records = json.loads(data)["records"]
    expected = ["phase.round_raw", "lobby.level", "economy.gold", "economy.gold"]
    if [r["field"] for r in records] != expected:
        raise ValueError("unexpected synthetic demo fields")
    for row in records:
        if (row["source_class"] != "synthetic_demo" or row["candidate_only"] is not True
                or row["confirmed_gameplay"] is not False):
            raise ValueError("synthetic output must stay candidate-only")
        print(f"  {row['field']} ({row['generated_example_text']}) -> {json.dumps(row['value'])}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--video", action="store_true", help="also run FFmpeg and Tesseract replay tests")
    mode.add_argument("--core", action="store_true", help="only standard-library checks")
    args = parser.parse_args()
    try:
        for path in CORE:
            run(path)
        check_identity()
        if not args.core:
            for path in VISION:
                run(path)
            check_demo()
        if args.video:
            for path in VIDEO:
                run(path)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Public checks failed: {exc}")
    print("\nPublic checks passed.")


if __name__ == "__main__":
    main()
