"""Deterministic synthetic SENSOR PACKETS only, not footage or a TFT simulator.

No Riot assets, game telemetry, model images, or external material. The labels
are generated separately from model inputs. The arbitrary values in this toy
domain exercise timing, masking, correlated measurement errors and decisions.
"""
from __future__ import annotations
import argparse, hashlib, json, random
from pathlib import Path

VERSION="toy-sensor-v2"
FIELDS=("stage","gold","level","shop","item")
ROIS={"stage":[8,8,60,27],"gold":[292,390,350,427],"level":[25,383,74,430],
      "shop":[128,405,620,463],"item":[6,185,105,384]}
SHOPS=tuple("|".join(x) for x in ("a b c","a c d","b b e","c a e","d e d","e a b","d c a","b c e","a e c"))
ITEMS=("bench:sword","bench:bow","u1:sword","u2:bow","u1:completed","u2:completed","bench:completed","empty")
STAGES=tuple(f"{s}-{r}" for s in range(1,6) for r in range(1,7))
LEVELS=tuple(str(i) for i in range(1,11))
VALUES={"stage":STAGES,"gold":tuple(str(i) for i in range(0,101)),"level":LEVELS,"shop":SHOPS,"item":ITEMS}
ACTIONS={"stage":("phase_advance","phase_skip"),"gold":("income","buy","reroll","xp","sale","mixed"),
         "level":("xp","automatic_level"),"shop":("reroll","new_round","lock_release"),"item":("equip","move","combine","temporary_grant","transform")}
SEEDS={"train":12001,"calibration":24001,"test":36001,"ood":48001,
       "train_shift":61001,"cal_shift":72001,"fresh_test":83001,"fresh_ood":94001,"fresh_stress":105001,"event_train":116001,"event_shift_train":127001,"event_cal":138001,"event_shift_cal":149001,"event_test":160001,"event_shift_test":171001,"event_stress_test":182001,"rich_train":193001,"rich_cal":204001,"rich_shift_cal":215001,"rich_test":226001,"rich_shift_test":237001,"rich_novel_stress":248001,"rich_event_test":259001,"rich_event_shift_test":270001,"rich_event_novel_stress":281001}
SIZES={"train":130,"calibration":44,"test":60,"ood":50,
       "train_shift":110,"cal_shift":48,"fresh_test":72,"fresh_ood":62,"fresh_stress":40,"event_train":130,"event_shift_train":110,"event_cal":60,"event_shift_cal":60,"event_test":75,"event_shift_test":65,"event_stress_test":40,"rich_train":140,"rich_cal":55,"rich_shift_cal":55,"rich_test":75,"rich_shift_test":65,"rich_novel_stress":45,"rich_event_test":75,"rich_event_shift_test":65,"rich_event_novel_stress":40}

