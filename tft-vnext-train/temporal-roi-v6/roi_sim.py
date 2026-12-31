"""Original procedural dense ROI sensor packets, no game pixels. One source
clock, independent slot/scalar state evolution and correlated detector errors."""
from __future__ import annotations
import sys,random,json,math,hashlib,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"temporal-filter"))
from simulate import STAGES,digest,clamp
VERSION="generated-roi-dense-v6"
COHORTS={"train":(80,810001),"calibration":(40,820001),"mixed_test":(50,830001),"novel_field_dropout":(45,840001)}
GROUP={"stage":"stage","level":"level","gold":"gold"}
GROUP.update({f"shop{i}":"shop" for i in range(5)});GROUP.update({f"item{i}":"item" for i in range(3)});GROUP.update({f"unit{i}":"unit" for i in range(6)})
ROIS=tuple(GROUP);GROUPS=("stage","level","gold","shop","item","unit")
DOMAINS={"stage":STAGES,"level":tuple(str(i) for i in range(1,11)),"gold":tuple(str(i) for i in range(101)),
         "shop":tuple("u"+str(i) for i in range(1,16)),"item":("empty","sword","bow","tear","completed_a","completed_b","temporary"),
         "unit":("empty",)+tuple("u"+str(i) for i in range(1,16))}
