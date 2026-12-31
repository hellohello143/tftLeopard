"""Run the offline extractor and evidence store on a generated, silent test clip."""
import argparse
from contextlib import closing
import json
import importlib.util
from pathlib import Path
import shutil
import sys
import tempfile

from pipeline import run
from tracklets import track
from vision import jsonout, sha

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "acquisition"))
from ingest import connect, register


def write_json(path, value):
    with path.open("x", encoding="utf-8") as output:
        json.dump(value, output, indent=2, allow_nan=False)
        output.write("\n")


def prepare_inputs(root: Path) -> Path:
    """Create all source-bound inputs together. Never accept external media."""
    folder = root / "fixture"
    folder.mkdir()
    # The schema package also ships a make_fixture.py on the import path.
    spec = importlib.util.spec_from_file_location("vision_fixture", HERE / "make_fixture.py")
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)
    generator.generate(folder)
    media = folder / "fixture.mkv"
    profile = folder / "calibration.json"
    config = json.loads(profile.read_text(encoding="utf-8"))
    if config["source_class"] != "synthetic_fixture" or config["asset_sha256"] != sha(media):
        raise ValueError("generated calibration does not match the synthetic clip")

    # FFmpeg can assign a different container ID on each run. Bind only the
    # clip generated above to the repository's synthetic declaration.
    declaration = HERE / "fixture" / "permission.txt"
    grant = json.loads((HERE / "fixture" / "grant.json").read_text(encoding="utf-8"))
    if (grant["dataset_class"] != "synthetic_fixture" or grant["basis"] != "synthetic_fixture"
            or grant["scopes"]["train"] or grant["scopes"]["redistribute_media"]):
        raise ValueError("expected a local synthetic test grant")
    shutil.copyfile(declaration, folder / "permission.txt")
    grant["media_sha256"] = config["asset_sha256"]
    write_json(folder / "grant.json", grant)

    spans = []
    for segment in config["segments"]:
        start = segment["start_us"] // 1000
        end = segment["end_us"] // 1000
        spans.append({
            "segment_id": segment["segment_id"], "view": "unknown",
            "alignment": "confirmed", "src_start_ms": start, "src_end_ms": end,
            "game_start_ms": start, "game_end_ms": end,
        })
    write_json(folder / "mapping.json", {
        "source_sha256": grant["media_sha256"], "calibration_sha256": sha(profile),
        "dataset_class": "synthetic", "rights": "permission", "rights_reviewed": True,
        "rights_note": "Original generated shapes and text for local tests only.",
        "locator": "fixture/fixture.mkv", "canonical_game_key": "synthetic-vfr-demo",
        "patch": {"set_id": "fixture", "game_version": "synthetic", "queue": "demo", "locale": "en"},
        "split_group": grant["family_key"], "clock_definition": "Elapsed from first displayed PTS",
        "spans": spans,
    })
    return folder


def run_demo(root: Path) -> dict:
    return extract_inputs(root, prepare_inputs(root))


def extract_inputs(root: Path, folder: Path) -> dict:
    """Register the generated fixture and build its evidence and sparse tracks."""
    registry = root / "registry.sqlite"
    media = folder / "fixture.mkv"
    with closing(connect(registry)) as db:
        receipt = register(db, media, folder / "grant.json", folder / "permission.txt")
    results = root / "results"
    report = run(
        media, registry, receipt["grant_id"], folder / "calibration.json",
        folder / "mapping.json", results, interval=0.04, allow_fixtures=True,
    )
    with (results / "observations.jsonl").open(encoding="utf-8") as source:
        frames = [json.loads(line) for line in source]
    chains = track(frames)
    with (results / "tracklets.jsonl").open("x", encoding="utf-8") as output:
        for chain in chains:
            output.write(jsonout(chain) + "\n")

    return {
        "dataset_class": report["dataset_class"],
        "samples": report["decoded_samples"],
        "observations": report["counts"]["facts"],
        "evidence_chains": len(chains),
        "timeline": [
            {
                "elapsed_ms": row["elapsed_us"] / 1000,
                "view": row["view"],
                "candidates": {
                    obs["field"]: obs["value"] for obs in row["observations"]
                    if obs["status"] == "machine_candidate"
                },
                "withheld": {
                    obs["field"]: obs["reason"] for obs in row["observations"]
                    if obs["status"] != "machine_candidate"
                },
            }
            for row in frames
        ],
    }


def demo_cli(run_example, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--out", type=Path, help="Keep the clip, registry and results in a new directory")
    args = parser.parse_args()
    missing = [tool for tool in ("ffmpeg", "ffprobe", "tesseract") if not shutil.which(tool)]
    if missing:
        parser.error("missing executables: " + ", ".join(missing))
    if args.out is not None and args.out.exists():
        parser.error(f"output already exists: {args.out}")
    with tempfile.TemporaryDirectory(dir=args.out.parent if args.out else None) as temp:
        work = Path(temp) / "demo"
        work.mkdir()
        summary = run_example(work)
        if args.out is not None:
            work.rename(args.out)
    print(json.dumps(summary, indent=2, allow_nan=False))


def main():
    demo_cli(run_demo, __doc__)


if __name__ == "__main__":
    main()
