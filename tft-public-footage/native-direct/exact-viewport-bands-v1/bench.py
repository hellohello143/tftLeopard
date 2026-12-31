"""Read-only exact parity/timing on one explicitly approved retained 2x still.
Caller supplies exact source digest; no truth, private per-frame results or media exported."""
import hashlib,sys,statistics,math,time,platform,json,argparse
from pathlib import Path
from io import BytesIO
from PIL import Image,__version__ as PIL_VERSION
from viewport_bands import paired

def run(src,sha,repeats):
    if repeats<2:raise ValueError("require repeated balanced timing")
    raw=src.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("source hash mismatch")
    with Image.open(BytesIO(raw)) as frame:
        if frame.size!=(2560,1440) or getattr(frame,'n_frames',1)!=1:raise ValueError("expected single 2560x1440 diagnostic still")
        im=frame.convert("RGB")
    if PIL_VERSION!="13.0.0":raise ValueError("requires verified Pillow for optimized route")
    funcs=paired()
    def sig(z):return {k:v for k,v in z.items() if k!="elapsed_ms"}
    ref=sig(funcs[0](im))
    if ref["source_route"].get("source_viewport_xyxy")!=[0,0,2560,1440]:raise ValueError("exact complete source required")
    if sig(funcs[1](im))!=ref:raise RuntimeError("prewarm parity failed")
    if sig(funcs[1](im,[0,0,2560,1440]))!=sig(funcs[0](im,[0,0,2560,1440])):raise RuntimeError("declared full viewport parity failed")
    times=[[],[]]
    for j in range(repeats):
        for arm in (j%2,1-(j%2)):
            t=time.perf_counter_ns();z=funcs[arm](im);dt=(time.perf_counter_ns()-t)*1e-6
            if sig(z)!=ref:raise RuntimeError("full output parity failed")
            times[arm].append(dt)
    def stats(a):return dict(n=len(a),p50_ms=round(statistics.median(a),3),p95_nearest_rank_ms=round(sorted(a)[math.ceil(.95*len(a))-1],3))
    return dict(scope="single previously-retained 2x diagnostic; engineering parity only, no new source or accuracy test",native_size=[2560,1440],normalized_model_size=[1280,720],source_count=1,exact_full_nested_nontiming_output=True,declared_and_automatic_route_parity=True,order="interleaved alternating",warm_full_frame_cpu_excluding_decode=True,baseline=stats(times[0]),candidate=stats(times[1]),pillow=PIL_VERSION,numpy=__import__('numpy').__version__,python=platform.python_version(),architecture=platform.machine(),qualified=False)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("--sha256",required=True);p.add_argument("--repeats",type=int,default=24);a=p.parse_args();print(json.dumps(run(a.source,a.sha256,a.repeats),indent=2))
