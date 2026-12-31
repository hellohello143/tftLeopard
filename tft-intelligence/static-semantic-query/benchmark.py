"""Aggregate-only local exact static catalog coverage and timing."""
from pathlib import Path
import argparse,json,math,statistics,time
from query import ROOT,STATIC_PATH,STATIC_MANIFEST,ITEM_PATH,ITEM_MANIFEST,sha,run
CASES=[
 ("current_candidate_champion_cost_3","16.24.1","champion",{"cost":3}),
 ("older_snapshot_champion_cost_3","14.24.1","champion",{"cost":3}),
 ("current_candidate_trait_coverage","16.24.1","trait",{}),
 ("current_candidate_provider_items","16.24.1","item",{}),
 ("older_snapshot_provider_items","14.24.1","item",{}),
 ("current_candidate_unlock_field_not_in_combat","16.24.1","unlockable",{"fieldInCombat":False}),
 ("current_candidate_stage_2_static_definition","16.24.1","stage-round-data",{"stage":2}),
 ("exact_adjacent_version_unavailable","16.24.2","champion",{}),
]
def benchmark(root,db,repeats):
    rows=[]
    for name,v,k,filters in CASES:
        q={"scope":"static_provider_reference_only","version":v,"locale":"en_US","kind":k,"filters":filters,"mode":"coverage","offset":0,"limit":20}
        manifest=(root/(ITEM_MANIFEST if k=="item" else STATIC_MANIFEST));derived=(root/(ITEM_PATH if k=="item" else STATIC_PATH))
        mh=sha(manifest.read_bytes());rh=sha(derived.read_bytes())
        measurements=[];first=None
        for _ in range(repeats):
            start=time.perf_counter_ns()
            r=run(q,root=root,db=db,manifest_sha=mh,row_sha=rh)
            measurements.append((time.perf_counter_ns()-start)/1e6)
            assert "local_definition_rows" not in r
            if first is None:first=r
            else:assert first==r
        rows.append({"case":name,"request":q,"aggregate":first,"repeat_count":len(measurements),
                     "wall_p50_ms":round(statistics.median(measurements),4),"wall_p95_ms":round(sorted(measurements)[math.ceil(len(measurements)*.95)-1],4)})
    return {"scope":"local pinned derived static metadata and catalog equality only","cases":rows,"current_gameplay_measured":False,
            "rights_verified":False,"local_rows_exported":False,"terminal_payloads_read":False,"source_http_bytes_revalidated":False,
            "note":"Wall time includes local checksum/row parse/catalog selection/parity/filtering, repeated warm filesystem checks; no model or network timing."}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=ROOT);p.add_argument("--db",type=Path,default=ROOT/"catalog.sqlite");p.add_argument("--repeats",type=int,default=10);a=p.parse_args()
    if not 1<=a.repeats<=100:p.error("repeats must be 1–100")
    print(json.dumps(benchmark(a.root,a.db,a.repeats),indent=2,allow_nan=False))
