"""Fresh generated split seeds, same original shape generator; no previous heldout use."""
import importlib.util
from pathlib import Path
from prepare import VERSION,dump,prepare,sha
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('previous_generator',P.parent/'center-multislot-generated-comparison'/'fixtures.py')
gen=importlib.util.module_from_spec(spec);spec.loader.exec_module(gen)
def create(base,crowd):
    base.mkdir();src=base/'sources';src.mkdir();rows=[];prefix=60000 if crowd else 50000
    for part,num in gen.PARTS.items():
        offset={'train':1000,'calibration':2000,'locked_test':3000}[part]
        for k in range(num):
            seed=prefix+offset+k;im,boxes=gen.draw_frame(seed,k%4!=3,crowd);name=f'generated-{seed}.png';f=src/name;im.save(f);g=f'generated-{seed}'
            rows.append(dict(id=g,file=name,sha256=sha(f),frame_size=[gen.W,gen.H],partition=part,creator_group=g,video_group=g,match_group=g,duplicate_group=g,rights=dict(basis='generated_original',permission_reference='original synthetic abstract geometry, new frozen seeds',training_allowed=True,redistribute_allowed=False),scene='gameplay' if boxes else 'other',coverage='exhaustive_visible',review_region=[0,0,gen.W,gen.H],reviewers=['generated-fixture-A','generated-fixture-B'],review_status='adjudicated',verified_empty_actor_region=not boxes,bodies=boxes,ignore_regions=[]))
    manifest=base/'manifest.json';dump(manifest,dict(version=VERSION,split_policy='creator_disjoint',sources=rows));sp=base/'splits';r=prepare(manifest,src,sp);return src,sp,r
