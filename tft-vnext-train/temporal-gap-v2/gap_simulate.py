"""Independent generated sensor packet corruption families.
No real game footage, asset, identity, or protected material. The expanded
corruptions are constructed on disjoint base-generator episode seed ranges.
Gold stays separate; missing OCR is not a hidden or absent game object."""
from __future__ import annotations
import sys,random,json,hashlib,copy
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]/"temporal-filter";sys.path.insert(0,str(BASE))
from simulate import episode as base_episode, dataset as base_dataset,FIELDS,ROIS,VALUES,wrong_value,different,digest,SEEDS,SIZES

NEW={
 "gap_mixed_train":dict(n=140,offset=1000,base="rich_train",seed=301001,style="mixed"),
 "gap_overlay_train":dict(n=100,offset=1500,base="rich_train",seed=311001,style="overlay"),
 "gap_mixed_cal":dict(n=55,offset=2000,base="rich_train",seed=321001,style="mixed"),
 "gap_overlay_cal":dict(n=55,offset=2500,base="rich_train",seed=331001,style="overlay"),
 "gap_moderate_test":dict(n=65,offset=3000,base="rich_train",seed=341001,style="mixed"),
 "gap_hard_test":dict(n=75,offset=3500,base="rich_novel_stress",seed=351001,style="hard")
}
VERSION="generated-ocr-gap-v2"
def mask(frame,gold,field,reason):
    frame["fields"][field]={"visibility":reason,"candidates":[],"evidence":None}
    gold[field]={"value":None,"eligible":False,"visibility":reason}
def miss(frame,field):
    # ROI visible to a human, sensor does not yield a candidate. No fake
    # evidence hash. The gold value remains eligible and separate.
    frame["fields"][field]={"visibility":"visible","candidates":[],"evidence":None}
def rebuild_signal(frame,field,cs,serial):
    sig={"synthetic_only":True,"episode":frame["episode_id"],"serial":serial,"field":field,
         "bbox_xyxy_px":ROIS[field],"candidate_packet":cs}
    frame["fields"][field]={"visibility":"visible","candidates":cs,
                            "evidence":{"bbox_xyxy_px":ROIS[field],"signal":sig,"signal_sha256":digest(sig)}}
