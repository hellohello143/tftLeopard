"""Train-only masked anchor NCC, separate content viewport and HUD search region.
Offline diagnostic candidates only. No game truth, no live integration, no native profile approval.
"""
import numpy as np
from PIL import Image,ImageDraw
from scipy.signal import fftconvolve
from sklearn.cluster import KMeans

FIELDS=('phase.round_raw','lobby.level','economy.gold');N=640
# Historical text template extents drawn from train geometry only; context padding chosen algorithmically.
PADDING={'phase.round_raw':(15,4,18,10),'lobby.level':(17,9,14,10),'economy.gold':(15,9,17,10)}
# Search hypotheses express desired text placement, independent of content viewport.
REGIONS={'historical-bottom':{'phase.round_raw':[(.20,0,.80,.20)],'lobby.level':[(0,.56,.42,.99)],'economy.gold':[(.25,.56,.78,.99)]},'historical-top-shop':{'phase.round_raw':[(.18,0,.83,.20)],'lobby.level':[(0,.08,.48,.43)],'economy.gold':[(.18,.08,.83,.43)]},'broad-diagnostic':{'phase.round_raw':[(.15,0,.85,.24)],'lobby.level':[(0,.55,.50,.99),(0,.08,.50,.43)],'economy.gold':[(.2,.55,.87,.99),(.17,.08,.87,.43)]}}

def content_viewport(image,viewport=None,profile='historical-square'):
    w,h=image.size
    if viewport is None:viewport=(0,0,w,h)
    if len(viewport)!=4 or not all(isinstance(v,int) for v in viewport):raise ValueError('viewport coordinates must be integers')
    a,b,c,d=viewport
    if not(0<=a<c<=w and 0<=b<d<=h):raise ValueError('invalid content viewport')
    ww=c-a;hh=d-b
    if profile=='historical-square':
        if not(.95<=ww/hh<=1.05 and min(ww,hh)>=320):raise ValueError('unsupported historical viewport')
    elif profile=='explicit-native-16x9-diagnostic':
        if abs(ww/hh-16/9)>.02 or ww<960 or hh<540:raise ValueError('unsupported explicit native viewport')
    else:raise ValueError('unknown normalization profile')
    return image.convert('RGB').crop(viewport).resize((N,N),Image.Resampling.BILINEAR),viewport

def source_box(b,v):
    if b is None:return None
    x,y,X,Y=v;return [round(x+b[0]*(X-x)/N),round(y+b[1]*(Y-y)/N),round(x+b[2]*(X-x)/N),round(y+b[3]*(Y-y)/N)]

def image_feature(image):
    g=np.asarray(image.convert('L'),np.float32)/255;dx=np.abs(np.diff(g,axis=1,prepend=g[:,:1]));dy=np.abs(np.diff(g,axis=0,prepend=g[:1,:]));return g+.8*(dx+dy)

def crop_context(g,b,size,pad):
    a,z,c,d=b;w,h=size;l,t,r,bt=pad;tw=w+l+r;th=h+t+bt
    # Template origin relative to train text bbox; pad borders safely without reading outside image.
    x=a-l;y=z-t;out=np.pad(g,((40,40),(40,40)),mode='edge')[y+40:y+40+th,x+40:x+40+tw]
    if out.shape!=(th,tw):raise ValueError('template shape invalid')
    return out

def train(images,annotations):
    from collections import Counter
    g=[image_feature(x) for x in images];result={}
    for f in FIELDS:
        bs=[a[f] for a in annotations if a.get(f) is not None];sizes=Counter((b[2]-b[0],b[3]-b[1]) for b in bs);size=sizes.most_common(1)[0][0];w,h=size;l,t,r,bt=PADDING[f];mask=np.ones((h+t+bt,w+l+r),np.float32)
        # Remove text bearing region entirely; context contains panel borders and neighbouring anchors only.
        mask[t:t+h,l:l+w]=0
        tiles=[crop_context(x,a[f],size,PADDING[f]) for x,a in zip(g,annotations) if a.get(f) is not None]
        v=np.stack([q[mask.astype(bool)] for q in tiles]);q=(v-v.mean(1,keepdims=True))/np.maximum(.04,v.std(1,keepdims=True));km=KMeans(n_clusters=min(4,len(q)),n_init=5,random_state=12).fit(q)
        prototypes=[]
        for k in range(km.n_clusters):
            ix=np.where(km.labels_==k)[0];i=int(ix[np.argmin(np.sum((q[ix]-km.cluster_centers_[k])**2,axis=1))]);prototypes.append(tiles[i].astype(np.float32))
        result[f]={'size':size,'padding':PADDING[f],'mask':mask,'prototypes':np.stack(prototypes),'threshold':.6,'margin_threshold':.0}
    return {'fields':result,'version':'masked-context-ncc-r1','scales':[.82,1.,1.18]}

def resize_array(a,size,resample=Image.Resampling.BILINEAR):
    return np.asarray(Image.fromarray(a.astype(np.float32),mode='F').resize(size,resample),np.float32)

