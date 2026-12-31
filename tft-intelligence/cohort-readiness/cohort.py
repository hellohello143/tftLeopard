"""Fixed-role future source inventory metadata lint; no footage or benchmark rows."""
import argparse
import collections
import json
import re
import sys

ROLES=("train","dev","sealed_iid","sealed_forward")
PLATFORMS=("windows_desktop","macos_desktop","ios","android")
CHANNELS=("global_live","cn","pbe","unknown")
SCENES=("planning_hud","board_visible","bench_visible","shop_visible","items_visible","combat","postfight","results_screen","overlay_or_occluded","non_game")
GROUPS=("match_group","creator_group","video_group","duplicate_family")
FIELDS={"asset_sha256","role","dataset_class","platform","channel","locale","set_id","game_build","scenes",
        "local_analysis_declared","training_declared","evaluation_declared","group_review_declared",
        "patch_binding_review_declared","locale_review_declared","scene_review_declared",*GROUPS}
TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
HASH=re.compile(r"[a-f0-9]{64}")
BUILD=re.compile(r"[0-9]+(?:\.[0-9]+){1,5}[A-Za-z]?")
LOCALE=re.compile(r"[a-z]{2,3}_[A-Z]{2}")
PLACEHOLDERS={"unknown","none","null","placeholder","unverified","not_applicable","na","n_a","all","any","0"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def token(x):return type(x)is str and TOKEN.fullmatch(x)is not None and x.lower() not in PLACEHOLDERS
def optional_token(x):return x is None or token(x)
def digest(x):return type(x)is str and HASH.fullmatch(x)is not None
def locale(x):return type(x)is str and LOCALE.fullmatch(x)is not None
def build(x):return type(x)is str and BUILD.fullmatch(x)is not None and not all(k=="0" for k in x.split("."))
def unique_enum(x,options,lo,hi):
    return type(x)is list and lo<=len(x)<=hi and all(type(s)is str and s in options for s in x) and len(set(x))==len(x)
def goal_count(x):return type(x)is int and 0<=x<=5000

def validate(doc):
    require(type(doc)is dict and set(doc)=={"schema_version","purpose","dataset_class","allowed_platforms","min_role_components",
                                          "joint_targets","sources"},"manifest shape")
    require(type(doc["schema_version"])is int and doc["schema_version"]==1 and doc["purpose"]=="prospective_cohort_readiness"
            and doc["dataset_class"] in ("real","synthetic"),"unsupported manifest scope")
    require(unique_enum(doc["allowed_platforms"],PLATFORMS,1,4),"explicit platform scope required")
    goals=doc["min_role_components"]
    require(type(goals)is dict and set(goals)==set(ROLES) and all(goal_count(x) for x in goals.values()),"invalid role reserves")
    targets=doc["joint_targets"];require(type(targets)is list and 1<=len(targets)<=128,"invalid joint target list")
    seen=set()
    for t in targets:
        require(type(t)is dict and set(t)=={"role","locale","set_id","game_build","scene","min_components"},"invalid joint target shape")
        require(t["role"] in ROLES and locale(t["locale"]) and token(t["set_id"]) and build(t["game_build"]) and t["scene"] in SCENES
                and goal_count(t["min_components"]) and t["min_components"]>0,"invalid joint target")
        k=tuple(t[x] for x in ("role","locale","set_id","game_build","scene"))
        require(k not in seen,"duplicate joint target")
        seen.add(k)
    records=doc["sources"]
    require(type(records)is list and len(records)<=5000,"source inventory bounds")
    unique={}
    for s in records:
        require(type(s)is dict and set(s)==FIELDS and digest(s["asset_sha256"]) and s["role"] in ROLES and s["dataset_class"] in ("real","synthetic"),
                "invalid source metadata")
        require(s["platform"] is None or s["platform"] in PLATFORMS,"invalid platform")
        require(s["channel"] in CHANNELS,"invalid channel")
        require(s["locale"] is None or locale(s["locale"]),"locale must be exact or null")
        require(optional_token(s["set_id"]) and (s["game_build"] is None or build(s["game_build"])),"exact build/set or null required")
        require(all(optional_token(s[k]) for k in GROUPS),"group token must be exact or null")
        require(unique_enum(s["scenes"],SCENES,0,len(SCENES)),"invalid scene metadata")
        require(all(type(s[k])is bool for k in FIELDS if k.endswith("_declared")),"invalid declaration flag")
        h=s["asset_sha256"]
        normalized=dict(s,scenes=sorted(s["scenes"]))
        if h in unique:require(unique[h]==normalized,"conflicting metadata for one exact source digest")
        else:unique[h]=normalized
    return unique

class Union:
    def __init__(self,n):self.parent=list(range(n));self.size=[1]*n
    def find(self,x):
        while self.parent[x]!=x:
            self.parent[x]=self.parent[self.parent[x]]
            x=self.parent[x]
        return x
    def join(self,a,b):
        a=self.find(a);b=self.find(b)
        if a==b:return
        if self.size[a]<self.size[b]:a,b=b,a
        self.parent[b]=a;self.size[a]+=self.size[b]

def components(records):
    # Namespace each group token. Transitive links across *any* declared group
    # collapse to one conservative dependence component, not independent matches.
    u=Union(len(records));first={}
    for i,s in enumerate(records):
        for k in GROUPS:
            if s[k] is None:continue
            key=(k,s[k])
            if key in first:u.join(i,first[key])
            else:first[key]=i
    out=collections.defaultdict(list)
    for i,s in enumerate(records):out[u.find(i)].append(s)
    return list(out.values())

def source_reasons(s,doc):
    reasons=[]
    if s["dataset_class"]!=doc["dataset_class"]:reasons.append("dataset_class_excluded")
    if s["platform"] not in doc["allowed_platforms"]:reasons.append("platform_unknown_or_excluded")
    if s["channel"]!="global_live":reasons.append("channel_unknown_or_excluded")
    if not s["local_analysis_declared"] or (s["role"]=="train" and not s["training_declared"]) or (s["role"]!="train" and not s["evaluation_declared"]):
        reasons.append("required_use_not_declared")
    if s["locale"] is None or not s["locale_review_declared"]:reasons.append("locale_unknown_or_unreviewed")
    if s["set_id"] is None or s["game_build"] is None or not s["patch_binding_review_declared"]:reasons.append("patch_unknown_or_unreviewed")
    if not s["scene_review_declared"]:reasons.append("scene_unknown_or_unreviewed")
    elif not s["scenes"]:reasons.append("reviewed_no_curated_scene")
    return reasons

def report(doc):
    unique=validate(doc)
    records=[unique[h] for h in sorted(unique)]
    comps=components(records)
    role_counts={r:{"declared_components":0,"components_with_unknown_grouping":0,"eligible_metadata_components":0} for r in ROLES}
    counts=collections.Counter();joint=collections.defaultdict(set)
    eligible=0
    for ci,group in enumerate(comps):
        roles={s["role"] for s in group}
        # Fixed split is immutable; no rerouting/excluding away a known leak.
        if len(roles)>1:raise ValueError("transitive dependence component crosses fixed roles")
        role=next(iter(roles));role_counts[role]["declared_components"]+=1
        unresolved=any(not s["group_review_declared"] or any(s[k] is None for k in GROUPS) for s in group)
        if unresolved:role_counts[role]["components_with_unknown_grouping"]+=1
        good=[]
        for s in group:
            reasons=source_reasons(s,doc)
            if unresolved:reasons.append("component_grouping_unknown_or_unreviewed")
            if reasons:counts.update(reasons)
            else:good.append(s);eligible+=1
        if not good:continue
        role_counts[role]["eligible_metadata_components"]+=1
        for s in good:
            for scene in s["scenes"]:
                joint[(role,s["locale"],s["set_id"],s["game_build"],scene)].add(ci)
    # A forward build reserved as unseen may not appear in any other reviewed,
    # in-scope declared inventory, even if that source lacks scene metadata.
    broad={r:set() for r in ROLES}
    for s in records:
        if s["dataset_class"]==doc["dataset_class"] and s["channel"]=="global_live" and s["platform"] in doc["allowed_platforms"] and s["patch_binding_review_declared"] and s["set_id"] is not None and s["game_build"] is not None:
            broad[s["role"]].add((s["set_id"],s["game_build"]))
    shared=broad["sealed_forward"] & (broad["train"]|broad["dev"]|broad["sealed_iid"])
    if shared:raise ValueError("declared forward build overlaps another fixed role")
    reserves=[]
    for r,c in role_counts.items():
        n=c["eligible_metadata_components"];goal=doc["min_role_components"][r]
        reserves.append({"role":r,**c,"min_components_requested":goal,"component_deficit":max(0,goal-n)})
    targets=[];requested=set()
    for t in doc["joint_targets"]:
        key=tuple(t[x] for x in ("role","locale","set_id","game_build","scene"));requested.add(key)
        n=len(joint.get(key,set()))
        targets.append({**t,"eligible_metadata_components":n,"component_deficit":max(0,t["min_components"]-n)})
    return {"schema_version":1,"dataset_class":doc["dataset_class"],"declared_source_entries":len(doc["sources"]),
            "distinct_source_digests":len(records),"exact_duplicate_metadata_entries_removed":len(doc["sources"])-len(records),
            "declared_dependence_components":len(comps),"eligible_source_metadata_count":eligible,
            "excluded_distinct_source_count":len(records)-eligible,"exclusion_reasons_nonexclusive":dict(sorted(counts.items())),
            "fixed_role_reserves":reserves,"joint_target_coverage":targets,"unrequested_joint_strata_with_eligible_metadata":len(set(joint)-requested),
            "all_declared_role_and_joint_minima_met":all(r["component_deficit"]==0 for r in reserves+targets),
            "known_forward_build_overlap":False,"unknown_grouping_components_excluded":sum(r["components_with_unknown_grouping"] for r in reserves),
            "independent_groups_actually_verified":False,"rights_verified":False,
            "source_rows_or_media_read":0,"benchmark_qualification_established":False,"benchmark_run_authorized":False}

def parse(raw):
    def pairs(items):
        d=dict(items);require(len(d)==len(items),"duplicate JSON member");return d
    return json.loads(raw,object_pairs_hook=pairs)
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.parse_args()
    try:
        raw=sys.stdin.buffer.read(4_000_001);require(len(raw)<=4_000_000,"manifest size bound")
        print(json.dumps(report(parse(raw)),indent=2))
    except (ValueError,TypeError,KeyError,RecursionError):a.exit(2,"invalid or leaking cohort metadata; no partial result\n")