def augmented_episode(split,index,steps=96):
    c=NEW[split];style=c["style"];hard=style=="hard";overlay_style=style=="overlay"
    rng=random.Random(c["seed"]+index*17011)
    e=base_episode(c["base"],c["offset"]+index,steps)
    name=f"{split}:{index:04}"
    frames=copy.deepcopy(e["frames"]);gold=copy.deepcopy(e["gold"]);old_events=e["events"]
    drops={f:0 for f in FIELDS};overlay_left=0;covered=set();wrong_lock={};shot_serial=0;old_key=None;time_extra=0;camera_left=0;camera_role=None;patch_left=0
    index_by_old_pts={};gaps=0
    for step,(frame,labels) in enumerate(zip(frames,gold)):
        oldpts=frame["pts"];index_by_old_pts[oldpts]=step
        frame["episode_id"]=name
        # Original synthetic packet references need a new episode ID and
        # content address; exact repeated packets remain exact duplicates.
        for f,o in frame["fields"].items():
            if o["evidence"] is not None:
                sig=o["evidence"]["signal"];sig["episode"]=name
                o["evidence"]["signal_sha256"]=digest(sig)
        if step>0 and rng.random()<(.06 if hard else .025 if overlay_style else .018):
            time_extra+=rng.randint(1600,3500);gaps+=1
        frame["pts"]=oldpts+time_extra
        # Disjoint view/edit disruptions; no assumption that same overlay
        # means same POV or that a replay is a new event.
        if not camera_left and step>0 and rng.random()<(.065 if hard else .038 if overlay_style else .025):
            camera_left=rng.randint(2,8 if hard else 5);camera_role=rng.choice(("scout","replay","unknown"))
        inject_cut=step>0 and rng.random()<(.07 if hard else .04 if overlay_style else .025)
        if camera_left:
            frame["view_role"]=camera_role;frame["view_subject"]="foreignB" if camera_role=="scout" else None
            frame["hud_subject"]=None;frame["phase"]="unknown"
            for f in FIELDS:mask(frame,labels,f,"foreign_or_unknown")
            camera_left-=1
        # Unknown patch scope is test of fail closed behavior, not a
        # claim of a real patch classifier. Leave current candidates when
        # present to verify the scope gate itself.
        if not patch_left and step>0 and rng.random()<(.028 if hard else .008):
            patch_left=rng.randint(1,5)
        if patch_left:
            frame["patch_scope"]="toy-unseen";patch_left-=1
            for f in FIELDS:labels[f]={"value":None,"eligible":False,"visibility":"unsupported_patch"}
        # Overlay persists across frames, partially covering particular HUD
        # regions and imposing systematic false detections on other regions.
        if not overlay_left and rng.random()<(.10 if hard else .067 if overlay_style else .04):
            overlay_left=rng.randint(4,15 if hard else 10 if overlay_style else 7)
            covered=set(rng.sample(list(FIELDS),rng.randint(1,3 if hard else 2)))
            wrong_lock={}
        if overlay_left:
            frame["quality"]="overlay"
            for f in FIELDS:
                if frame["view_role"]!="own" or frame["patch_scope"]!="toy-known":continue
                if f in covered:mask(frame,labels,f,"occluded")
                elif labels[f]["eligible"] and rng.random()<(.38 if hard else .23 if overlay_style else .13):
                    true=labels[f]["value"]
                    if f not in wrong_lock or wrong_lock[f]==true:
                        w=wrong_value(rng,f,true);wrong_lock[f]=w if w!=true else different(rng,VALUES[f],true)
                    w=wrong_lock[f]
                    sc=round(rng.uniform(.80,.999 if hard else .97),4)
                    cs=[{"value":w,"score":sc}]
                    if rng.random()<(.32 if hard else .72):
                        cs.append({"value":true,"score":round(max(.01,sc-rng.uniform(.06,.35)),4)})
                    else:
                        other=different(rng,VALUES[f],w)
                        cs.append({"value":other,"score":round(max(.01,sc-rng.uniform(.06,.35)),4)})
                    rebuild_signal(frame,f,cs,f"overlay:{step}")
            overlay_left-=1
        for f in FIELDS:
            if frame["fields"][f]["visibility"]!="visible" or not labels[f]["eligible"]:
                drops[f]=0;continue
            if not drops[f] and rng.random() < (.095 if hard else .07 if overlay_style else .045)+(.04 if frame["quality"]=="blur" else .07 if frame["quality"]=="overlay" else 0):
                drops[f]=rng.randint(1,9 if hard else 6 if overlay_style else 4)
            if drops[f]:
                miss(frame,f);drops[f]-=1
        # Update camera identity and hard-cut marker for every discontinuity.
        # Original shot still contributes to the key; no future lookahead.
        k=(frame["shot_id"],frame["view_role"],frame["view_subject"],frame["hud_subject"],frame["patch_scope"])
        edge=(k!=old_key) or inject_cut or frame["cut"]
        if edge:shot_serial+=1
        old_key=k;frame["shot_id"]=f"{name}:shot{shot_serial}";frame["cut"]=bool(edge)
        # Rebind cues, dropping them when view/field physically masked.
        cues=[]
        for cue in frame["cues"]:
            f=cue["field"]
            if frame["view_role"]!="own" or frame["patch_scope"]!="toy-known" or frame["fields"][f]["visibility"]!="visible":continue
            cue["pts"]=frame["pts"];cue["cue_id"]=name+":"+str(step)+":"+f+":"+cue["action"]
            cue.pop("cue_sha256",None);cue["cue_sha256"]=digest(cue);cues.append(cue)
        frame["cues"]=cues
    events=[]
    for old in old_events:
        i=index_by_old_pts[old["pts"]]
        if i<1:continue
        f=old["field"];a,b=frames[i-1],frames[i]
        if not gold[i-1][f]["eligible"] or not gold[i][f]["eligible"]:continue
        if a["shot_id"]!=b["shot_id"] or a["phase"]!=b["phase"] or b["pts"]-a["pts"]>1500:continue
        ev=dict(old,pts=b["pts"],shot_id=b["shot_id"]);events.append(ev)
    # Canonical synthetic packet digest. All frames are rebuilt as a new source,
    # and no train/cal/test family shares a parent episode index.
    bare=[{k:v for k,v in f.items() if k not in ("source_sha256","grant_scope")} for f in frames]
    sh=digest(bare)
    for f in frames:f["source_sha256"]=sh;f["grant_scope"]="generated_original_local_training"
    return {"episode_id":name,"source_sha256":sh,"frames":frames,"gold":gold,"events":events,"dataset_class":"synthetic_only","generator_variant":style}
def dataset(split):
    if split not in NEW:
        yield from base_dataset(split);return
    for i in range(NEW[split]["n"]):yield augmented_episode(split,i)
def size(split):return NEW[split]["n"] if split in NEW else SIZES[split]
