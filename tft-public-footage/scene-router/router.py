"""Offline evidence router: no final game state, no live automation, no value labels."""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier
import io

KNOWN=('board_shop','board_no_shop')
CLASSES=(*KNOWN,'choice_overlay','menu','loading','obstructed_overlay')
ALL_FIELDS=('phase.round_raw','lobby.level','economy.gold','shop.slots','board.units')
LAYOUT={'board_shop':ALL_FIELDS,'board_no_shop':('phase.round_raw','board.units')}

def pooled(im,box,w,h):
    W,H=im.size;b=tuple(round(v*s) for v,s in zip(box,[W,H,W,H]));q=np.array(im.crop(b).resize((w*3,h*3),Image.Resampling.BILINEAR),np.float32)/255
    lum=q@np.array([.299,.587,.114],np.float32);sat=q.max(2)-q.min(2);dx=np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]));dy=np.abs(np.diff(lum,axis=0,prepend=lum[:1,:]));z=[]
    for a in [lum,sat,dx,dy]:z.extend([a.reshape(h,3,w,3).mean((1,3)).ravel(),a.reshape(h,3,w,3).max((1,3)).ravel()])
    return np.concatenate(z).astype(np.float32)

def features(im):
    return np.concatenate([pooled(im,(0,0,1,1),12,8),pooled(im,(.09,.78,.91,1),12,4),pooled(im,(.15,.15,.85,.8),9,6)])

def support_features(im):
    # Lower-dimensional global descriptors; no per-value OCR, ID, filenames or frame metadata.
    return np.concatenate([pooled(im,(0,0,1,1),6,5),pooled(im,(.08,.78,.92,1),8,3)])

def augment(im):
    yield im
    yield im.resize((440,440),Image.Resampling.BILINEAR).resize(im.size,Image.Resampling.BILINEAR)
    b=io.BytesIO();im.save(b,'JPEG',quality=56);b.seek(0);yield Image.open(b).convert('RGB')

def fit_real(ims,labels):
    x=[];y=[];s=[]
    for im,label in zip(ims,labels):
        for v in augment(im):x.append(features(v));y.append(label);s.append(support_features(v))
    model=make_pipeline(StandardScaler(),LogisticRegression(C=.05,class_weight='balanced',max_iter=400,random_state=20));model.fit(np.stack(x),y)
    s=np.stack(s);mu=s.mean(0);std=np.maximum(.05,s.std(0));z=(s-mu)/std
    return {'classifier':model,'support_mean':mu,'support_std':std,'support_vectors':z,'score_threshold':.65,'distance_threshold':1.0}

def real_raw(model,im):
    pp=model['classifier'].predict_proba(features(im)[None,:])[0];i=int(np.argmax(pp));scene=str(model['classifier'].classes_[i]);q=(support_features(im)-model['support_mean'])/model['support_std'];dist=float(np.min(np.sqrt(np.mean((model['support_vectors']-q)**2,axis=1))))
    return scene,float(pp[i]),dist

