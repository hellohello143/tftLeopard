"""Offline field-specific stage visibility gate; no gameplay state or numeric truth labels."""
import io,math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageFont
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier

FIELD='phase.round_raw';BASE=640

def _pool(im,b,w,h):
    q=np.asarray(im.crop(b).resize((w*3,h*3),Image.Resampling.BILINEAR),np.float32)/255;lum=q@np.array([.299,.587,.114],np.float32);sat=q.max(2)-q.min(2);dx=np.abs(np.diff(lum,axis=1,prepend=lum[:,:1]));dy=np.abs(np.diff(lum,axis=0,prepend=lum[:1,:]));z=[]
    for a in [lum,sat,dx,dy]:
        z.extend([a.reshape(h,3,w,3).mean((1,3)).ravel(),a.reshape(h,3,w,3).max((1,3)).ravel(),np.array([a.mean(),a.std(),np.max(a)])])
    return np.concatenate(z).astype(np.float32)

def feats(im,box):
    a,b,c,d=box;cx=(a+c)//2;cy=(b+d)//2
    # Local stage text, outline/context, and stage-strip evidence. No coordinates as features.
    return np.concatenate([_pool(im,(a,b,c,d),8,5),_pool(im,(max(0,cx-42),0,min(640,cx+42),45),12,6),_pool(im,(145,0,482,55),18,4)])

def positive_variants(im):
    yield im
    yield im.resize((480,480),Image.Resampling.BILINEAR).resize((640,640),Image.Resampling.BILINEAR)
    buf=io.BytesIO();im.save(buf,'JPEG',quality=62);buf.seek(0);yield Image.open(buf).convert('RGB')

def occlude(im,box,seed,style):
    """Completely obscures the central glyph-bearing box, optionally whole top strip.
    Draw independent randomized geometry or procedural content; exact text value never read.
    """
    rng=np.random.default_rng(seed);out=im.copy();d=ImageDraw.Draw(out);a,b,c,e=box;w=c-a;h=e-b
    if style=='solid_full':cov=(max(0,a-int(rng.integers(45,110))),0,min(640,c+int(rng.integers(55,120))),int(rng.integers(27,75)))
    elif style=='tight_block':cov=(max(0,a-2),max(0,b-1),min(640,c+2),min(640,e+1))
    elif style=='text_bar':cov=(max(0,a-12),0,min(640,c+int(rng.integers(12,45))),int(rng.integers(25,55)))
    elif style=='texture':cov=(max(0,a-4),max(0,b-2),min(640,c+4),min(640,e+4))
    elif style=='blur_erase':cov=(max(0,a-4),max(0,b-2),min(640,c+4),min(640,e+3))
    elif style=='glyph_cover':cov=(a+3,b+1,c-3,min(e,b+15)) # central glyph-bearing region, not outer border
    elif style=='wide_banner':cov=(int(rng.integers(70,150)),0,int(rng.integers(460,620)),int(rng.integers(28,100)))
    elif style=='patterned_card':cov=(max(0,a-15),max(0,b-5),min(640,c+10),min(640,e+12))
    else:raise ValueError(style)
    x0,y0,x1,y1=cov;col=tuple(int(x) for x in rng.integers(8,210,3));d.rectangle(cov,fill=col)
    if style in {'texture','patterned_card'}:
        v=rng.integers(0,255,(max(2,(y1-y0)//3),max(2,(x1-x0)//3),3),dtype='uint8');q=Image.fromarray(v).resize((x1-x0,y1-y0),Image.Resampling.BILINEAR);out.paste(q,(x0,y0));d=ImageDraw.Draw(out)
    if style=='text_bar':
        font=ImageFont.load_default(size=int(rng.integers(9,15)));d.text((x0+3,y0+4),str(rng.choice(['INFO','LIVE','MENU','2-1','3-5','WAIT','00:00'])),fill=tuple(int(x) for x in rng.integers(150,255,3)),font=font)
    elif style=='blur_erase':
        q=im.crop(cov).resize((1,1),Image.Resampling.BOX).resize((x1-x0,y1-y0));out.paste(q,(x0,y0))
    elif style=='patterned_card':
        d.rectangle((x0+2,y0+2,x1-2,y1-2),outline=(200,185,135));d.line((x0+2,y0+7,x1-2,y0+12),fill=(35,35,40),width=3)
    elif style=='wide_banner':
        d.line((x0+8,y1-8,x1-8,y1-8),fill=(200,165,105),width=2)
    return out

TRAIN_STYLES=('solid_full','tight_block','text_bar','texture','blur_erase','glyph_cover')
HOLDOUT_STYLES=(*TRAIN_STYLES,'wide_banner','patterned_card')

def fit(images,boxes,candidates):
    x=[];y=[]
    for i,(im,b) in enumerate(zip(images,boxes)):
        for v in positive_variants(im):
            for q in candidates:
                x.append(feats(v,q));y.append(int(tuple(q)==tuple(b)))
        for j,style in enumerate(TRAIN_STYLES):
            # Two fresh seed variants per style, both candidate positions negative once true value is covered.
            for k in range(2):
                v=occlude(im,b,450000+i*100+j*2+k,style)
                for q in candidates:x.append(feats(v,q));y.append(0)
    model=ExtraTreesClassifier(n_estimators=140,max_depth=18,min_samples_leaf=2,class_weight='balanced',max_features='sqrt',random_state=44,n_jobs=1);model.fit(np.stack(x),y)
    return {'clf':model,'threshold':.5,'candidates':[list(b) for b in candidates],'version':'stage-visible-r1'}

def score(model,im,roi):
    if roi is None or list(roi) not in model['candidates']:return {'accepted':False,'score':None,'reason':'missing_or_unsupported_roi'}
    if im.size!=(640,640):return {'accepted':False,'score':None,'reason':'invalid_canonical_geometry'}
    q=float(model['clf'].predict_proba(feats(im,roi)[None,:])[0,1]);return {'accepted':q>=model['threshold'],'score':q,'reason':'candidate_visible' if q>=model['threshold'] else 'occluded_or_unfamiliar'}

NATIVE_PROFILE={'name':'experimental-16x9-anisotropic-rf100','aspect_ratio':16/9,'min_width':960,'min_height':540,'requires_explicit_opt_in':True,'derivation':'historical square capture normalized by x/y independently; no Copilot fitting'}
def normalize_frame(im,profile=None):
    im=im.convert('RGB');w,h=im.size
    if profile is None:
        if not(.95<=w/h<=1.05 and min(w,h)>=320):raise ValueError('unsupported viewport; reviewed profile required')
    elif profile==NATIVE_PROFILE['name']:
        if abs(w/h-16/9)>.02 or w<960 or h<540:raise ValueError('invalid explicit 16:9 native profile')
    else:raise ValueError('unrecognized profile')
    return im.resize((640,640),Image.Resampling.BILINEAR) if im.size!=(640,640) else im

def source_box(b,size):
    if b is None:return None
    return [round(v*s/640) for v,s in zip(b,[size[0],size[1],size[0],size[1]])]
