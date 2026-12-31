"""Original abstract procedural geometry; no gameplay/source artwork."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import hashlib
import sys
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'supervised-body-detector-v2'))
from prepare import VERSION,dump,prepare,sha
W,H=192,128
PARTS={'train':32,'calibration':12,'locked_test':16}
def body(b,zone='field'):
    return dict(bbox_xyxy_px=list(b),kind='visible_actor',visibility='clear',zone_hint=zone,identity=None,owner=None,cell=None)
def draw_frame(seed,positive,crowd):
    rng=np.random.default_rng(seed)
    px=rng.integers(8,43,(H,W,3),dtype=np.uint8);im=Image.fromarray(px);d=ImageDraw.Draw(im)
    # Low-contrast non-target lines/dots.
    for _ in range(18):
        x,y=int(rng.integers(0,W)),int(rng.integers(0,H))
        d.line((x,y,min(W-1,x+int(rng.integers(1,10))),y),fill=(55,53,52),width=1)
    boxes=[]
    if not positive:return im,boxes
    if crowd:
        gx=int(rng.integers(2,10))*8;gy=int(rng.integers(2,10))*8
        for dx,dy in ((0,0),(4,0),(0,4),(4,4)):
            x,y=gx+dx,gy+dy;co=tuple(int(v) for v in rng.integers(160,250,3))
            d.rectangle((x,y,x+2,y+2),fill=co);boxes.append(body([x,y,x+3,y+3]))
        # One separately visible larger shape well away from dense grid.
        centers=[(int(rng.integers(130,175)),int(rng.integers(20,108)))]
    else:
        centers=[];count=int(rng.integers(1,5))
        while len(centers)<count:
            x,y=int(rng.integers(18,W-18)),int(rng.integers(18,H-18))
            if all(abs(x-u)>32 or abs(y-v)>38 for u,v in centers):centers.append((x,y))
    for i,(x,y) in enumerate(centers):
        w,h=int(rng.integers(12,23)),int(rng.integers(16,29));l=x-w//2;t=y-h//2;r=l+w;b=t+h
        color=tuple(int(v) for v in rng.integers(160,250,3))
        if rng.integers(2):d.ellipse((l,t,r-1,b-1),fill=color)
        else:d.rectangle((l,t,r-1,b-1),fill=color)
        boxes.append(body([l,t,r,b],'bench' if i%2 else 'field'))
    return im,boxes
def create(base,crowd):
    base.mkdir();src=base/'sources';src.mkdir();rows=[]
    offsets={'train':1000,'calibration':2000,'locked_test':3000};prefix=10000 if crowd else 0
    for part,num in PARTS.items():
        for k in range(num):
            seed=prefix+offsets[part]+k;im,boxes=draw_frame(seed,k%4!=3,crowd);name=f'generated-{seed}.png';path=src/name;im.save(path)
            group=f'generated-{seed}';r=dict(id=group,file=name,sha256=sha(path),frame_size=[W,H],partition=part,creator_group=group,video_group=group,match_group=group,duplicate_group=group,rights=dict(basis='generated_original',permission_reference='original synthetic abstract geometry for software experiment',training_allowed=True,redistribute_allowed=False),scene='gameplay' if boxes else 'other',coverage='exhaustive_visible',review_region=[0,0,W,H],reviewers=['generated-fixture-A','generated-fixture-B'],review_status='adjudicated',verified_empty_actor_region=not boxes,bodies=boxes,ignore_regions=[])
            rows.append(r)
    doc=dict(version=VERSION,split_policy='creator_disjoint',sources=rows);manifest=base/'manifest.json';dump(manifest,doc);splits=base/'splits';receipt=prepare(manifest,src,splits)
    return doc,src,splits,receipt
