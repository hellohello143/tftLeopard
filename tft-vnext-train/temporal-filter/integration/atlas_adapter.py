"""Atlas local-only candidate packet adapter. Real/Atlas fixtures are never
coerced into simulator packets or scored by simulator-trained models."""
from __future__ import annotations
import argparse,json,sqlite3,sys,hashlib,math
from fractions import Fraction
from pathlib import Path

def require(x,msg):
    if not x:raise ValueError(msg)
def sha(x):return isinstance(x,str) and len(x)==64 and all(c in "0123456789abcdef" for c in x)
def grant_for(root,registry,grant_id,source,cls,fixtures):
    sys.path.insert(0,str(root/"workstreams/acquisition"));from ingest import allowed
    require(registry.is_file(),"existing private registry required")
    with sqlite3.connect(registry.resolve().as_uri()+"?mode=ro",uri=True) as conn:
        rows=[g for g in allowed(conn,"analyze_local",fixtures) if g["grant_id"]==grant_id and g["asset_id"]=="sha256:"+source]
    require(len(rows)==1,"active exact-source analyze_local grant required")
    g=rows[0];require(g["dataset_class"]==("synthetic_fixture" if cls=="synthetic" else "real"),"grant partition mismatch")
    return g

def key(source,pts,tb,field,box,h):
    require(sha(source) and type(pts)==int and Fraction(tb)>0 and sha(h),"bad source pointer")
    require(isinstance(box,list) and len(box)==4 and all(type(n)==int for n in box) and 0<=box[0]<box[2] and 0<=box[1]<box[3],"bad ROI")
    return source,pts,str(Fraction(tb)),field,tuple(box),h

def score(v):
    require(v is None or type(v) in (int,float) and math.isfinite(v),"not finite raw score")
    return v

