"""Offline source-safe baseline miss trace; same three previously disclosed misses, unchanged model."""
import collections
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from PIL import Image
D=Path(__file__).resolve().parent
TRAIN=D.parents[1]
F={"level":"lobby.level","stage":"phase.round_raw"}
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def classification(raw,score,truth):
    if raw is None:return "invalid_grammar"
    exact=type(raw) is type(truth) and raw==truth
    return ("correct_" if exact else "wrong_")+("below_gate" if score<.90 else "passes_gate")
def contained(q,r):
    return r[0]<=q[0]<q[2]<=r[2] and r[1]<=q[1]<q[3]<=r[3]
def run():
    oracle=module("oracle",D.parent/"frozen-roi-recovery/replay.py")
    prior=module("prior",D.parent/"editorial-resize-diagnostic/replay.py")
    prior.validate_pins()
    docs={k:json.loads(oracle.pinned(oracle.ACQ/name,h)) for k,(name,h) in oracle.PINS.items()}
    base=oracle.unique(docs["baseline"]["results"],"source_sha256")
    refs=oracle.unique(docs["transform"]["frames"],"source_sha256")
    sources=oracle.unique(docs["manifest"]["new_sources"],"content_sha256")
    assert set(base)==set(refs)==set(sources)
    sys.path.insert(0,str(prior.DIRECT))
    import lowres_source_v32_exact as low
    import predictor_v2 as recognizer
    low.configure()
    result=[];checked=collections.Counter()
    for h,p in base.items():
        s=prior.safe_source(oracle.ACQ/"private",sources[h]["file"]);oracle.pinned(s,h)
        with Image.open(s) as z:
            im=z.convert("RGB").resize((640,360),Image.Resampling.LANCZOS)
        if not oracle.sha(im.tobytes())==refs[h]["transformed_rgb_sha256"]==p["transformed_rgb_sha256"]:raise ValueError("raster mismatch")
        for k,f in F.items():
            truth=refs[h]["hud"][k];pred=p["transformed"]["fields"][f]
            if truth["status"]!="visible" or pred["value"] is not None:continue
            attempts=pred["attempts"]; reasons=collections.Counter(); n_covered=0;attempts_pass=0; correct_with_unconfirmed=0
            for a in attempts:
                b=a["roi"]; n_covered+=int(contained(b,truth["roi_xyxy"]))
                r=a["readback"];vs=r.get("views",r.get("digit_views"))
                if not vs or "whole_label_views" in r:raise ValueError("unsupported trace kind")
                last=None; passed=0
                for vi,v in enumerate(vs):
                    q=v["source_roi_xyxy"]
                    # local_views uses bilinear first, bicubic on same box only when first passed.
                    # rescue_digit starts a new bilinear group at its enlarged box.
                    mode=Image.Resampling.BICUBIC if q==last else Image.Resampling.BILINEAR;last=q
                    crop=im.crop(q).convert("RGB");crop=crop.resize((crop.width*2,crop.height*2),mode)
                    read=recognizer.pp_fast(crop,f,False)
                    if read["value"]!=v["value"] or abs(read["score"]-v["score"])>1e-7: raise ValueError("replay mismatch")
                    reason=classification(read["raw_value"],read["score"],truth["value"])
                    reasons[reason]+=1;checked['verified_view_replays']+=1
                    passed+=int(reason=="correct_passes_gate")
                if r["value"] is not None:attempts_pass+=1
                if passed and r["value"] is None:correct_with_unconfirmed+=1
            result.append({"field":k,"proposals":len(attempts),"proposals_inside_approximate_manual_field":n_covered,"single_view_reasons":dict(reasons),"proposals_with_correct_passing_view_but_not_confirmed":correct_with_unconfirmed,"proposals_passing_consensus":attempts_pass})
    if len(result)!=3 or checked['verified_view_replays']!=15:raise ValueError("cohort/trace size changed")
    # Unlinked diagnostic categories; never emit a source ID/actual value or coordinates.
    return {"scope":"Disclosed 3 baseline visible misses among 4 prelaunch editorial stills, not a new benchmark.","view_score_tolerance":1e-7,"gate_unchanged":True,"no_search_or_tuning":True,"source1024_or_current_video_scored":False,"all_replays_matched_frozen_acceptance_and_score":checked['verified_view_replays'],"miss_archetypes":sorted(result,key=lambda x:(x['field'],x['proposals']))}
if __name__=="__main__": print(json.dumps(run(),indent=2))
