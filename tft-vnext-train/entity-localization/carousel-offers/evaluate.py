"""Private-manifest evaluator: only emits aggregate numbers."""
import argparse, hashlib, json, time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from PIL import Image
from offer_badges import locate,VERSION

def matches(refs,dets,tol):
    if not refs or not dets:return 0
    ds=np.linalg.norm(np.array(refs)[:,None,:]-np.array(dets)[None,:,:],axis=2)
    cost=np.where(ds<=tol,ds/(tol+1),1000)
    rid,cid=linear_sum_assignment(cost)
    return int(np.sum(ds[rid,cid]<=tol))
def evaluate(manifest,root):
    labels=json.loads(Path(manifest).read_text()); tally={k:dict(selected_reference=0,proposals=0,matched=0) for k in [8,16,32]};ms=[];coverage=[];files=[]
    for row in labels["rows"]:
        p=root/row["file"]; assert hashlib.sha256(p.read_bytes()).hexdigest()==row["source_sha256"]; files.append(p)
        refs=[v["point_xy_px"] for v in row["selected_positive_badges"]]; det=None
        for rep in range(4):
            t=time.perf_counter()
            with Image.open(p) as im: out=locate(im,scene=row["phase"],top_k=32)
            dt=(time.perf_counter()-t)*1000
            if rep: ms.append(dt)
            assert det is None or out==det;det=out
        det=[v["point_xy_px"] for v in det]
        for k,res in tally.items():
            res["selected_reference"]+=len(refs);res["proposals"]+=len(det[:k]);res["matched"]+=matches(refs,det[:k],8)
        coverage.append([matches(refs,det,8),len(refs)])
    for res in tally.values():
        m=res["matched"];r=res["selected_reference"];q=res["proposals"]
        res.update(selected_positive_recall=round(m/r,4),missed=r-m,unmatched_to_partial_references=q-m)
    return dict(version=VERSION,frame_count=len(files),distinct_source_groups=len({r['group'] for r in labels['rows']}),distinct_creators=len({r['creator'] for r in labels['rows']}),pre_prediction_reference_sha256=hashlib.sha256(Path(manifest).read_bytes()).hexdigest(),evaluation="One-to-one upper carousel UI badge center match within 8px at original 1280x720, selected visible positives only. Not exhaustive, no precision/identity/holder/occupancy or scene detection claims.",results_by_top_k=tally,per_source_counts_only=coverage,decode_plus_locator_latency_ms=dict(samples=len(ms),p50=round(float(np.median(ms)),1),p95=round(float(np.percentile(ms,95)),1)))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("manifest");p.add_argument("source_root",type=Path);a=p.parse_args();print(json.dumps(evaluate(a.manifest,a.source_root),indent=2))
