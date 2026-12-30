"""Exact-compute regression and full-frame warm timing; no labels or held-out inputs."""
from pathlib import Path
import hashlib,json,math,time
import numpy as np
from PIL import Image
import roi_panel_guarded_predictor as new
import coin_guarded_predictor as old
from geometry import panel_candidates as old_panel
P=Path(__file__).resolve().parent;W=P.parents[1];D=W/'tft-vnext-train/modern-hud-qa/private';S=W/'tft-vnext-train/modern-global-acquisition/private'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stats(a):return {'n':len(a),'p50':round(float(np.median(a)),3),'p95_nearest_rank':round(float(sorted(a)[math.ceil(.95*len(a))-1]),3)}
def main():
    assert sha(P/'roi_panel_guarded_predictor.py')=='7c4c4130bfd294b0ff07f244c0dd5409fb04f71df93963cd362dee36313ff046'
    out={}
    for label,split in [('development','highres-live-split-freeze.json'),('staged','official-staged-split-freeze.json')]:
        rows=json.loads((D/split).read_text())['rows'];rows=[r for r in rows if r['partition']=='development'] if label=='development' else rows
        assert len(rows)=={'development':9,'staged':16}[label];ims=[]
        for r in rows:
            p=S/r['local_name']
            if not p.is_file():p=next(x for x in (W/'tft-vnext-train').glob('**/'+r['local_name']) if x.is_file() and sha(x)==r['source_sha256'])
            assert sha(p)==r['source_sha256'];ims.append(Image.open(p).convert('RGB'))
        panel_times={'whole':[],'roi':[]};times={'v34':[],'v35':[]}
        panel_fns={'whole':old_panel,'roi':new.panel_candidates_roi};fns={'v34':old.predict,'v35':new.predict}
        for idx,im in enumerate(ims):
            assert old_panel(im)==new.panel_candidates_roi(im)
            o=old.predict(im);z=new.predict(im);assert o['fields']==z['fields'] and o['panel_geometry_evidence']==z['panel_geometry_evidence'] and z['panel_eligible']==o['panel_eligible']
        for j in range(5):
            for i,im in enumerate(ims):
                rev=(i+j)%2
                for fns2,tt in ((panel_fns,panel_times),(fns,times)):
                    for k in list(fns2)[::-1] if rev else fns2:
                        t=time.perf_counter_ns();fns2[k](im);tt[k].append((time.perf_counter_ns()-t)/1e6)
        out[label]=dict(unique_inputs=len(ims),exact_all_four_panel_records=len(ims),exact_all_fields_including_attempts=len(ims),panel_ms={k:stats(a) for k,a in panel_times.items()},full_frame_ms={k:stats(a) for k,a in times.items()})
    print(json.dumps(dict(scope='Exact panel arithmetic optimization only, no model/threshold change, checked on prior live-development and staged frames only. Timing includes same complete diagnostic input work. No held-out or new creator frames consumed. CPU timings vary with host load.',candidate_code_sha256=sha(P/'roi_panel_guarded_predictor.py'),results=out),indent=2))
if __name__=='__main__':main()
