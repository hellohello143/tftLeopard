import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from PIL import Image
from routing import evidence
def score(p,root):
    doc=json.loads(p.read_text()); assert hashlib.sha256(Path(__file__).with_name("routing.py").read_bytes()).hexdigest()==doc["rule_sha256"]; rows=doc["rows"]; counts={}; ms=[];matchgroups={}
    for r in rows:
        src=root/r["file"];assert hashlib.sha256(src.read_bytes()).hexdigest()==r["sha256"]
        t=time.perf_counter()
        with Image.open(src) as im: q=evidence(im)
        ms.append((time.perf_counter()-t)*1000)
        label=r["reviewed_phase"]; hit=int(q["candidate_phase"]!="unknown"); a=counts.setdefault(label,[0,0]);a[hit]+=1
        matchgroups.setdefault(label,set()).add(r["group"])
    return dict(rule="At least four ranked, distributed eye-badge candidates spanning >=12% frame width and >=7% frame height. Threshold predeclared; only suggests manual review, never asserts game state or phase.",frames=len(rows),distinct_source_video_groups=len(set(r["group"] for r in rows)),review_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),counts={k:dict(abstained=a[0],suggested_offer_badge_field=a[1],source_video_groups=len(matchgroups[k])) for k,a in counts.items()},decode_plus_evidence_ms=dict(samples=len(ms),p50=round(float(np.median(ms)),1),p95=round(float(np.percentile(ms,95)),1)),scope="Excludes the eight known source creators previously used for badge-localization development and holdout evaluation; visual adjudication before phase predictions, incomplete convenience sample and limited positive count. This is not a general phase classifier.")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("manifest",type=Path);ap.add_argument("root",type=Path);a=ap.parse_args();print(json.dumps(score(a.manifest,a.root),indent=2))
