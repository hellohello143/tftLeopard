"""Offline specification sanity checks. Synthetic assertions; not a TFT benchmark."""
import json
from pathlib import Path
from copy import deepcopy
p=json.loads(Path(__file__).with_name("temporal-eval-plan.json").read_text())
assert p["status"].startswith("proposed")
ids=set()
for m in p["milestones"]:
    assert m["id"] not in ids and set(m["depends"]) <= ids and m["gate"]
    ids.add(m["id"])
pi=p["pilot"]; assert sum(pi["split"].values())==pi["match_families"]
s=p["sampling"]
assert round(pi["match_families"]*s["assumed_minutes_per_match"]*60*(s["base_fps"]+(s["trigger_fps"]-s["base_fps"])*s["trigger_time_fraction"]))==s["estimated_decoded_samples_before_dedup"]
m=p["measured_context"]["experimental_held_screenshots"]
assert m["correct"]+m["wrong_accepted"]+m["abstained"]==m["visible_fields"]
for g in p["preregistered_candidate_gates"]:
    assert g.get("insufficient")
    for key in ("point_precision_min","clustered_lower95_precision_min","answerable_coverage_min","point_recall_min"):
        if key in g: assert 0<g[key]<=1
    if "clustered_lower95_precision_min" in g: assert g["clustered_lower95_precision_min"]<=g["point_precision_min"]

# Executable examples of release semantics, not production integration.
def prefix(f,t,subject,shot):
    return (f["allowed"] and f["evidence"] and f["scope"]=="own_prefix" and f["role"]=="own" and f["subject"]==subject and f["shot"]==shot and f["visible"] and f["aggregate_identity_supported"] and f["actual_available"]<=t and max(f["parent_times"])<=f["actual_available"])
f=dict(allowed=True,evidence=["s:p:roi"],scope="own_prefix",role="own",subject="A",shot=1,visible=True,aggregate_identity_supported=True,actual_available=24,parent_times=[15,22])
assert prefix(f,24,"A",1)
for field,value in (("allowed",False),("evidence",[]),("scope","terminal"),("role","spectator"),("subject","B"),("shot",2),("visible",False),("aggregate_identity_supported",False),("actual_available",30),("parent_times",[15,27])):
    f2=deepcopy(f); f2[field]=value; assert not prefix(f2,24,"A",1),field
def acceptable_interval(pred,gold):
    l,r=pred; a,b=gold
    return r>=l and b>=a and max(l,a)<=min(r,b) and (r-l) <= (b-a)+p["event_scoring"]["interval_extra_width_limit_ms"]
assert acceptable_interval((900,1150),(950,1100))
assert not acceptable_interval((0,5000),(950,1100))
assert not acceptable_interval((1120,1160),(950,1100))
assert not acceptable_interval((1100,900),(950,1100))
# Identified replays map to one canonical event; unlinked replays do not add actions.
rows=[("original","event-1"),("replay","event-1"),("replay",None)]
assert {cid for role,cid in rows if cid is not None}=={"event-1"}
print("PASS: plan integrity, pilot arithmetic, dependency graph and 16 synthetic release/event examples. No footage processed.")
