"""Aggregate-only benchmark of planner decisions against four installed exports; no terminal queries."""
import argparse
import json
import time
from preflight import STOCKPILE, plan
from pathlib import Path
ALL = {"ranked2020","ranked2022","set4_2021","set65_2022"}
Q = {"grain":"terminal_variant","purpose":"retrospective_local_coverage","fields":["traits_raw"]}
CASES = [
    ("common_field", {}, ALL),
    ("only_one_typed_adapter",{"fields":["level","augments_raw"]},{"set65_2022"}),
    ("no_cross_corpus_join",{"fields":["chosen_trait","augments_raw"]},set()),
    ("reported_patch",{"patch":{"mode":"source_reported","value":"10.25"}},{"set4_2021"}),
    ("exact_source_build",{"patch":{"mode":"filename_build","value":"12.23"}},{"ranked2022"}),
    ("cross_facet_reject",{"patch":{"mode":"filename_build","value":"12.23"},
                           "region":{"mode":"publisher_scope","value":"EUW"}},set()),
    ("verified_patch",{"patch":{"mode":"verified_game_patch","value":"12.23"}},set()),
    ("verified_region",{"region":{"mode":"verified_match_region","value":"EUW"}},set()),
    ("verified_game_grain",{"grain":"unique_match"},set()),
    ("not_a_decision_feature",{"purpose":"decision_time"},set()),
    ("not_a_training_grant",{"purpose":"model_training"},set()),
    ("not_a_publication_grant",{"purpose":"redistribution"},set()),
]
def benchmark(root):
    accepted = 0
    start = time.monotonic()
    for case, delta, expected in CASES:
        out = plan(root, Q | delta)
        if {r["corpus"] for r in out["candidates"] if r["status"]=="queryable_if_authorized"} != expected:
            raise RuntimeError("unexpected plan: "+case)
        if any(r["source"] is None for r in out["candidates"]): raise RuntimeError("metadata unavailable")
        accepted += len(expected)
    return {"benchmark":"four local terminal exports; schema and metadata only",
            "cases":len(CASES),"corpus_decisions":len(CASES)*4,"accepted":accepted,
            "rejected":len(CASES)*4-accepted,"terminal_rows_read":0,"local_coverage_queries_executed":0,
            "case_sweep_wall_ms":round((time.monotonic()-start)*1000,2)}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,default=STOCKPILE)
    print(json.dumps(benchmark(ap.parse_args().root),indent=2))
