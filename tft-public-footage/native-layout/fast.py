"""Coarse-to-fine anchor search: exact full-resolution scoring only near coarse peaks.
No learned parameters changed. Frozen thresholds reused; not new independent accuracy test.
"""
import numpy as np
from PIL import Image
from scipy.signal import fftconvolve
from numpy.lib.stride_tricks import sliding_window_view
from localize import FIELDS,REGIONS,N,image_feature,resize_array,iou,source_box,content_viewport

# Cache resized templates and mask vectors across frames. Private learned context remains in memory.
def compile_templates(model):
    compiled={}
    for f in FIELDS:
        cfg=model['fields'][f];compiled[f]={}
        W,H=cfg['size'];L,T,R,B=cfg['padding'];h,w=cfg['mask'].shape
        for s in model['scales']:
            items=[]
            for factor in (1,2):
                tw=round(w*s/factor);th=round(h*s/factor);M=(resize_array(cfg['mask'],(tw,th),Image.Resampling.NEAREST)>.5).astype(np.float32);k=float(M.sum());V=[]
                for tile in cfg['prototypes']:
                    z=resize_array(tile,(tw,th));mu=float((z*M).sum()/k);a=(z-mu)*M;norm=float(np.sqrt((a*a).sum()));
                    if norm>1e-5:V.append(a/norm)
                items.append({'mask':M,'k':k,'vecs':np.stack(V),'width':round(W*s/factor),'height':round(H*s/factor),'l':round(L*s/factor),'t':round(T*s/factor)})
            compiled[f][s]=items
    return compiled

def coarse_peaks(g,config,region):
    F=2;n=320;x0,y0,x1,y1=[round(v*n) for v in region];pad=20;gp=np.pad(g,((pad,pad),(pad,pad)),mode='edge');a=max(0,x0-17+pad);b=max(0,y0-15+pad);c=min(gp.shape[1],x1+17+pad);d=min(gp.shape[0],y1+15+pad);X=gp[b:d,a:c];M=config['mask'];k=config['k']
    if M.shape[0]>X.shape[0] or M.shape[1]>X.shape[1]:return []
    sums=fftconvolve(X,M[::-1,::-1],mode='valid');sq=fftconvolve(X*X,M[::-1,::-1],mode='valid');den=np.sqrt(np.maximum(1e-6,sq-sums*sums/k));p=np.max([fftconvolve(X,v[::-1,::-1],mode='valid')/den for v in config['vecs']],axis=0);p=np.clip(p,-1,1)
    iw=config['width'];ih=config['height'];yy,xx=np.indices(p.shape);xx=xx+a-pad+config['l'];yy=yy+b-pad+config['t'];good=(xx>=0)&(yy>=0)&(xx+iw<=n)&(yy+ih<=n)&(xx+iw/2>=x0)&(xx+iw/2<=x1)&(yy+ih/2>=y0)&(yy+ih/2<=y1);p=np.where(good,p,-2.)
    out=[]
    for j in range(4):
        y,x=np.unravel_index(np.argmax(p),p.shape);s=float(p[y,x]);
        if s<-1:break
        out.append((int(xx[y,x])*2,int(yy[y,x])*2,s));p[max(0,y-ih//2):min(p.shape[0],y+ih//2+1),max(0,x-iw//2):min(p.shape[1],x+iw//2+1)]=-2
    return out

def refine(gpad,config,ax,ay,scale,band):
    # Candidate text origin coarse error ±4 pixels, exact same masked centered NCC as full locator.
    pad=40;M=config['mask'];h,w=M.shape;iw,ih=config['width'],config['height'];l,t=config['l'],config['t'];x0=max(0,ax-4);x1=min(640-iw,ax+4);y0=max(0,ay-4);y1=min(640-ih,ay+4)
    if x1<x0 or y1<y0:return None
    X=gpad[y0-t+pad:y1-t+pad+h,x0-l+pad:x1-l+pad+w];S=fftconvolve(X,M[::-1,::-1],mode='valid');Sq=fftconvolve(X*X,M[::-1,::-1],mode='valid');den=np.sqrt(np.maximum(1e-6,Sq-S*S/config['k']));p=np.max([fftconvolve(X,v[::-1,::-1],mode='valid')/den for v in config['vecs']],axis=0);p=np.clip(p,-1,1)
    yy,xx=np.indices(p.shape);xx+=x0;yy+=y0;b0,b1,b2,b3=[v*640 for v in band];good=(xx+iw/2>=b0)&(xx+iw/2<=b2)&(yy+ih/2>=b1)&(yy+ih/2<=b3);p=np.where(good,p,-2.);y,x=np.unravel_index(np.argmax(p),p.shape);s=float(p[y,x]);
    if s<-1:return None
    a=int(xx[y,x]);b=int(yy[y,x]);return {'bbox':[a,b,a+iw,b+ih],'score':s,'scale':scale,'band':band}

def fast_candidates(model,compiled,canonical,placement='historical-bottom',fields=FIELDS):
    if canonical.size!=(640,640):raise ValueError('canonical image required')
    g=image_feature(canonical);gpad=np.pad(g,((40,40),(40,40)),mode='edge');coarse=resize_array(g,(320,320));out={}
    for f in fields:
        cfg=model['fields'][f];peaks=[]
        for band in REGIONS[placement][f]:
            for sc in model['scales']:
                exact,small=compiled[f][sc]
                for a,b,s in coarse_peaks(coarse,small,band):
                    q=refine(gpad,exact,a,b,sc,band)
                    if q is not None:peaks.append(q)
        peaks.sort(key=lambda r:r['score'],reverse=True);p=peaks[0] if peaks else None;runner=next((z for z in peaks[1:] if iou(z['bbox'],p['bbox'])<.3),None) if p else None;margin=float(p['score']-(runner['score'] if runner else -1.)) if p else 0.;accepted=bool(p and p['score']>=cfg['threshold'] and margin>=cfg['margin_threshold']);out[f]={'roi':p['bbox'] if accepted else None,'diagnostic_roi':p['bbox'] if p else None,'score':p['score'] if p else None,'margin':margin,'scale':p['scale'] if p else None,'reason':'anchor_candidate_only' if accepted else 'withheld_anchor_ambiguity_or_low_score','game_state':None}
    return out
