"""Fresh generated dense source families, with added correlated OCR outages."""
from __future__ import annotations
import sys,random,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"temporal-sampling-v4"));sys.path.insert(0,str(ROOT/"temporal-filter"))
from dense_simulate import episode as dense_episode,empty
from simulate import FIELDS,digest
COHORTS={"dev_mixed":(35,"mixed",1000),"dev_outage":(30,"novel_shift",1500),"reserve_mixed":(55,"mixed",2000),"reserve_novel_outage":(50,"novel_shift",2500)}
VERSION="generated-reserve-outage-v5"
def episode(split,index,steps=360):
    n,base,offset=COHORTS[split];e=dense_episode(base,offset+index,steps)
    if split not in ("dev_outage","reserve_novel_outage"):return dict(e,variant=split)
    rng=random.Random(710001+offset*11+index*13007);hard=split=="reserve_novel_outage"
    frames=copy.deepcopy(e["frames"]);scout=copy.deepcopy(e["scout"]);gold=e["gold"]
    left=0;affected=set()
    for i,(fr,s,g) in enumerate(zip(frames,scout,gold)):
        if not left and rng.random()<(.030 if hard else .022):
            left=rng.randint(8,30 if hard else 20);affected=set(rng.sample(list(FIELDS),rng.randint(2,5 if hard else 4)))
        if left:
            for f in affected:
                if fr["fields"][f]["visibility"]=="visible" and g[f]["eligible"]:
                    fr["fields"][f]=empty("visible")
            # Cheap visual proxy may fire repeatedly during OCR outage because
            # there is visual motion/overlay, not useful recognition evidence.
            if rng.random()<(.75 if hard else .55):
                s["change_score"]=max(s["change_score"],round(rng.uniform(.66,.99),4))
            left-=1
    bare=[{k:v for k,v in fr.items() if k not in ("source_sha256","grant_scope")} for fr in frames];h=digest(bare)
    for fr in frames:fr["source_sha256"]=h;fr["grant_scope"]="generated_original_local_training"
    return dict(e,frames=frames,source_sha256=h,scout=scout,scout_digest=digest(scout),variant=split)
def dataset(split):
    for i in range(COHORTS[split][0]):yield episode(split,i)