def search_region(g,f,cfg,scales,region):
    W,H=cfg['size'];L,T,R,B=cfg['padding'];seen=[]
    xlo,ylo,xhi,yhi=region;x0=round(xlo*N);y0=round(ylo*N);x1=round(xhi*N);y1=round(yhi*N)
    # Extend search band for template context. Padded field border is only used for edge cases.
    pad=40;gp=np.pad(g,((pad,pad),(pad,pad)),mode='edge');a=max(0,x0-32+pad);b=max(0,y0-28+pad);c=min(gp.shape[1],x1+32+pad);d=min(gp.shape[0],y1+28+pad);X=gp[b:d,a:c]
    for sc in scales:
        th,tw=cfg['mask'].shape;tw2=round(tw*sc);th2=round(th*sc)
        if tw2>X.shape[1] or th2>X.shape[0]:continue
        M=(resize_array(cfg['mask'],(tw2,th2),Image.Resampling.NEAREST)>.5).astype(np.float32);k=float(M.sum())
        sums=fftconvolve(X,M[::-1,::-1],mode='valid');sq=fftconvolve(X*X,M[::-1,::-1],mode='valid');den=np.sqrt(np.maximum(1e-6,sq-sums*sums/k))
        scores=[]
        for tile in cfg['prototypes']:
            z=resize_array(tile,(tw2,th2));mu=float((z*M).sum()/k);V=(z-mu)*M;norm=float(np.sqrt((V*V).sum()))
            if norm<1e-5:continue
            score=fftconvolve(X,V[::-1,::-1],mode='valid')/(den*norm);scores.append(np.clip(score,-1,1))
        if not scores:continue
        best=np.max(scores,axis=0);iw=round(W*sc);ih=round(H*sc);left=round(L*sc);top=round(T*sc)
        # Restrict candidate text bbox center to actual hypothesis band. Text extents fully in content.
        yy,xx=np.indices(best.shape);xx=xx+a-pad+left;yy=yy+b-pad+top
        good=(xx>=0)&(yy>=0)&(xx+iw<=N)&(yy+ih<=N)&(xx+iw/2>=x0)&(xx+iw/2<=x1)&(yy+ih/2>=y0)&(yy+ih/2<=y1)
        best=np.where(good,best,-2.)
        # Multiple distinct peaks per scale; exclude overlapping hypotheses.
        for _ in range(3):
            yi,xi=np.unravel_index(np.argmax(best),best.shape);s=float(best[yi,xi]);
            if s<-1:break
            bx=int(xx[yi,xi]);by=int(yy[yi,xi]);seen.append({'bbox':[bx,by,bx+iw,by+ih],'score':s,'scale':sc,'band':region})
            best[max(0,yi-ih//2):min(best.shape[0],yi+ih//2+1),max(0,xi-iw//2):min(best.shape[1],xi+iw//2+1)]=-2
    return seen

def iou(a,b):
    if a is None or b is None:return 0.
    x=max(0,min(a[2],b[2])-max(a[0],b[0]));y=max(0,min(a[3],b[3])-max(a[1],b[1]));i=x*y;u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i
    return i/u if u else 0.

def candidates(model,canonical,placement='historical-bottom'):
    if canonical.size!=(640,640):raise ValueError('canonical image must be 640 square')
    if placement not in REGIONS:raise ValueError('unknown HUD placement hypothesis')
    g=image_feature(canonical);out={}
    for f in FIELDS:
        cfg=model['fields'][f];peaks=[]
        for band in REGIONS[placement][f]:peaks.extend(search_region(g,f,cfg,model['scales'],band))
        peaks.sort(key=lambda z:z['score'],reverse=True);p=peaks[0] if peaks else None;runner=next((z for z in peaks[1:] if iou(z['bbox'],p['bbox'])<.3),None) if p else None
        margin=float(p['score']-(runner['score'] if runner else -1)) if p else 0.;accepted=bool(p and p['score']>=cfg['threshold'] and margin>=cfg['margin_threshold'])
        out[f]={'roi':p['bbox'] if accepted else None,'diagnostic_roi':p['bbox'] if p else None,'score':p['score'] if p else None,'margin':margin,'scale':p['scale'] if p else None,'reason':'anchor_candidate_only' if accepted else 'withheld_anchor_ambiguity_or_low_score','game_state':None}
    return out

def predict(model,image,viewport=None,profile='historical-square',placement='historical-bottom'):
    try:im,v=content_viewport(image,viewport,profile);p=candidates(model,im,placement)
    except ValueError as e:return {f:{'roi':None,'diagnostic_roi':None,'reason':str(e),'game_state':None} for f in FIELDS}
    return {f:dict(q,roi=source_box(q['roi'],v),diagnostic_roi=source_box(q['diagnostic_roi'],v),canonical_roi=q['roi'],canonical_diagnostic_roi=q['diagnostic_roi'],profile=profile,placement=placement) for f,q in p.items()}
