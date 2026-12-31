"""Curated read-only public aggregate registry. Never ranks cross-scope metrics."""
from __future__ import annotations
import argparse, hashlib, json, math
from pathlib import Path, PurePosixPath

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
EVIDENCE=("generated","historical_real_video","prelaunch_real_stills","live_listing_capture_unverified","retained_development_diagnostic","actual_current_live")
FAMILIES=("hud_exact","body_detection","latency_only","reader_parity","identity_retrieval")
SOURCES=("historical_short","historical_dense","prelaunch_editorial","generated_body","generated_resource","batch_parity","generated_identity","generated_gradient")
MAX_BYTES=500_000

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def parse(raw):
    def pairs(xs):
        d={}
        for k,v in xs:need(k not in d,"duplicate JSON key");d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def safe_path(root,rel):
    need(type(rel) is str,"invalid manifest path")
    p=PurePosixPath(rel)
    need(not p.is_absolute() and p.as_posix()==rel and all(x not in ("..",".","private","raw","__pycache__") and not x.startswith(".") for x in p.parts) and p.suffix==".json","private/unsafe path")
    root=Path(root).resolve();candidate=root.joinpath(*p.parts)
    need(candidate.resolve()==candidate,"symlink path rejected")
    return candidate
def pinned(path,n,h):
    need(type(n) is int and type(h) is str and 0<n<=MAX_BYTES,"bounded artifact required")
    need(path.is_file() and path.stat().st_size==n,"artifact missing or length changed")
    raw=path.read_bytes();need(len(raw)==n and sha(raw)==h,"artifact checksum changed")
    return parse(raw)
def load_one(root,p):
    m=safe_path(root,p["manifest_path"])
    need(m.name in ("PUBLIC-FILES.json","PUBLIC-ALLOWLIST.json"),"explicit public manifest required")
    j=pinned(m,p["manifest_bytes"],p["manifest_sha256"])
    rel=p["aggregate_relative_path"]
    a=safe_path(m.parent,rel)
    found=[v for v in j["files"] if v.get("path")==rel]
    need(len(found)==1 and found[0]["sha256"]==p["aggregate_sha256"] and found[0].get("bytes",p["aggregate_bytes"])==p["aggregate_bytes"],"aggregate not in pinned public manifest")
    return pinned(a,p["aggregate_bytes"],p["aggregate_sha256"])
def count(v):
    need(type(v) is int and v>=0,"invalid count");return v
def num(v):
    need(type(v) in (int,float) and math.isfinite(v) and v>=0,"invalid nonnegative metric");return v
def ratio(v):
    need(num(v)<=1,"invalid ratio");return v
def hud(visible,correct,wrong,abstain,hidden,hidden_false,hidden_scope="automatic_visibility"):
    visible,correct,wrong,abstain,hidden=map(count,(visible,correct,wrong,abstain,hidden))
    need(correct+wrong+abstain==visible,"visible denominator mismatch")
    if hidden_false is not None:need(count(hidden_false)<=hidden,"hidden denominator mismatch")
    return {"visible_fields":visible,"correct_fields":correct,"wrong_accepted_fields":wrong,"abstained_visible_fields":abstain,
            "visible_exact_fraction":correct/visible if visible else None,"hidden_fields":hidden,"hidden_false_accepts":hidden_false,"hidden_scope":hidden_scope}
def timing(n,p50,p95,scope):
    need(num(p50)<=num(p95),"invalid timing percentile")
    return {"timed_calls":count(n),"p50":p50,"p95":p95,"unit":"ms_per_call","scope":scope}
def record(id,evidence,family,sample_n,sample_unit,group_n,group_basis,arms,pin,limitation,source_meta=None):
    need(evidence in EVIDENCE and family in FAMILIES and count(sample_n)>=0,"bad record shape")
    if group_n is not None:count(group_n)
    return {"id":id,"evidence_class":evidence,"metric_family":family,"sample_count":sample_n,"sample_unit":sample_unit,
            "source_group_count":group_n,"source_group_basis":group_basis,"arms":arms,
            "qualified":False,"production_default_promoted":False,"limitations":limitation,"artifact":pin,
            "public_source_commitments":source_meta or {}}