def synthetic(seed,scene,size=None):
    # Original generic shapes: no Riot UI, assets, labels, icons, text, or screenshots.
    r=np.random.default_rng(seed);w,h=size or [(512,384),(640,640),(640,360),(800,450),(768,576)][int(r.integers(5))]
    base=r.integers(20,180,3);panel=r.integers(12,85,3);edge=r.integers(90,230,3)
    def col(c,amp=30):return tuple(np.clip(c+r.integers(-amp,amp+1,3),0,255).astype(int))
    raw=np.clip(np.asarray(base)*.68+r.integers(0,255,(20,30,3))*.32,0,255).astype('uint8');im=Image.fromarray(raw).resize((w,h),Image.Resampling.BICUBIC);d=ImageDraw.Draw(im)
    sx=float(r.uniform(-.04,.04));sy=float(r.uniform(-.05,.02))
    def box(a,b,c,e):return (round(a*w),round(b*h),round(c*w),round(e*h))
    def rect(a,b,c,e,fill,outline=None):d.rectangle(box(a,b,c,e),fill=fill,outline=outline,width=max(1,round(h*.003)))
    def line(a,b,c,e,co):d.line([round(a*w),round(b*h),round(c*w),round(e*h)],fill=co,width=max(1,round(h*.003)))
    board=scene in ('board_shop','board_no_shop','choice_overlay','obstructed_overlay')
    if board:
        rect(.12+sx,.12,.87+sx,.78+sy,col(base,35),col(edge))
        for j in range(5):
            for i in range(7):
                x=.18+i*.095+(j%2)*.025+sx;y=.21+j*.10+sy;pts=[(x-.038,y-.027),(x,y-.046),(x+.038,y-.027),(x+.038,y+.027),(x,y+.046),(x-.038,y+.027)]
                d.polygon([(round(a*w),round(b*h)) for a,b in pts],fill=col(base,35),outline=col(base,65))
        for i in range(int(r.integers(4,20))):
            x,y=r.uniform(.2,.78),r.uniform(.2,.7);d.ellipse(box(x,y,x+.04,y+.06),fill=col(edge,55),outline=col(panel));line(x,y-.012,x+.045,y-.012,col(edge))
        rect(.29+sx,.005,.72+sx,.065,col(panel),col(edge))
        for i in range(7):rect(.9,.09+i*.105,.99,.15+i*.105,col(panel,20),col(edge,50))
    if scene in ('board_shop','obstructed_overlay','choice_overlay'):
        rect(.1+sx,.81+sy,.89+sx,.975,col(panel),col(edge))
        for i in range(5):
            x=.21+i*.127+sx;rect(x,.85+sy,x+.118,.96,col(panel,25),col(edge,45));
            if r.random()<.8:rect(x+.01,.86+sy,x+.105,.925,col(base,75),col(edge,50))
    elif scene=='board_no_shop':
        rect(.45,.865+sy,.555,.935+sy,col(panel),col(edge))
    if scene=='choice_overlay':
        # Variable two/three/four central cards, some board still visible; not a game-specific prompt.
        n=int(r.integers(2,5));gap=.02;size=(.72-(n-1)*gap)/n;x=.14
        for i in range(n):rect(x,.25+sy,x+size,.73+sy,col(panel,25),col(edge,40));d.ellipse(box(x+.04,.30+sy,x+size-.04,.48+sy),fill=col(edge,50));line(x+.03,.56,x+size-.03,.56,col(edge));x+=size+gap
    elif scene=='menu':
        # Navigation panels plus hard-negative tile strips.
        rect(.05,.07,.95,.94,col(panel,35),col(edge));rect(.06,.08,.25,.91,col(base,45),col(edge))
        for j in range(int(r.integers(3,8))):rect(.28,.13+j*.09,.92,.19+j*.09,col(base,50),col(edge,45))
        if r.random()<.6:
            for i in range(5):rect(.22+i*.145,.84,.345+i*.145,.95,col(base,80),col(edge))
    elif scene=='loading':
        if r.random()<.5:rect(0,0,1,1,col(panel,10))
        else:
            for i in range(8):rect(.05+i*.116,.33,.155+i*.116,.67,col(base,70),col(edge))
        rect(.2,.88,.8,.915,col(panel),col(edge));rect(.2,.88,.2+.6*r.random(),.915,col(edge))
    elif scene=='obstructed_overlay':
        # Overlay hides a large portion of the central board/HUD; position varied.
        x=float(r.uniform(.04,.38));y=float(r.uniform(.08,.58));rect(x,y,min(.99,x+r.uniform(.55,.80)),min(.99,y+r.uniform(.39,.60)),col(panel,15),col(edge));
        for j in range(3):line(x+.03,min(.96,y+.08+j*.095),min(.96,x+.49),min(.96,y+.08+j*.095),col(edge,30))
    if r.random()<.35:im=im.filter(ImageFilter.GaussianBlur(float(r.uniform(.3,1.15))))
    if r.random()<.3:b=io.BytesIO();im.save(b,'JPEG',quality=int(r.integers(40,85)));b.seek(0);im=Image.open(b).convert('RGB')
    return im

def synthetic_rows(start,n):
    for j in range(n):
        for i,scene in enumerate(CLASSES):yield synthetic(start+j*len(CLASSES)+i,scene),scene

def fit_synthetic(start,n):
    xs=[];ys=[]
    for im,scene in synthetic_rows(start,n):xs.append(features(im));ys.append(scene)
    model=ExtraTreesClassifier(n_estimators=140,max_depth=20,min_samples_leaf=2,class_weight='balanced',max_features='sqrt',random_state=45,n_jobs=1);model.fit(np.stack(xs),ys);return model

def synth_raw(model,im):
    p=model.predict_proba(features(im)[None,:])[0];i=int(p.argmax());return str(model.classes_[i]),float(p[i])

def route(real,synth,image,viewport=None,include_probe=True):
    # Historic pack supports square source only. Synthetic probe is diagnostic, not evidence
    # authorizing routing on unknown modern geometries. Explicit viewport loses no current geometry check.
    if viewport is not None:
        a,b,c,d=viewport
        if not(0<=a<c<=image.width and 0<=b<d<=image.height):return {'scene':'unknown','allowed_fields':[],'reason':'invalid_viewport','game_state':None}
        image=image.crop(viewport)
    im=image.convert('RGB');s,prob=synth_raw(synth,im) if include_probe else (None,None)
    if not(.95<=im.width/im.height<=1.05 and min(im.size)>=320):return {'scene':'unknown','allowed_fields':[],'reason':'unsupported_historical_geometry','synthetic_probe':s,'synthetic_score':prob,'game_state':None}
    im=im.resize((640,640),Image.Resampling.BILINEAR);r,p,d=real_raw(real,im)
    accepted=p>=real['score_threshold'] and d<=real['distance_threshold']
    scene=r if accepted else 'unknown'
    return {'scene':scene,'candidate_scene':r,'score':p,'support_distance':d,'reason':'candidate_only' if accepted else 'out_of_support_or_low_score','allowed_fields':list(LAYOUT.get(scene,())),'synthetic_probe':s,'synthetic_score':prob,'game_state':None}
