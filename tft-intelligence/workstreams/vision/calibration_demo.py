"""Compare fixed crops and bounded search on the generated geometric fixture."""
import copy
import json

from replay_demo import demo_cli, prepare_inputs, extract_inputs
from vision import decode, sha

EXPECTED_BOX = [448, 74, 512, 138]


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def shifted_rect():
    # Pixel interiors avoid rounding a calibrated boundary into an extra pixel.
    return [(444 + .001) / 640, (74 - 20 + .001) / 360,
            (508 - .001) / 640, (138 - 20 - .001) / 360]


def run_demo(root):
    folder = prepare_inputs(root)
    profile = folder / "calibration.json"
    config = json.loads(profile.read_text(encoding="utf-8"))
    for segment in config["segments"]:
        counter, shape, board = segment["fields"]
        counter["preprocess"] = "hud"
        shape.update(rect=shifted_rect(), search_radius_px=5, min_score=.99)
        segment["fields"] = [counter, shape]
        x0, y0, x1, y1 = board["rect"]
        segment["board_grid"] = {
            "prefix": "board", "rows": 4, "cols": 7,
            "corners": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
        }
    write_json(profile, config)
    mapping = folder / "mapping.json"
    mapped = json.loads(mapping.read_text(encoding="utf-8"))
    mapped["calibration_sha256"] = sha(profile)
    write_json(mapping, mapped)

    # The baseline uses the same clip, references, shifted box and thresholds.
    # Only the search is disabled. Other fields are omitted for efficiency.
    baseline = copy.deepcopy(config)
    for segment in baseline["segments"]:
        shape = segment["fields"][1]
        shape.pop("search_radius_px")
        segment["fields"] = [shape]
        segment.pop("board_grid")
    baseline_path = folder / "fixed_crop.json"
    write_json(baseline_path, baseline)
    fixed = [o for row in decode(folder / "fixture.mkv", baseline_path, .04)
             for o in row["observations"] if o["field"] == "fixture.shape_id"]

    extract_inputs(root, folder)
    rows = [json.loads(line) for line in
            (root / "results/observations.jsonl").read_text().splitlines()]
    shapes = [o for row in rows for o in row["observations"]
              if o["field"] == "fixture.shape_id"]
    counters = [o for row in rows for o in row["observations"]
                if o["field"] == "fixture.counter_text"]
    cells = [o for row in rows for o in row["observations"]
             if o["field"].startswith("board.")]
    truth = json.loads((folder / "ground_truth.json").read_text())
    expected_ids = [r["shape_id"] for r in truth if r["shape_id"] is not None]

    def metrics(observations):
        visible = [o for o in observations if o["status"] == "machine_candidate"]
        return {
            "candidates": len(visible),
            "correct_ids_in_order": [o["value"] for o in visible] == expected_ids,
            "exact_localizations": sum(o["bbox_xyxy_px"] == EXPECTED_BOX for o in visible),
            "withheld": len(observations) - len(visible),
        }

    searched = next((o for o in shapes if o["status"] == "machine_candidate"), None)
    return {
        "dataset": "generated geometric fixture",
        "samples": len(rows),
        "expected_shape_box_xyxy_px": EXPECTED_BOX,
        "fixed_crop": metrics(fixed),
        "bounded_search": metrics(shapes),
        "search_evidence": {k: searched[k] for k in (
            "bbox_xyxy_px", "roi_rgb_sha256", "search_window_xyxy_px",
            "search_rgb_sha256", "reference_assets_sha256")} if searched else None,
        "withheld_counters": [o["reason"] for o in counters if o["status"] != "machine_candidate"],
        "board": {
            "distinct_cells": len({o["field"] for o in cells}),
            "observations": len(cells),
            "unknown": sum(o["status"] == "unknown" for o in cells),
            "reasons": sorted({o["reason"] for o in cells if o["reason"]}),
        },
    }


if __name__ == "__main__":
    demo_cli(run_demo, __doc__)