def adapt(root,release,raw,sidecars,registry,grant_id,fixtures=False):
    sys.path.insert(0,str(root/"workstreams/schema"));from checks import validate
    validate(release)
    require(len(release["sources"])==1 and len(release["games"])==1,"one source/game per adapter stream")
    source=release["sources"][0];game=release["games"][0]
    cls=source["dataset_class"];require(cls==game["dataset_class"] and cls in ("synthetic","real"),"partition mismatch")
    require(cls!="synthetic" or fixtures,"fixture opt-in required")
    asset=source["sha256"];g=grant_for(root,registry,grant_id,asset,cls,fixtures)
    group="group_"+hashlib.sha256(json.dumps([g["family_key"]],separators=(",",":")).encode()).hexdigest()[:24]
    require(game["group_id"]==group,"grant family and normalized split group differ")
    patches={p["id"]:p for p in release["patches"]};patch=patches[game["patch_id"]]
    segs={s["id"]:s for s in release["segments"]};ev={e["id"]:e for e in release["evidence"]}
    links={}
    for l in release["fact_evidence"]:links.setdefault(l["fact_id"],[]).append(l["evidence_id"])
    norm={}
    for f in release["facts"]:
        require(f["field"].startswith("perception.candidate.") and f["access"]=="retrospective" and f["available_ms"] is None and f["confidence"] is None,"only unadjudicated retrospective candidate inputs")
        field=f["field"].removeprefix("perception.candidate.");note=json.loads(f["note"])
        require(note["label_status"]=="unadjudicated" and len(links.get(f["id"],[]))==1,"candidate provenance missing")
        e=ev[links[f["id"]][0]];p=json.loads(e["pointer"]);s=segs[e["segment_id"]]
        require(e["source_id"]==source["id"] and s["pov_id"]==f["pov_id"] and s["alignment"]=="confirmed","source or POV mismatch")
        k=key(asset,p["pts"],p["time_base"],field,p["bbox_xyxy_px"],p["roi_rgb_sha256"])
        require(k not in norm,"duplicate normalized observation")
        norm[k]=(f,e,p,s,note)
    extras={}
    for x in sidecars:
        require(x.get("schema")=="vision-experimental-candidate/1" and x.get("review_only") is True and x.get("probability") is None and x.get("available_ms") is None and x.get("mode")=="retrospective","invalid OCR review sidecar")
        require(x.get("status") in ("experimental_candidate","unknown") and (x["value"] is not None)==(x["status"]=="experimental_candidate"),"invalid sidecar candidate")
        require(x.get("model_artifacts") and all(sha(v) for v in x["model_artifacts"].values()),"sidecar model digest missing")
        k=key(x["source_sha256"],x["pts"],x["time_base"],x["field"],x["bbox_xyxy_px"],x["roi_rgb_sha256"])
        require(k in norm,"sidecar not matched to normalized source/PTS/ROI")
        extras.setdefault(k,[]).append(x)
    packets=[];used=set();last=None;last_key=None;seen_field=set()
    expected_class="synthetic_fixture" if cls=="synthetic" else "authorized_gameplay"
    for r in raw:
        require(r["source_class"]==expected_class and r["asset_sha256"]==asset,"raw source partition mismatch")
        t=r["elapsed_us"];require(type(t)==int and (last is None or t>last),"nonmonotonic elapsed time")
        frame_key=(r["segment_id"],r["view"],r["calibration_sha256"])
        reset=frame_key!=last_key or r["scene_cut_candidate"] or last is not None and t-last>1500000
        if reset:seen_field.clear()
        last=t;last_key=frame_key;fields={};pov=None;view="unknown";segid=None
        for o in r["observations"]:
            field=o["field"];k=key(asset,r["pts"],r["time_base"],field,o["bbox_xyxy_px"],o["roi_rgb_sha256"])
            require(k in norm and k not in used and field not in fields,"unmatched or repeated raw observation");used.add(k)
            f,e,p,s,note=norm[k]
            require(p["elapsed_us"]==t and p["calibration_sha256"]==r["calibration_sha256"] and f["value"]==o["value"] and note["raw_score"]==o["raw_score"],"raw/normalized provenance mismatch")
            require(r["frame_size"][0]>=o["bbox_xyxy_px"][2] and r["frame_size"][1]>=o["bbox_xyxy_px"][3],"ROI outside source frame")
            expected_status="known" if o["status"]=="machine_candidate" else "not_visible" if o["reason"]=="declared_occlusion" else "ambiguous" if o["reason"]=="ambiguous_templates" else "unknown"
            require(f["status"]==expected_status,"raw/normalized status mismatch")
            require(segid is None or segid==s["id"],"mixed segment frame");segid=s["id"];pov=s["pov_id"];view=s["view"]
            masked=f["status"]=="not_visible" or o.get("reason") in ("declared_occlusion","not_visible","calibration_missing","resolution_mismatch","detector_not_installed")
            alternatives=[]
            if f["status"]=="known" and not masked:
                alternatives.append({"value":f["value"],"raw_score":score(note["raw_score"]),"score_kind":"uncalibrated_original","probability":None,"method":note["method"]})
            for z in extras.get(k,[]):
                require(z["original_status"]==o["status"],"sidecar original status mismatch")
                if z["status"]=="experimental_candidate" and not masked:
                    alternatives.append({"value":z["value"],"raw_score":score(z["raw_score"]),"score_kind":"uncalibrated_experimental","probability":None,"model_artifacts":z["model_artifacts"]})
            distinct={json.dumps(a["value"],sort_keys=True) for a in alternatives}
            status="hidden" if masked else "contradictory" if len(distinct)>1 else "visible_candidate_unadjudicated" if alternatives else "unknown"
            # Preserve both rival candidates, never select via incomparable score.
            fields[field]={"visibility":status,"candidates":alternatives,"evidence":{"source_sha256":asset,"pts":r["pts"],"time_base":r["time_base"],"bbox_xyxy_px":o["bbox_xyxy_px"],"roi_rgb_sha256":o["roi_rgb_sha256"],"fact_id":f["id"],"evidence_id":e["id"]},"value":None,"available_ms":None,"reason":o["reason"],"discarded_masked_sidecars":len(extras.get(k,[])) if masked else 0}
        # Auditory or postgame information cannot enter this candidate consumer.
        # Absence/hidden/conflict clears continuity, never carries older values.
        current={f for f,v in fields.items() if v["visibility"]=="visible_candidate_unadjudicated"} if view=="player" and pov is not None else set()
        packets.append({"schema":"atlas-temporal-candidate-packet/1","dataset_class":cls,"source_class":expected_class,"source_sha256":asset,
                        "episode_id":game["canonical_key"],"grant_id":grant_id,"grant_scope":"analyze_local","pts":r["pts"],"time_base":r["time_base"],
                        "elapsed_us":t,"shot_id":segid,"raw_segment_id":r["segment_id"],"raw_view":r["view"],"cut":bool(r["scene_cut_candidate"]),
                        "view_role":view,"view_subject":pov,"hud_subject":None,"phase":"unknown","patch_scope":patch,
                        "available_ms":None,"availability_ms":None,"mode":"retrospective_review_only","model_eligible":False,"fields":fields,"cues":[],
                        "audit":{"reset":bool(reset or view!="player" or pov is None),"cleared_fields":sorted(seen_field-current),"accepted_values":0,"causal_output":False,"reason":"No calibrated temporal model or player-time availability"}})
        seen_field=current
    require(set(norm)==used,"normalized facts missing source frames")
    grant_for(root,registry,grant_id,asset,cls,fixtures) # revocation recheck
    return packets

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("atlas-root","release","raw","registry","out"):ap.add_argument("--"+n,type=Path,required=True)
    ap.add_argument("--grant-id",required=True);ap.add_argument("--sidecar",type=Path);ap.add_argument("--fixtures",action="store_true");a=ap.parse_args()
    rows=lambda p:[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    packets=adapt(a.atlas_root,json.loads(a.release.read_text()),rows(a.raw),rows(a.sidecar) if a.sidecar else [],a.registry,a.grant_id,a.fixtures)
    with a.out.open("x") as f:
        for p in packets:f.write(json.dumps(p,separators=(",",":"))+"\n")
    print(json.dumps({"packets":len(packets),"accepted_values":0,"model_eligible":False,"causal_claims":0}))
if __name__=="__main__":main()