def canonical(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
def clamp(a,l=0.0,h=1.0): return max(l,min(h,a))
def different(rng,options,old):
    return rng.choice(tuple(x for x in options if x!=old))
def wrong_value(rng,field,true):
    if field in ("gold","level"):
        return str(min(100 if field=="gold" else 10,max(0 if field=="gold" else 1,int(true)+rng.choice((-10,-2,-1,1,2,10) if field=="gold" else (-2,-1,1,2))))) if true not in ("0","100","1","10") else different(rng,VALUES[field],true)
    return different(rng,VALUES[field],true)
def advance(rng,field,true):
    if field=="stage":
        return STAGES[(STAGES.index(true)+1)%len(STAGES)],rng.choice(ACTIONS[field])
    if field=="gold":
        cause=rng.choice(ACTIONS[field]); delta=(rng.randint(1,9) if cause in ("income","sale") else -rng.randint(1,6) if cause in ("buy","reroll","xp") else rng.choice((-5,3,8)))
        return str(max(0,min(100,int(true)+delta))),cause
    if field=="level": return str(min(10,int(true)+1)),rng.choice(ACTIONS[field])
    return different(rng,VALUES[field],true),rng.choice(ACTIONS[field])

def episode(split,index,steps=96):
    """Yield input frames and separately held annotations. Source hash is packet-level
    content address, not claimed media/RGB hash. Each episode is an independent toy family."""
    assert split in SEEDS
    rng=random.Random(SEEDS[split]+index*9973)
    ood=split in ("ood","train_shift","cal_shift","fresh_ood","fresh_stress","event_shift_train","event_shift_cal","event_shift_test","event_stress_test"); stress=split in ("fresh_stress","event_stress_test"); eid=f"{split}-{index:04}"
    # New, pre-separated richer-corruption experiment. Styles change the
    # synthetic sensor process but are not emitted to the algorithm.
    rich=split.startswith("rich_")
    style=(index%4 if split in ("rich_train","rich_cal","rich_shift_cal","rich_shift_test") else 0)
    if split in ("rich_shift_cal","rich_shift_test","rich_event_shift_test"):style=1+index%3
    if rich:ood=style in (2,3)
    if split in ("rich_novel_stress","rich_event_novel_stress"):ood=True;stress=True;style=4
    extra_rate=(.10 if style==1 else .04 if style==3 else .15 if style==4 else 0.)
    extra_burst=(2 if style==3 else 3 if style==4 else 0)
    extra_conf=(.06 if style==3 else .10 if style==4 else -.05 if style==1 else 0.)
    extra_missing=(.035 if style in (1,3) else .075 if style==4 else 0.)
    tempo=(1.55 if style==1 else 1.4 if style==4 else 1.)
    state={"stage":rng.choice(STAGES[:8]),"gold":str(rng.randint(12,56)),"level":str(rng.randint(3,6)),
           "shop":rng.choice(SHOPS),"item":rng.choice(ITEMS)}
    previous={}; burst={f:0 for f in FIELDS}; falseval={}; last_signal={}
    frames=[]; gold=[]; events=[]; pts=0; shot=0; lastrole=None; phase="planning"
    quality="clear"
    for step in range(steps):
        # Irregular true presentation timestamps and abrupt edits. Distinct shot/owner
        # changes are explicit upstream metadata, not a claimed scene-classifier result.
        pts+=rng.choice((350,450,500,500,550,650))
        if step in (49,) and index%3==0: pts+=2100
        role="own"
        if 27<=step<32 and index%2==0: role="scout"
        if 61<=step<65 and index%4==0: role="replay"
        if 79<=step<81 and index%5==0: role="unknown"
        explicit_cut=(step in (0,44,71) and (step==0 or index%2==0))
        if lastrole is not None and role!=lastrole: explicit_cut=True
        if explicit_cut: shot+=1
        lastrole=role
        if step%13==0 or explicit_cut:
            quality=rng.choices(["clear","blur","overlay"],[.54,.28,.18] if not ood else [.3,.43,.27])[0]
        if step%17==0: phase="planning" if (step//17)%2==0 else "combat"
        changed={}
        if step>0:
            for field in FIELDS:
                prob={"stage":.045,"gold":.13,"level":.045,"shop":.09,"item":.065}[field]
                if rng.random()<prob*(1.30 if ood else 1.0)*tempo:
                    before=state[field]; after,cause=advance(rng,field,before)
                    if after!=before:
                        state[field]=after; changed[field]=(before,after,cause)
        frame=dict(episode_id=eid,source_class="synthetic_observation",pts=pts,time_base=[1,1000],
                   shot_id=f"{eid}:{shot}",cut=explicit_cut,view_role=role,
                   view_subject="ownerA" if role=="own" else "foreignB" if role=="scout" else None,
                   hud_subject="ownerA" if role=="own" else None,
                   phase=phase,patch_scope="toy-known",quality=quality,fields={},cues=[])
        labels={}
        for field in FIELDS:
            true=state[field]
            visibility="visible"
            if role!="own": visibility="foreign_or_unknown"
            elif rng.random()<(.055 if not ood else .095)+(0.11 if quality=="overlay" else 0)+extra_missing:
                visibility=rng.choice(("hidden","occluded","unreadable"))
            # HUD is not physically readable throughout combat, and missing slots
            # are not empty. Treat visibility mask as truth in this SENSOR exercise.
            if role=="own" and phase=="combat" and field in ("shop",) and rng.random()<.28:
                visibility="hidden"
            visible=visibility=="visible"
            prev=previous.get(field)
            if field in changed and prev and prev["visible"] and visible and prev["shot_id"]==frame["shot_id"] and prev["phase"]==phase and pts-prev["pts"]<=1500:
                old,new,cause=changed[field]
                events.append(dict(field=field,old=old,new=new,cause=cause,pts=pts,shot_id=frame["shot_id"],subject="ownerA"))
            labels[field]={"value":true if visible else None,"eligible":visible,"visibility":visibility}
            previous[field]={"visible":visible,"shot_id":frame["shot_id"],"phase":phase,"pts":pts}
            if not visible:
                frame["fields"][field]={"visibility":visibility,"candidates":[],"evidence":None}
                last_signal.pop(field,None); burst[field]=0
                continue
            dup=field in last_signal and not explicit_cut and field not in changed and rng.random()<.10
            if dup:
                packet=last_signal[field]
            else:
                # A correlated false recognition can persist across independent samples,
                # including overconfident wrong predictions. OOD shifts both error
                # process and apparent score, not just additive noise.
                if burst[field]>0: burst[field]-=1; error=True; wrong=falseval[field]
                else:
                    rate={"clear":.13,"blur":.30,"overlay":.24}[quality]+(.13 if ood else 0)+(.10 if stress else 0)+extra_rate
                    error=rng.random()<rate
                    wrong=wrong_value(rng,field,true)
                    if error and rng.random()<(.22 if not ood else .62 if stress else .45):
                        burst[field]=rng.randint(1,5 if not ood else (13 if stress else 8)+extra_burst); falseval[field]=wrong
                if wrong==true: wrong=different(rng,VALUES[field],true)
                top=wrong if error else true
                # Sometimes true candidate absent from top-k, never added by history.
                second=true if error and rng.random()<(0.78 if not ood else .64) else wrong_value(rng,field,top)
                if second==top: second=different(rng,VALUES[field],top)
                center=(.76 if error else .87)-(.12 if quality=="blur" else .04 if quality=="overlay" else 0)+(.13 if error and ood else 0)+(.05 if error and stress else 0)+(extra_conf if error else 0.)
                if error and rng.random()<.20: center+=.14
                score=clamp(rng.gauss(center-(.08 if style==4 and not error and step%19<9 else 0.),.11),.35,.998)
                margin=clamp(rng.gauss(.16 if error else .30,.13),.015,.60)
                candidates=[{"value":top,"score":round(score,4)},{"value":second,"score":round(max(.01,score-margin),4)}]
                signal={"synthetic_only":True,"episode":eid,"serial":step,"field":field,"bbox_xyxy_px":ROIS[field],"candidate_packet":candidates}
                packet={"signal":signal,"signal_sha256":digest(signal),"candidates":candidates}
                last_signal[field]=packet
            frame["fields"][field]={"visibility":visibility,"candidates":packet["candidates"],
                                    "evidence":{"bbox_xyxy_px":ROIS[field],"signal":packet["signal"],"signal_sha256":packet["signal_sha256"]}}
            if field in changed and rng.random()<(.66 if not ood else .45):
                _,_,real=changed[field]
                false=rng.random()<(.06 if not ood else .19)
                cue_action=different(rng,ACTIONS[field],real) if false else real
                cue_score=clamp(rng.gauss(.94 if not false else .77+(.11 if ood else 0),.07))
                cue={"field":field,"action":cue_action,"actor":"ownerA","score":round(cue_score,4),"pts":pts,
                     "signal_type":"synthetic_action_cue","cue_id":f"{eid}:{step}:{field}:action"}
                cue["cue_sha256"]=digest(cue)
                frame["cues"].append(cue)
            elif rng.random()<(.012 if not ood else .025):
                cue={"field":field,"action":rng.choice(ACTIONS[field]),"actor":"ownerA","score":round(clamp(rng.gauss(.78,.13)),4),"pts":pts,
                     "signal_type":"synthetic_action_cue","cue_id":f"{eid}:{step}:{field}:distractor"}
                cue["cue_sha256"]=digest(cue); frame["cues"].append(cue)
        frames.append(frame); gold.append(labels)
    # Exact digest of canonical input packet list BEFORE adding its source pointer.
    sh=digest(frames)
    for frame in frames:
        frame["source_sha256"]=sh
        frame["grant_scope"]="generated_original_local_training"
    return {"episode_id":eid,"source_sha256":sh,"frames":frames,"gold":gold,"events":events,"dataset_class":"synthetic_only"}

def dataset(split,n=None,steps=96):
    for i in range(SIZES[split] if n is None else n):
        yield episode(split,i,steps)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--out",type=Path,required=True); ap.add_argument("--n",type=int,default=2); ap.add_argument("--steps",type=int,default=96); a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for split in SEEDS:
        with (a.out/f"{split}.jsonl").open("x") as f,(a.out/f"{split}-gold.jsonl").open("x") as g:
            for e in dataset(split,a.n,a.steps):
                f.write(json.dumps({k:e[k] for k in ("episode_id","source_sha256","frames","dataset_class")},separators=(",",":"))+"\n")
                g.write(json.dumps({k:e[k] for k in ("episode_id","gold","events")},separators=(",",":"))+"\n")
if __name__=="__main__": main()
