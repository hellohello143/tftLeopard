"""Measured local warmed cost proxies on generated synthetic geometry only.
No actual game/source pixels, no detection accuracy claims."""
import json,subprocess,sys,os,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ENV=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",LOKY_MAX_CPU_COUNT="1")
UNIT="""import time,json,numpy as np
from synthetic import draw_scene
from localize import detect
from weights import load
model,cut=load('weights.npz')
crops=[]
for i in range(20):
 im,units=draw_scene(2200000+i,'challenge')
 for u in units[:3]:
  b=u['marker_xyxy'];cx=int((b[0]+b[2])/2);cy=int((b[1]+b[3])/2)
  x=max(0,min(im.shape[1]-160,cx-80));y=max(0,min(im.shape[0]-160,cy-35))
  crops.append(im[y:y+160,x:x+160].copy())
for c in crops[:4]:detect(c,model,cut)
dur=[]
for c in crops:
 t=time.perf_counter();detect(c,model,cut);dur.append((time.perf_counter()-t)*1000)
print(json.dumps(dict(n=len(dur),median_ms=float(np.median(dur)),p95_ms=float(np.percentile(dur,95)))))
"""
ITEM="""import time,json,numpy as np
from item_synthetic import draw_scene
from item_localize import predict_one
from weights import load
m,cut=load('items_weights.npz')
pairs=[]
for i in range(20):
 im,hints=draw_scene(2300000+i,'challenge')
 pairs.extend((im,h) for h in hints[:3])
for a,h in pairs[:4]:predict_one(a,h,m,cut)
dur=[]
for a,h in pairs:
 t=time.perf_counter();predict_one(a,h,m,cut);dur.append((time.perf_counter()-t)*1000)
print(json.dumps(dict(n=len(dur),median_ms=float(np.median(dur)),p95_ms=float(np.percentile(dur,95)))))
"""
def run(code,cwd):return json.loads(subprocess.check_output([sys.executable,"-B","-c",code],cwd=cwd,env=ENV,text=True))
def main():
    unitroot=ROOT/"entity-localization/v2";itemroot=ROOT/"item-localization"
    unit=run(UNIT,unitroot);item=run(ITEM,itemroot)
    hudpath=ROOT/"ocr-resolution-robust/manual-crop-latency.json";hud=json.loads(hudpath.read_text())
    ident=ROOT/"current-set19-identity/PUBLIC-README.md"
    # Existing documented aggregate is p95 not median; explicit conservative
    # planning proxy, not measured real board identity cost.
    actual={"scope":"prelocalized synthetic crop/hint recognition proxies; ignores decode, visibility, full-board discovery, actual catalog identity and hardware variation",
            "thread_limit":1,"unit_slot":dict(unit,weight_sha256=sha(unitroot/"weights.npz"),scope="160x160 synthetic geometric marker crop candidate localizer, learned gate/body box; no real champion identity"),
            "item_slot":dict(item,weight_sha256=sha(itemroot/"items_weights.npz"),scope="one generated known geometry hint, learned state candidate; not item catalog identity or full discovery"),
            "hud":dict(p50_ms_three_native_crops=hud["p50_ms"],p95_ms_three_native_crops=hud["p95_ms"],source_sha256=sha(hudpath),per_roi_proxy_ms=hud["p50_ms"]/3,
                       scope="existing warmed predecoded native 1920x1080 manual ROI three OCR candidates, two threads, mean allocation not independently measured fields"),
            "shop_slot":{"proxy_ms":1.1,"source_sha256":sha(ident),"scope":"existing documented synthetic official-art pre-cropped Set19 retrieval p95 approximately 1.1ms, not actual unit detection"},
            "alternative_full_discovery":{"item_group_full_frame_p50_ms":262.2233074998803,"unit_group_full_frame_synthetic_shift_median_ms":215.367770499995,
                                           "scope":"existing candidate full-frame pipelines, cannot divide these into independent slot costs without profiling. Do not treat prelocalized budget as end-to-end."}}
    actual["cost_ms"]={"stage":actual["hud"]["per_roi_proxy_ms"],"level":actual["hud"]["per_roi_proxy_ms"],"gold":actual["hud"]["per_roi_proxy_ms"],
                       "item":item["median_ms"],"unit":unit["median_ms"],"shop":1.1}
    Path("cost-profile.json").write_text(json.dumps(actual,indent=2)+"\n");print(json.dumps(actual["cost_ms"]))
if __name__=="__main__":main()
