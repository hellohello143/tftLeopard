"""Dense original generated sensor stream and separate cheap scout proxy.
Neither represents real video/pixels. Current recognition packets are expensive
observations for scheduling; scout records contain no recognized values."""
from __future__ import annotations
import sys,random,copy,json,math
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]/"temporal-filter";sys.path.insert(0,str(BASE))
from simulate import FIELDS,ROIS,VALUES,ACTIONS,STAGES,SHOPS,ITEMS,advance,wrong_value,different,digest,clamp
VERSION="dense-generated-scene-sensor-v4"
COHORTS={"dev":(35,610001),"mixed":(55,620001),"novel_shift":(50,630001)}
STEPS=360
def signal(name,i,f,cs):
    sig={"synthetic_only":True,"episode":name,"serial":i,"field":f,"bbox_xyxy_px":ROIS[f],"candidate_packet":cs}
    return {"visibility":"visible","candidates":cs,"evidence":{"bbox_xyxy_px":ROIS[f],"signal":sig,"signal_sha256":digest(sig)}}
def empty(reason):return {"visibility":reason,"candidates":[],"evidence":None}
def episode(split,index,steps=STEPS):
    n,seed=COHORTS[split];rng=random.Random(seed+index*104729);hard=split=="novel_shift";name=f"dense-{split}:{index:04}"
    state={"stage":rng.choice(STAGES[:8]),"gold":str(rng.randint(12,56)),"level":str(rng.randint(3,6)),"shop":rng.choice(SHOPS),"item":rng.choice(ITEMS)}
    old_visibility={};last_packet={};bad_left={f:0 for f in FIELDS};wrong_lock={};miss_left={f:0 for f in FIELDS};cache_left={f:0 for f in FIELDS}
    overlay_left=0;covered=set();camera_left=0;camera_role=None;unknown_patch_left=0
    frames=[];gold=[];events=[];scouts=[];pts=0;shot=0;last_key=None;quality="clear";motion_tail=0
    for i in range(steps):
        pts+=100
        if i and rng.random()<(.014 if hard else .006):pts+=rng.choice((300,500,900,1600))
        # Truth evolves independent of recognition schedule.
        changed={}
        if i:
            for f in FIELDS:
                rate={"stage":.008,"gold":.028,"level":.009,"shop":.021,"item":.015}[f]*(1.3 if hard else 1.)
                if rng.random()<rate:
                    old=state[f];new,cause=advance(rng,f,old)
                    if new!=old:state[f]=new;changed[f]=(old,new,cause)
        phase="planning" if i//80%2==0 else "combat"
        if not camera_left and i and rng.random()<(.022 if hard else .011):
            camera_left=rng.randint(4,22 if hard else 16);camera_role=rng.choice(("scout","replay","unknown"))
        role=camera_role if camera_left else "own"
        if camera_left:camera_left-=1
        if not unknown_patch_left and i and rng.random()<(.008 if hard else .001):unknown_patch_left=rng.randint(4,16)
        patch="toy-unseen" if unknown_patch_left else "toy-known"
        if unknown_patch_left:unknown_patch_left-=1
        subject="ownerA" if role=="own" else "foreignB" if role=="scout" else None
        hud="ownerA" if role=="own" else None
        key=(role,subject,hud,patch,phase)
        cut=key!=last_key or i and rng.random()<(.025 if hard else .012)
        if cut:
            shot+=1;last_packet.clear();wrong_lock.clear()
            bad_left={f:0 for f in FIELDS};miss_left={f:0 for f in FIELDS};cache_left={f:0 for f in FIELDS}
        last_key=key
        if i%35==0 or cut:quality=rng.choices(("clear","blur","overlay"),(.55,.30,.15) if not hard else (.30,.40,.30))[0]
        if not overlay_left and rng.random()<(.04 if hard else .022):
            overlay_left=rng.randint(6,35 if hard else 22);covered=set(rng.sample(list(FIELDS),rng.randint(1,3 if hard else 2)))
        effective_quality="overlay" if overlay_left else quality
        frame={"episode_id":name,"source_class":"synthetic_observation","pts":pts,"time_base":[1,1000],"shot_id":f"{name}:{shot}",
               "cut":bool(cut),"view_role":role,"view_subject":subject,"hud_subject":hud,"phase":phase,"patch_scope":patch,
               "quality":effective_quality,"fields":{},"cues":[]}
        labels={}
        for f in FIELDS:
            true=state[f];visibility="visible"
            if role!="own":visibility="foreign_or_unknown"
            elif overlay_left and f in covered:visibility="occluded"
            elif rng.random()<(.016 if hard else .008):visibility=rng.choice(("occluded","unreadable","hidden"))
            if phase=="combat" and f=="shop" and (i%13<4):visibility="hidden"
            eligible=visibility=="visible" and patch=="toy-known"
            labels[f]={"value":true if eligible else None,"eligible":eligible,"visibility":visibility if patch=="toy-known" else "unsupported_patch"}
            prev=old_visibility.get(f)
            if f in changed and eligible and prev and prev["eligible"] and prev["shot_id"]==frame["shot_id"] and pts-prev["pts"]<=1500:
                old,new,cause=changed[f];events.append({"field":f,"old":old,"new":new,"cause":cause,"pts":pts,"shot_id":frame["shot_id"],"subject":"ownerA"})
            old_visibility[f]={"eligible":eligible,"shot_id":frame["shot_id"],"pts":pts}
            if visibility!="visible":
                frame["fields"][f]=empty(visibility);last_packet.pop(f,None);bad_left[f]=miss_left[f]=cache_left[f]=0;continue
            # Unknown patch may contain known-looking candidates; policy must
            # gate them based on unsupported scope, not oracle gold.
            if not miss_left[f] and rng.random()<(.030 if hard else .018)+(.013 if effective_quality=="overlay" else 0):
                miss_left[f]=rng.randint(3,23 if hard else 12)
            if miss_left[f]:
                miss_left[f]-=1;frame["fields"][f]=empty("visible");continue
            if f in changed and f in last_packet and rng.random()<(.65 if hard else .25):
                cache_left[f]=rng.randint(3,22 if hard else 10)
            if cache_left[f] and f in last_packet:
                cache_left[f]-=1;frame["fields"][f]=copy.deepcopy(last_packet[f])
            elif f in last_packet and rng.random()<(.10 if hard else .05):
                frame["fields"][f]=copy.deepcopy(last_packet[f])
            else:
                quality_error={"clear":.13,"blur":.28,"overlay":.23}[effective_quality]+(.14 if hard else 0)
                if bad_left[f]:
                    bad_left[f]-=1;bad=True;wrong=wrong_lock[f]
                else:
                    bad=rng.random()<quality_error;wrong=wrong_value(rng,f,true)
                    if bad and rng.random()<(.30 if hard else .20):
                        bad_left[f]=rng.randint(3,29 if hard else 16);wrong_lock[f]=wrong
                if wrong==true:wrong=different(rng,VALUES[f],true)
                top=wrong if bad else true
                second=true if bad and rng.random()<(.58 if hard else .80) else wrong_value(rng,f,top)
                if second==top:second=different(rng,VALUES[f],top)
                center=(.78 if bad else .88)-(.10 if effective_quality=="blur" else .04 if effective_quality=="overlay" else 0.)+(.11 if bad and hard else 0.)
                score=round(clamp(rng.gauss(center,.10),.35,.998),4)
                margin=round(clamp(rng.gauss(.17 if bad else .28,.12),.015,.55),4)
                cs=[{"value":top,"score":score},{"value":second,"score":round(max(.01,score-margin),4)}]
                frame["fields"][f]=signal(name,i,f,cs);last_packet[f]=copy.deepcopy(frame["fields"][f])
            if eligible and f in changed and rng.random()<(.42 if hard else .67):
                old,new,cause=changed[f];false=rng.random()<(.22 if hard else .07)
                action=different(rng,ACTIONS[f],cause) if false else cause
                cue={"field":f,"action":action,"actor":"ownerA","score":round(clamp(rng.gauss(.90 if not false else .84,.075)),4),
                     "pts":pts,"signal_type":"synthetic_action_cue","cue_id":f"{name}:{i}:{f}:cue"}
                cue["cue_sha256"]=digest(cue);frame["cues"].append(cue)
            elif eligible and rng.random()<(.021 if hard else .008):
                cue={"field":f,"action":rng.choice(ACTIONS[f]),"actor":"ownerA","score":round(rng.uniform(.72,.99),4),
                     "pts":pts,"signal_type":"synthetic_action_cue","cue_id":f"{name}:{i}:{f}:distractor"}
                cue["cue_sha256"]=digest(cue);frame["cues"].append(cue)
        if overlay_left:overlay_left-=1
        # Cheap noisy visual-change proxy. It does not expose changed field,
        # underlying values, cue, true event or recognition candidate. Different
        # false positive/miss calibration under novel shift.
        motion=bool(changed) and role=="own" and rng.random()>(.45 if hard else .16)
        if motion:motion_tail=rng.randint(1,4)
        if motion_tail:
            scout_score=rng.gauss(.77 if not hard else .63,.16);motion_tail-=1
        else:
            scout_score=rng.gauss(.23 if not hard else .35,.15)
            if rng.random()<(.10 if hard else .05)+(0.07 if effective_quality=="overlay" else 0):scout_score+=.45
        cut_hint=bool(cut and rng.random()>(.35 if hard else .10) or rng.random()<(.03 if hard else .008))
        if cut_hint:scout_score=max(scout_score,rng.uniform(.72,.98))
        scouts.append({"pts":pts,"change_score":round(clamp(scout_score),4),"cut_hint":cut_hint,
                       "quality_hint":effective_quality if rng.random()>.15 else "unknown"})
        frames.append(frame);gold.append(labels)
    h=digest(frames)
    for fr in frames:fr["source_sha256"]=h;fr["grant_scope"]="generated_original_local_training"
    return {"episode_id":name,"source_sha256":h,"frames":frames,"gold":gold,"events":events,"dataset_class":"synthetic_only",
            "scout":scouts,"scout_digest":digest(scouts)}
def dataset(split):
    for i in range(COHORTS[split][0]):yield episode(split,i)