def aggregate(root,pins):
    need(pins.get("schema")=="tftleopard-public-aggregate-pins/1" and set(pins["sources"])==set(SOURCES),"registry source list changed")
    pp=pins["sources"];d={k:load_one(root,pp[k]) for k in SOURCES}
    rows=[]
    def add(k,*args,**kwargs):rows.append(record(*args,pin=pp[k],**kwargs))
    x=d["historical_short"];c=x["sampled_field_counts"];need(x["no_frame_independence_or_qualification_claimed"],"historical scope mismatch")
    need(set(c)=={"phase.round_raw","lobby.level","economy.gold"},"unexpected HUD fields")
    totals={f:sum(v[f] for v in c.values()) for f in ("readable","correct","wrong","abstain_readable","hidden","hidden_emitted")}
    arms={"frozen_native720":{"role":"frozen_research_baseline_not_production","hud":hud(*[totals[k] for k in ("readable","correct","wrong","abstain_readable","hidden","hidden_emitted")]),
            "timing":timing(x["sampled_frames"]-1,x["warm_decoded_prediction_p50_ms"],x["warm_decoded_prediction_p95_ms"],"warm decoded three-field HUD calls, excludes extraction"),
            "throughput":{"value":num(x["full_loop_throughput_frames_per_second"]),"unit":"sampled_decoded_frames_per_second","scope":"prediction_loop_only"}}}
    add("historical_short","historical_video_hud","historical_real_video","hud_exact",x["sampled_frames"],"selected_native_rendition_pts",1,"one historical clip, not independent games",arms,
        limitation="2020 historic layout, constant HUD values, not current-set accuracy; one visual review before prediction.",
        source_meta={"source_asset_sha256":x["source_sha256"],"frozen_model_entry_sha256":x["model_entry_sha256"],"sample_receipt_sha256":x["sample_sha256"]})
    y=d["historical_dense"];need(y["accuracy_measured"] is False and y["field_values_exported"] is False,"dense scope mismatch")
    add("historical_dense","historical_video_speed","historical_real_video","latency_only",y["sampled_frames"],"selected_native_rendition_pts",1,"same historic clip as historical_video_hud",
        {"frozen_native720":{"role":"frozen_research_baseline_not_production","timing":timing(y["sampled_frames"]-1,y["warm_decoded_prediction_p50_ms"],y["warm_decoded_prediction_p95_ms"],"warm decoded HUD calls"),
         "throughput":{"value":num(y["prediction_loop_throughput_frames_per_second"]),"unit":"sampled_decoded_frames_per_second","scope":"prediction_loop_only"}}},
        limitation="Overlapping dense samples; speed-only; no new accuracy denominator or source-frame-rate claim.",
        source_meta={"source_asset_sha256":y["source_sha256"],"frozen_model_entry_sha256":y["model_entry_sha256"],"sample_receipt_sha256":y["sample_sha256"]})
    z=d["prelaunch_editorial"];need(z["qualification_gate"] is False and z["source_count"]==4,"editorial scope mismatch")
    a={}
    for k,v in z["models"].items():
        r=v["counts"];t=v["single_call_frame_ms"];need(t["not_warm_benchmark"],"unexpected editorial timing")
        need(r.get("hidden_withheld",0)+r.get("hidden_false_candidate",0)==z["hidden_primary_hud_fields"],"editorial hidden denominator mismatch")
        a[k]={"role":"unchanged_research_route","hud":hud(z["visible_primary_hud_fields"],r.get("correct",0),r.get("wrong",0),r["abstain"],z["hidden_primary_hud_fields"],r.get("hidden_false_candidate",0)),
              "timing":{"timed_calls":count(t["n"]),"median":num(t["median"]),"max":num(t["max"]),"unit":"ms_per_single_decoded_frame_call","scope":"not_warmed; raw unsupported refusals not inference throughput"}}
    add("prelaunch_editorial","prelaunch_editorial_resize","prelaunch_real_stills","hud_exact",z["source_count"],"publisher_resized_stills",z["conservative_creator_groups"],"one conservative creator family",a,
        limitation="Raw source 1024x576 unsupported; separate explicit 640x360 transform, not native; no measured current-live patch/identity.",
        source_meta={"raw_review_sha256":z["source_truth_sha256"],"transformed_review_sha256":z["transform_truth_sha256"]})
    b=d["generated_body"]
    for cohort in ("common","crowd"):
        v=b["cohorts"][cohort];locked=v["split_counts"]["locked_test"];need(locked["authorized_real_frames"]==0,"not pure generated fixture")
        a={}
        for name,arm in v["arms"].items():
            m=arm["metrics"];need(count(m["tp"])+count(m["fn"])==locked["bodies"] and arm["locked_frames"]==locked["frames"],"body denominator mismatch")
            a[name]={"role":"generated_trained_candidate","geometry":{"reference_boxes":locked["bodies"],"tp":m["tp"],"fp":count(m["fp"]),"fn":m["fn"],"precision":ratio(m["precision"]),"recall":ratio(m["recall"]),"f1":ratio(m["f1"]),"ap50":ratio(arm["ap50"]),"ap75":ratio(arm["ap75"])},
                     "threshold":ratio(arm["threshold"])}
        add("generated_body","generated_body_"+cohort,"generated","body_detection",locked["frames"],"locked_generated_frames",None,"generated fixtures, no real creator/match grouping",a,
            limitation="Original generated abstract geometry; crowd has no admissible v1 comparison; no actual body or identity accuracy.")
    for size,v in d["generated_resource"]["results"].items():
        a={}
        for nm,arm in v.items():
            a[nm]={"role":"generated_trained_raw_candidate_model","timing":timing(arm["timed_calls"],arm["p50_ms"],arm["p95_ms"],"generated noise inputs, raw cap100 detector only"),"process_peak_memory":{"value":count(arm["peak_memory"]["process_peak_rss_kib"]),"unit":"KiB_process_peak_RSS"}}
        add("generated_resource","generated_detector_resource_"+size,"generated","latency_only",next(iter(v.values()))["timed_calls"],"warm_calls_per_arm",None,"synthetic noise inputs, not source groups",a,
            limitation="No scene, identity, file decode or gameplay throughput; fresh process memory includes model/runtime.")
    v=d["batch_parity"]
    for cohort,kind in (("generated","generated"),("retained_diagnostic","retained_development_diagnostic")):
        n=count(v["fixtures_by_scope"][cohort]);r=v["counts"][cohort]
        need(count(r["N4_items"])==3*n and count(r["N4_guard_cases"])==n,"reader parity denominator mismatch")
        a={}
        for name,role in (("seq","unchanged_reader_baseline"),("same_width_batch3","opt_in_engineering_candidate")):
            t=v["warm_three_view_pipeline_ms"][cohort+"/"+name]
            a[name]={"role":role,"timing":timing(t["n"],t["p50"],t["p95_nearest_rank"],"three-view crop pipeline only, not whole frame or HUD")}
        a["same_width_batch3"]["parity"]={"posterior_bitwise_matched":count(r["N4_posterior_bitwise_exact"]),"posterior_denominator":r["N4_items"],"guard_matched":count(r["N4_guard_exact"]),"guard_denominator":r["N4_guard_cases"]}
        need(a["same_width_batch3"]["parity"]["posterior_bitwise_matched"]<=r["N4_items"] and r["N4_guard_exact"]<=r["N4_guard_cases"],"invalid parity")
        add("batch_parity","reader_batch_"+cohort,kind,"reader_parity",n,"exact_crop_cases",None,"not independent gameplay observations",a,
            limitation="Paired implementation parity only, not recognition correctness; no promotion; retained crops reused previous diagnostics.")
    for key,rid,limitation in (("generated_identity","generated_resolution_matched_identity","Negative controlled generated pose/raster result. Uniform and matched gallery both fail 95/5 pilot; no trusted actual identity, no promotion."),("generated_gradient","generated_gradient_palette_identity","Negative exploratory generated pose contrast. Both fixed descriptors fail 95/5 pilot; no trusted actual identity, no promotion.")):
        i=d[key];need(i["real_gameplay_crops"]==0 and i["default_changed"] is False,"not generated-only")
        a={}
        for name,r in i["locked_test"].items():
            n,j=count(r["known"]),count(r["unknown"])
            need(r["correct_accepted"]+r["wrong_known_accepted"]+r["known_withheld"]==n and r["unknown_false_accept"]+r["unknown_withheld"]==j,"identity denominator mismatch")
            t=i["warm_decoded_crop_feature_plus_exact_lookup_ms"][name]
            a[name]={"role":"controlled_exact_reference_lookup_diagnostic",
                     "identity":{"known_cases":n,"hard_unknown_cases":j,"known_top1_correct":count(r["top1_correct"]),"known_top3_correct":count(r["top3_correct"]),
                                 "known_correct_accepted":count(r["correct_accepted"]),"known_wrong_accepted":count(r["wrong_known_accepted"]),
                                 "known_withheld":count(r["known_withheld"]),"hard_unknown_false_accepted":count(r["unknown_false_accept"]),
                                 "known_correct_accept_fraction":ratio(r["known_correct_accept_fraction"]),"hard_unknown_false_accept_fraction":ratio(r["hard_unknown_false_accept_fraction"])},
                     "timing":timing(t["calls"],t["p50_ms"],t["p95_ms"],"warm already-decoded generated native crop feature plus exact lookup")}
        add(key,rid,"generated","identity_retrieval",n+j,"locked_generated_pose_crop_cases",None,"same canonical reference assets, disjoint hard-OOV classes; not real source groups",a,
            limitation=limitation,
            source_meta={"source_selection_sha256":i["source_selection_sha256"],"threshold_freeze_sha256":i["threshold_freeze_sha256"],"source_asset_manifest_sha256":i["source_asset_manifest_sha256"]})
    need(len({r["id"] for r in rows})==len(rows),"duplicate registry ID")
    return rows

def select(rows,evidence=None,family=None,id=None):
    return [r for r in rows if (evidence is None or r["evidence_class"]==evidence) and (family is None or r["metric_family"]==family) and (id is None or r["id"]==id)]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=ROOT);p.add_argument("--evidence",choices=EVIDENCE);p.add_argument("--metric-family",choices=FAMILIES);p.add_argument("--id");a=p.parse_args()
    try:
        pins=parse((HERE/"PINNED-AGGREGATES.json").read_bytes())
        rows=aggregate(a.root,pins);chosen=select(rows,a.evidence,a.metric_family,a.id)
        print(json.dumps({"schema":"tftleopard-public-benchmark-result-registry/1","scope":"selected frozen public aggregate artifacts only, not exhaustive",
                          "total_indexed_records":len(rows),"actual_current_live_records_indexed":sum(r["evidence_class"]=="actual_current_live" for r in rows),
                          "qualifying_records_indexed":sum(r["qualified"] for r in rows),"records":chosen,
                          "cross_scope_ranking_or_pooling_performed":False},indent=2,allow_nan=False))
    except (ValueError,OSError,KeyError,TypeError) as e:p.error(str(e))
if __name__=="__main__":main()
