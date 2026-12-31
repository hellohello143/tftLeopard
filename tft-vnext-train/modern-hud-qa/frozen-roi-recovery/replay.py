"""Read-only local paired oracle-ROI diagnostic; exports no screenshots or row-level truth."""
import collections
import hashlib
import json
import sys
import time
from pathlib import Path

from PIL import Image, __version__ as pil_version

HERE = Path(__file__).resolve().parent
TRAIN = HERE.parents[1]
ACQ = TRAIN/'modern-global-acquisition'
OCR = TRAIN/'pretrained-ocr'
PINS = {
    "manifest": ("PRIVATE-editorial-dec31-manifest.json", "081ecb0d13a776409b6fde0486f09b32e8f9556c73173ef015e222475cce7af8"),
    "native": ("PRIVATE-editorial-dec31-blind-manual-v1.json", "fd2c1722b67c7e9464e72d5ca9f90e408b715d008f41fc54e55a088bf6ea0988"),
    "transform": ("PRIVATE-editorial-dec31-transform-visibility-v1.json", "7af78552273e99a0c3ca02d92a20841544ede7a5c2ff9fd5fe607bfe06274137"),
    "baseline": ("PRIVATE-editorial-dec31-default-predictions-v1.json", "67ebfec88abf63200519ce979e9ac531d676ab274b7749d1c04eb4fe32d90189"),
}
OCR_PINS = {
    "probe.py": "4e64ebfa2af2a14ff241c8e958206ce8ee131859f1af0e7c23c2cf67b7e8dea5",
    "adapter.py": "e7aad85cf9817768874401773549787037bdf1800eb3d93fef7c0e83808d16ff",
    "adapter_fixed085.py": "f160b1826c52e4b11a29e43e934645d4e1e578eec694921b1abf2c0f632d0fbc",
    "PP-OCRv6_rec_tiny.onnx": "e16e242de5937ad92609223f19bc2aff3727ee40b095f996907c24749bad251b",
}
FIELDS = {"stage":"phase.round_raw", "level":"lobby.level", "gold":"economy.gold"}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pinned(path, digest):
    b = path.read_bytes()
    if sha(b) != digest:
        raise ValueError("mismatching frozen input: " + path.name)
    return b

def unique(rows, k):
    d = {r[k]:r for r in rows}
    if len(rows)!=4 or len(d)!=4:
        raise ValueError("expected four unique images")
    return d

def box(v):
    if not (len(v)==4 and all(type(i) is int for i in v) and 0<=v[0]<v[2]<=640 and 0<=v[1]<v[3]<=360):
        raise ValueError("invalid frozen ROI")
    return tuple(v)

def verdict(pred, ref):
    if ref["status"]=="hidden" and ref["value"] is None:
        return "hidden_withheld" if pred is None else "hidden_false_candidate"
    if ref["status"]!="visible" or ref["value"] is None:
        raise ValueError("unexpected protected reference")
    if pred is None: return "visible_abstain"
    return "exact" if type(pred) is type(ref["value"]) and pred==ref["value"] else "visible_wrong"

def run():
    if pil_version!="13.0.0": raise ValueError("resampler must match prefreeze")
    for name,h in OCR_PINS.items(): pinned(OCR/name,h)
    docs={k:json.loads(pinned(ACQ/name,h)) for k,(name,h) in PINS.items()}
    if docs['transform']['raw_label_sha256']!=PINS['native'][1]: raise ValueError("broken transform lineage")
    manifest=unique(docs["manifest"]["new_sources"],"content_sha256")
    tr=unique(docs["transform"]["frames"],"source_sha256")
    base=unique(docs["baseline"]["results"],"source_sha256")
    src=unique(docs["native"]["frames"],"sha256")
    if not manifest.keys()==tr.keys()==base.keys()==src.keys(): raise ValueError("unpaired cohort")
    root=(ACQ/'private').resolve()
    crops={}
    for h,row in manifest.items():
        path=(root/row['file']).resolve()
        if not path.is_relative_to(root) or not path.is_file(): raise ValueError("bad image location")
        pinned(path,h)
        with Image.open(path) as z:
            if z.size!=(1024,576): raise ValueError("not original delivered dimensions")
            im=z.convert("RGB").resize((640,360),Image.Resampling.LANCZOS)
        if sha(im.tobytes())!=tr[h]["transformed_rgb_sha256"] or tr[h]["transformed_rgb_sha256"]!=base[h]["transformed_rgb_sha256"]: raise ValueError("not same raster")
        for f in FIELDS:
            r=tr[h]["hud"][f]
            if r["transform_visibility_manually_confirmed"] is not True: raise ValueError("missing frozen review")
            crops[h,f]=im.crop(box(r["roi_xyxy"]))
    # No visibility oracle: run every crop, including all hidden positions.
    # Fixed TH=.85 + >=2 agreeing views, no changed grammar, crop, or fallback.
    sys.path.insert(0,str(OCR))
    from adapter_fixed085 import predict_crop
    import adapter, probe
    if probe.ort.__version__!="1.23.2": raise ValueError("runtime mismatch")
    adapter.load()
    start=time.perf_counter()
    pred={k:predict_crop(c,FIELDS[k[1]])["value"] for k,c in crops.items()}
    elapsed=round((time.perf_counter()-start)*1000,3)
    by={m:{f:collections.Counter() for f in FIELDS} for m in ("baseline","manual_roi")}
    pairs=collections.Counter()
    for (h,f),p in pred.items():
        truth=tr[h]["hud"][f]
        orig=src[h]["hud"][f]
        if (truth['status'],truth['value'])!=(orig['status'],orig['value']): raise ValueError("mismatching source labels")
        a=verdict(base[h]["transformed"]["fields"][FIELDS[f]]["value"],truth)
        b=verdict(p,truth)
        by["baseline"][f][a]+=1;by["manual_roi"][f][b]+=1
        pairs[a+" -> "+b]+=1
    return {"scope":"Four disclosed prelaunch 2026 publisher stills, one source group; oracle localization, NOT current live/qualifying or training. Not causal: recognizer pipeline changes along with field rectangles.","visible":9,"hidden":3,"by_field":by,"paired_transitions":dict(pairs),"recognition_wall_ms_all_12":elapsed,"timing_context":"one sequential run, excludes preprocessing/loading, not end-to-end or steady-state","publish_row_data":False,"default_changed":False,"n_source1024_runs":0}
if __name__=="__main__":
    print(json.dumps(run(),indent=2))
