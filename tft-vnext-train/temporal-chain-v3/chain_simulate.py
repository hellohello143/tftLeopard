"""Original generated sensor sequence families for chain and event verification.
Frozen prior models/data untouched. Stale packets may repeat even when the
synthetic human-visible state changes; their identical digest isn't independent."""
from __future__ import annotations
import sys,random,copy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"temporal-gap-v2"));sys.path.insert(0,str(ROOT/"temporal-filter"))
from gap_simulate import augmented_episode,NEW as GAP_NEW,mask,miss,rebuild_signal
from simulate import FIELDS,VALUES,digest,wrong_value,different
VERSION="generated-stale-rank-cue-v3"
# All source-family indices disjoint from prior sprint; separate field and event
# train/cal and locked test groups. No test labels are used to tune any gate.
COHORTS={}
def reg(name,n,offset,pattern,style):
    COHORTS[name]={"n":n,"offset":offset,"base":"rich_train" if pattern!="hard" else "rich_novel_stress",
                   "seed":400001+offset*13,"pattern":pattern,"style":style}
reg("chain_train_mixed",120,4000,"mixed","mixed")
reg("chain_train_stale",140,4500,"stale","overlay")
reg("chain_train_overlay",80,5000,"overlay","overlay")
reg("chain_cal_mixed",65,5500,"mixed","mixed")
reg("chain_cal_stale",65,6000,"stale","overlay")
reg("chain_cal_overlay",60,6500,"overlay","overlay")
reg("chain_evt_train_mixed",100,7000,"mixed","mixed")
reg("chain_evt_train_stale",100,7500,"stale","overlay")
reg("chain_evt_cal_mixed",60,8000,"mixed","mixed")
reg("chain_evt_cal_stale",60,8500,"stale","overlay")
reg("chain_test_mixed",75,9100,"mixed","mixed")
reg("chain_test_novel_hard",85,9600,"hard","hard")

def episode(split,index,steps=96):
    c=COHORTS[split];pattern=c["pattern"];hard=pattern=="hard";stale=pattern=="stale"
    # Register local metadata in this process only; does not modify frozen
    # generator code. augmented_episode uses source indices far outside prior.
    GAP_NEW[split]={k:c[k] for k in ("n","offset","base","seed","style")}
    e=augmented_episode(split,index,steps);rng=random.Random(c["seed"]+index*19009+733)
    frames=copy.deepcopy(e["frames"]);gold=copy.deepcopy(e["gold"]);events=e["events"]
    last_truth={};last_packet={};freeze_left={f:0 for f in FIELDS};lock_value={};lock_left={f:0 for f in FIELDS};k_last=None
    for i,(fr,g) in enumerate(zip(frames,gold)):
        key=(fr["shot_id"],fr["view_role"],fr["view_subject"],fr["hud_subject"],fr["phase"],fr["patch_scope"])
        if key!=k_last or fr["cut"]:
            last_truth.clear();last_packet.clear();lock_value.clear()
            freeze_left={f:0 for f in FIELDS};lock_left={f:0 for f in FIELDS}
        k_last=key
        for f in FIELDS:
            o=fr["fields"][f];vis=fr["view_role"]=="own" and fr["patch_scope"]=="toy-known" and o["visibility"]=="visible" and g[f]["eligible"]
            if not vis:
                last_truth.pop(f,None);last_packet.pop(f,None);lock_value.pop(f,None);freeze_left[f]=0;lock_left[f]=0;continue
            true=g[f]["value"];old=last_truth.get(f);changed=old is not None and old!=true
            last_truth[f]=true
            if not o.get("candidates"):continue # preserve missing OCR; never invent fresh observation during outage
            # A stale OCR/cache packet repeats byte-identically while underlying
            # visible state has changed. This is sensor evidence, not RGB pixels.
            if last_packet.get(f) and not freeze_left[f] and (changed and rng.random()<(.62 if hard else .36 if stale else .19) or rng.random()<(.06 if hard else .035)):
                freeze_left[f]=rng.randint(2,8 if hard else 5 if stale else 3)
            if freeze_left[f] and last_packet.get(f):
                fr["fields"][f]=copy.deepcopy(last_packet[f]);freeze_left[f]-=1;continue
            # Rank inversion in response to variable animation/overlay confusion.
            # Truth may appear as runner-up; a persistent wrong icon may be
            # overconfident, so repeated agreement alone is not proof.
            if changed and rng.random()<(.70 if hard else .34 if stale else .22) or not lock_left[f] and rng.random()<(.075 if hard else .035):
                w=old if old is not None and old!=true and rng.random()<.7 else wrong_value(rng,f,true)
                lock_value[f]=w if w!=true else different(rng,VALUES[f],true)
                lock_left[f]=rng.randint(1,8 if hard else 5 if stale else 3)
            if lock_left[f]:
                lock_left[f]-=1
                if lock_value[f]==true:lock_value[f]=different(rng,VALUES[f],true)
                wrong=lock_value[f];s=round(rng.uniform(.88 if hard else .78,.999),4)
                # Alternating rank/recovery episodes help distinguish uncertain
                # and strong sustained real evidence from a single false top.
                if rng.random()<(.22 if hard else .40):
                    cs=[{"value":true,"score":round(min(.999,s+.001),4)},{"value":wrong,"score":round(s-.02,4)}]
                else:
                    second=true if rng.random()<(.52 if hard else .79) else different(rng,VALUES[f],wrong)
                    cs=[{"value":wrong,"score":s},{"value":second,"score":round(max(.01,s-rng.uniform(.02,.25)),4)}]
                rebuild_signal(fr,f,cs,f"chain-rank:{i}")
            last_packet[f]=copy.deepcopy(fr["fields"][f])
            # Spurious action cues are visible detector candidates, never truth.
            # A hard family may present mutually conflicting cues.
            if rng.random()<(.15 if hard else .05 if stale else .025):
                from simulate import ACTIONS
                acts=rng.sample(list(ACTIONS[f]),2 if hard and rng.random()<.35 else 1)
                for j,act in enumerate(acts):
                    cue={"field":f,"action":act,"actor":"ownerA","score":round(rng.uniform(.82,.999),4),"pts":fr["pts"],
                         "signal_type":"synthetic_action_cue","cue_id":f"{fr['episode_id']}:{i}:{f}:distractor:{j}"}
                    cue["cue_sha256"]=digest(cue);fr["cues"].append(cue)
    # Exact packet source hash; distinct generator family IDs retained.
    bare=[{k:v for k,v in fr.items() if k not in ("source_sha256","grant_scope")} for fr in frames];h=digest(bare)
    for fr in frames:fr["source_sha256"]=h;fr["grant_scope"]="generated_original_local_training"
    return dict(e,source_sha256=h,frames=frames,gold=gold,events=events,generator_variant=pattern)

def dataset(split):
    for i in range(COHORTS[split]["n"]):yield episode(split,i)