BOX={r:[(i%6)*100,(i//6)*100,(i%6)*100+96,(i//6)*100+96] for i,r in enumerate(ROIS)}
def other(rng,g,v):return rng.choice(tuple(x for x in DOMAINS[g] if x!=v))
def wrong(rng,g,v):
    if g in ("gold","level"):
        n=max(0 if g=="gold" else 1,min(100 if g=="gold" else 10,int(v)+rng.choice((-5,-2,-1,1,2,5))))
        return str(n) if str(n)!=v else other(rng,g,v)
    return other(rng,g,v)
def packet(name,i,r,cs):
    signal={"synthetic_only":True,"episode":name,"serial":i,"roi":r,"bbox_xyxy_px":BOX[r],"candidate_packet":cs}
    return {"candidates":cs,"evidence":{"signal":signal,"signal_sha256":digest(signal),"bbox_xyxy_px":BOX[r]}}
def empty():return {"candidates":[],"evidence":None}
def episode(split,index,steps=300):
    n,seed=COHORTS[split];rng=random.Random(seed+index*104729);hard=split=="novel_field_dropout";name=f"roi:{split}:{index:04}"
    state={r:rng.choice(DOMAINS[g]) for r,g in GROUP.items()};state["level"]=str(rng.randint(3,6));state["gold"]=str(rng.randint(15,55));state["stage"]=rng.choice(STAGES[:6])
    # More realistic initial occupancy, still toy labels.
    for r,g in GROUP.items():
        if g in ("item","unit") and rng.random()<.45:state[r]="empty"
    previous={};packet_cache={};bad={r:0 for r in ROIS};miss={r:0 for r in ROIS};freeze={r:0 for r in ROIS};wronglock={}
    group_dropout={g:0 for g in GROUPS};overlay_left=0;overlay_groups=set();camera_left=0;camera_role=None;patch_left=0
    frames=[];gold=[];events=[];pts=0;shot=0;last_key=None;quality="clear"
    for i in range(steps):
        pts+=100
        if i and rng.random()<(.016 if hard else .006):pts+=rng.choice((300,600,1000,1700))
        phase="planning" if i//70%2==0 else "combat";changed={}
        def setval(r,v):
            if v!=state[r]:
                changed[r]=(state[r],v);state[r]=v
        if i:
            if rng.random()<.006:setval("stage",STAGES[(STAGES.index(state["stage"])+1)%len(STAGES)])
            if rng.random()<.006:setval("level",str(min(10,int(state["level"])+1)))
            if rng.random()<.035:setval("gold",str(max(0,min(100,int(state["gold"])+rng.choice((-5,-3,-1,2,4,7))))))
            if phase=="planning" and rng.random()<(.018 if not hard else .024):
                for r in ROIS:
                    if GROUP[r]=="shop":setval(r,other(rng,"shop",state[r]))
            if phase=="planning" and rng.random()<.020:
                a,b=rng.sample([r for r in ROIS if GROUP[r]=="unit"],2);va,vb=state[a],state[b]
                if rng.random()<.6:setval(a,vb);setval(b,va)
                else:setval(a,other(rng,"unit",va))
            if rng.random()<.018:
                a,b=rng.sample([r for r in ROIS if GROUP[r]=="item"],2);va,vb=state[a],state[b]
                if rng.random()<.4:setval(a,vb);setval(b,va)
                else:setval(a,other(rng,"item",va))
        if not camera_left and i and rng.random()<(.024 if hard else .010):
            camera_left=rng.randint(5,24 if hard else 15);camera_role=rng.choice(("scout","replay","unknown"))
        role=camera_role if camera_left else "own"
        if camera_left:camera_left-=1
        if not patch_left and i and rng.random()<(.008 if hard else .001):patch_left=rng.randint(5,16)
        patch="toy-unseen" if patch_left else "toy-known"
        if patch_left:patch_left-=1
        k=(role,patch,phase);cut=k!=last_key or i and rng.random()<(.026 if hard else .01)
        if cut:
            shot+=1;packet_cache.clear();wronglock.clear();bad={r:0 for r in ROIS};miss={r:0 for r in ROIS};freeze={r:0 for r in ROIS}
        last_key=k
        if i%38==0 or cut:quality=rng.choices(("clear","blur","overlay"),(.55,.30,.15) if not hard else (.3,.4,.3))[0]
        if not overlay_left and rng.random()<(.04 if hard else .02):
            overlay_left=rng.randint(7,35 if hard else 20);overlay_groups=set(rng.sample(list(GROUPS),rng.randint(1,3 if hard else 2)))
        for group in GROUPS:
            if not group_dropout[group] and rng.random()<(.035 if hard and group in ("item","unit","shop") else .012 if hard else .008):
                group_dropout[group]=rng.randint(5,28 if hard else 14)
        q="overlay" if overlay_left else quality
        fr={"schema":"generated-roi-frame/1","episode_id":name,"pts":pts,"time_base":[1,1000],"source_class":"synthetic_roi_observation",
            "shot_id":f"{name}:{shot}","cut":bool(cut),"view_role":role,"patch":patch,"phase":phase,"quality":q,"visibility":{},"packets":{}}
        gg={}
        for r,g in GROUP.items():
            v=state[r];vis="visible"
            if role!="own":vis="foreign_or_unknown"
            elif patch!="toy-known":vis="unsupported_patch"
            elif phase=="combat" and g in ("shop","unit"):vis="hidden" # planning placement facts, not moving combat entities
            elif overlay_left and g in overlay_groups and rng.random()<(.75 if hard else .55):vis="occluded"
            elif rng.random()<(.025 if hard else .009):vis="occluded"
            fr["visibility"][r]=vis;ok=vis=="visible";gg[r]={"eligible":ok,"value":v if ok else None}
            prev=previous.get(r)
            if r in changed and ok and prev and prev["eligible"] and prev["shot"]==fr["shot_id"] and pts-prev["pts"]<=1500:
                old,new=changed[r];events.append({"field":r,"old":old,"new":new,"pts":pts,"shot_id":fr["shot_id"],"subject":"ownerA"})
            previous[r]={"eligible":ok,"shot":fr["shot_id"],"pts":pts}
            if not ok:
                fr["packets"][r]=empty();packet_cache.pop(r,None);bad[r]=miss[r]=freeze[r]=0;continue
            if group_dropout[g] and rng.random()<(.78 if hard else .60):
                fr["packets"][r]=empty();continue
            if not miss[r] and rng.random()<(.025 if hard else .014):
                miss[r]=rng.randint(3,24 if hard else 12)
            if miss[r]:
                miss[r]-=1;fr["packets"][r]=empty();continue
            if r in changed and r in packet_cache and rng.random()<(.60 if hard else .20):
                freeze[r]=rng.randint(3,20 if hard else 9)
            if freeze[r] and r in packet_cache:
                freeze[r]-=1;fr["packets"][r]=copy.deepcopy(packet_cache[r]);continue
            if r in packet_cache and rng.random()<(.12 if hard else .05):
                fr["packets"][r]=copy.deepcopy(packet_cache[r]);continue
            error={"clear":.10,"blur":.24,"overlay":.23}[q]+(.10 if g in ("item","unit") else 0)+(.15 if hard else 0)
            if bad[r]:
                bad[r]-=1;err=True;w=wronglock[r]
            else:
                err=rng.random()<error;w=wrong(rng,g,v)
                if err and rng.random()<(.38 if hard else .22):bad[r]=rng.randint(4,35 if hard else 18);wronglock[r]=w
            if w==v:w=other(rng,g,v)
            top=w if err else v;second=v if err and rng.random()<(.58 if hard else .82) else wrong(rng,g,top)
            if second==top:second=other(rng,g,top)
            center=(.77 if err else .90)-(.12 if q=="blur" else .05 if q=="overlay" else 0)+(.13 if err and hard else 0)
            sc=round(clamp(rng.gauss(center,.11),.35,.998),4);margin=round(clamp(rng.gauss(.17 if err else .29,.12),.015,.55),4)
            cs=[{"value":top,"score":sc},{"value":second,"score":max(.01,round(sc-margin,4))}]
            fr["packets"][r]=packet(name,i,r,cs);packet_cache[r]=copy.deepcopy(fr["packets"][r])
        if overlay_left:overlay_left-=1
        for group in GROUPS:group_dropout[group]=max(0,group_dropout[group]-1)
        frames.append(fr);gold.append(gg)
    h=digest(frames)
    for fr in frames:fr["source_sha256"]=h;fr["scope"]="generated_original_only"
    return {"episode_id":name,"source_sha256":h,"frames":frames,"gold":gold,"events":events,"scope":"generated_roi_synthetic_only"}
def dataset(split):
    for i in range(COHORTS[split][0]):yield episode(split,i+100 if split in ("mixed_test","novel_field_dropout") else i)
def verify_packet(r,p,episode_id=None):
    """Validate the hashed synthetic sensor payload and its public coordinates."""
    if r not in BOX:raise ValueError("unknown ROI")
    cs=p["candidates"];ev=p["evidence"]
    if not cs:
        if ev is not None:raise ValueError("empty candidate cannot carry evidence")
        return
    if not isinstance(ev,dict) or not isinstance(ev.get("signal"),dict):raise ValueError("missing ROI evidence")
    sig=ev["signal"]
    if (sig.get("synthetic_only") is not True or digest(sig)!=ev.get("signal_sha256")
        or sig.get("roi")!=r or sig.get("bbox_xyxy_px")!=BOX[r]
        or ev.get("bbox_xyxy_px")!=sig.get("bbox_xyxy_px")
        or sig.get("candidate_packet")!=cs
        or episode_id is not None and sig.get("episode")!=episode_id):
        raise ValueError("ROI packet mismatch")
    if type(sig.get("serial")) is not int or sig["serial"]<0:raise ValueError("invalid packet serial")

def verify(e,require_label_free=False):
    if require_label_free and ("gold" in e or "events" in e):raise ValueError("label-bearing input")
    bare=[{k:v for k,v in f.items() if k not in ("source_sha256","scope")} for f in e["frames"]]
    if digest(bare)!=e["source_sha256"]:raise ValueError("source digest mismatch")
    last=None
    for i,f in enumerate(e["frames"]):
        if (f["episode_id"]!=e["episode_id"] or f["source_sha256"]!=e["source_sha256"]
            or f["scope"]!="generated_original_only" or f["source_class"]!="synthetic_roi_observation"
            or f["time_base"]!=[1,1000] or last is not None and f["pts"]<=last):
            raise ValueError("source/time scope")
        last=f["pts"]
        if set(f["packets"])!=set(ROIS) or set(f["visibility"])!=set(ROIS):raise ValueError("ROI coverage")
        for r,p in f["packets"].items():
            verify_packet(r,p,e["episode_id"])
            if p["candidates"]:
                if f["visibility"][r]!="visible" or f["view_role"]!="own" or f["patch"]!="toy-known":
                    raise ValueError("ineligible ROI packet")
                origin=p["evidence"]["signal"]["serial"]
                if origin>i:raise ValueError("future ROI packet")
                src=e["frames"][origin]
                if src["shot_id"]!=f["shot_id"] or src["packets"][r]!=p:
                    raise ValueError("ROI packet origin mismatch")
