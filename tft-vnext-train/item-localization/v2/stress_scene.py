"""Independent, more adversarial procedural rendering around item slots.
Synthetic/no Riot art. Test corruption family differs from train/calibration.
"""
import sys,io
from pathlib import Path
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from item_synthetic import draw_scene
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
from scipy.ndimage import uniform_filter1d

def overlap(a,b):
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]))
    return x*y/max(1,(a[2]-a[0])*(a[3]-a[1]))
def stress(seed,family='train'):
    base,hints=draw_scene(seed,'challenge');rng=np.random.default_rng(seed+902713)
    H,W=base.shape[:2];im=Image.fromarray(base).convert('RGB');d=ImageDraw.Draw(im)
    # Similar-looking markers, skill-like colored glyphs, rounded badges, busy strips near containers.
    yboxes=[h['truth_xyxy'] for h in hints];fake=[];groups={}
    for h in hints:groups.setdefault(h['container_id'],[]).append(h)
    for group,hs in groups.items():
        if rng.random()<.23:continue
        b=hs[int(rng.integers(len(hs)))]['truth_xyxy'];s=int(b[2]-b[0]);cx=(b[0]+b[2])//2;cy=(b[1]+b[3])//2
        for i in range(int(rng.integers(1,4))):
            for _ in range(16):
                xx=int(np.clip(cx+rng.integers(-2*s,2*s+1),0,W-s-1));yy=int(np.clip(cy+rng.integers(-2*s,2*s+1),0,H-s-1))
                r=(xx,yy,xx+s,yy+s)
                if all(overlap(r,t)<.08 and overlap(t,r)<.08 for t in yboxes):break
            else:continue
            c=tuple(int(x) for x in rng.integers(45,251,3));z=tuple(int(x) for x in rng.integers(5,120,3))
            style=int(rng.integers(0,4))
            if style==0:
                d.rectangle((xx,yy,xx+s-1,yy+s-1),fill=z);d.ellipse((xx+1,yy+1,xx+s-2,yy+s-2),fill=c,outline=(10,10,10))
            elif style==1:
                d.rectangle((xx,yy+s//3,xx+s-1,yy+2*s//3),fill=c,outline=(12,12,12));d.rectangle((xx,yy+2*s//3,xx+s-1,yy+s-1),fill=z)
            elif style==2:
                d.rectangle((xx,yy,xx+s-1,yy+s-1),fill=z,outline=c,width=max(1,s//8));d.line((xx,yy,xx+s-1,yy+s-1),fill=c,width=max(1,s//8))
            else:
                d.polygon([(xx+s//2,yy),(xx+s-1,yy+s//2),(xx+s//2,yy+s-1),(xx,yy+s//2)],fill=c);d.rectangle((xx+s//3,yy+s//3,xx+2*s//3,yy+2*s//3),fill=z)
            fake.append({'hint_id':f'fake:{seed}:{len(fake)}','hint_xyxy':list(r),'geometry_verified':False,'slot_kind':'unknown','owner_candidate_ids':[],'owner_relation_evidenced':False,'container_id':group})
    # Partial occlusion overlapping slots. Training/calibration uses solid blocks or hatch;
    # changed test family uses translucent scrims, circles and streak-like occlusion.
    if hints:
      for _ in range(int(rng.integers(2,7))):
        h=hints[int(rng.integers(len(hints)))];b=h['truth_xyxy'];s=int(b[2]-b[0])
        x=int(np.clip(b[0]+rng.integers(-s//2,s//2+1),0,W-2));y=int(np.clip(b[1]+rng.integers(-s//3,s//3+1),0,H-2))
        r=(x,y,min(W,x+int(rng.integers(max(4,s//2),max(5,2*s)))),min(H,y+int(rng.integers(max(4,s//2),max(5,2*s)))))
        c=tuple(int(x) for x in rng.integers(20,180,3))
        if family=='test':
            ov=Image.new('RGBA',(W,H),(0,0,0,0));od=ImageDraw.Draw(ov)
            if rng.random()<.55:od.rounded_rectangle(r,radius=max(2,s//3),fill=(*c,int(rng.integers(155,240))))
            else:od.ellipse(r,fill=(*c,int(rng.integers(190,255))),outline=(220,220,220,240))
            im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB');d=ImageDraw.Draw(im)
        else:
            d.rectangle(r,fill=c,outline=(22,22,22),width=1)
            if rng.random()<.45:
                for q in range(r[0],r[2],max(2,s//5)):d.line((q,r[1],q,r[3]-1),fill=tuple(min(255,t+40) for t in c),width=1)
        # Conservative unknown when sizable occlusion intersects designated slot, regardless of icon visibility.
        for h2 in hints:
            if overlap(h2['truth_xyxy'],r)>=.23:h2['truth_state']='unknown'
    if family=='test':
        arr=np.asarray(im,dtype=np.float32)
        # Directional smear and independent color cast; not used in training family.
        if rng.random()<.75:arr=uniform_filter1d(arr,size=int(rng.integers(2,5)),axis=int(rng.integers(0,2)),mode='reflect')
        arr=arr*rng.uniform(.72,1.25,3)[None,None,:]+rng.uniform(-18,18,3)[None,None,:]
        im=Image.fromarray(np.clip(arr,0,255).astype(np.uint8))
        if rng.random()<.35:im=ImageEnhance.Contrast(im).enhance(float(rng.uniform(.6,1.25)))
    else:
        if rng.random()<.65:im=im.filter(ImageFilter.GaussianBlur(float(rng.uniform(.0,1.2))))
    b=io.BytesIO();im.save(b,format='JPEG',quality=int(rng.integers(32,94) if family=='test' else rng.integers(42,97)));b.seek(0)
    return np.asarray(Image.open(b).convert('RGB')),hints,fake
