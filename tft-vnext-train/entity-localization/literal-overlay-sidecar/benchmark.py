"""Smoke-timing complete file -> geometry -> literal OCR -> JSON serialization (dev only)."""
import sys,json,time,argparse,hashlib
from pathlib import Path
import numpy as np
from literal import run,geometry,P
from jsonschema import Draft202012Validator
sys.path.insert(0,str(P.parent/'pretrained-ocr'));from probe import Reader
def runbench(rows,root,repeat=6):
    st=time.perf_counter();r=Reader();startup=(time.perf_counter()-st)*1000;wall=[];count=nonempty=0
    valid=Draft202012Validator(json.loads(Path(__file__).with_name('sidecar.schema.json').read_text()))
    for row in rows:
        p=root/row['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'];first=None
        for j in range(repeat+1):
            t=time.perf_counter();data=p.read_bytes();geo=geometry(data,row['scene']);aa=run(data,geo,row.get('locale','und'),r,32);out=''.join(json.dumps(z,ensure_ascii=False,allow_nan=False)+'\n' for z in aa);ms=(time.perf_counter()-t)*1000
            for record in aa:valid.validate(record);assert record['value'] is None and record['status']=='unknown'
            if j==0:first=out;count+=len(aa);nonempty+=sum(x['candidate'] is not None for x in aa)
            else:assert first==out;wall.append(ms)
    return dict(scope='Older previously observed dev frames plus one scene-unknown negative; complete path includes local file read, decode, geometry, OCR, JSONL string serialization, excludes one-time model startup and subsequent schema validation. No truth or candidate accuracy measured, no per-image text exported. All produced records validated separately.',frames=len(rows),literal_records_per_single_pass=count,nonempty_unverified_candidates=nonempty,known_state_records=0,stable_repeats=True,warmed_calls=len(wall),one_time_reader_init_ms=round(startup,1),full_path_p50_ms=round(float(np.median(wall)),1),full_path_p95_ms=round(float(np.percentile(wall,95)),1))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('source_root',type=Path);a=p.parse_args();print(json.dumps(runbench(json.loads(a.manifest.read_text()),a.source_root),indent=2))
