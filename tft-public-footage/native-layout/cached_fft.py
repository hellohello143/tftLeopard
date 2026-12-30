"""Exact full-resolution FFT reuse. One input transform and cached masked filters per region/scale.
Mathematical same masked NCC as slow reference, no new calibration or test-dependent thresholds.
"""
import numpy as np
from scipy.fft import rfft2,irfft2,next_fast_len
from localize import FIELDS,REGIONS,N,image_feature,iou
from fast import compile_templates

class CachedLocator:
    def __init__(self,model):
        self.model=model;self.templates=compile_templates(model);self.cache={}
    def region(self,gpad,f,sc,region):
        cfg=self.templates[f][sc][0];M=cfg['mask'];th,tw=M.shape;k=cfg['k'];x0,y0,x1,y1=[round(v*N) for v in region];pad=40;a=max(0,x0-32+pad);b=max(0,y0-28+pad);c=min(gpad.shape[1],x1+32+pad);d=min(gpad.shape[0],y1+28+pad);X=gpad[b:d,a:c];H,W=X.shape
        if th>H or tw>W:return []
        shape=(next_fast_len(H+th-1),next_fast_len(W+tw-1));key=(f,sc,H,W)
        if key not in self.cache:
            # Frequency-domain filters independent of input image.
            fm=rfft2(M[::-1,::-1],s=shape);fv=rfft2(cfg['vecs'][:,::-1,::-1],s=shape,axes=(-2,-1));self.cache[key]=(fm,fv)
        fm,fv=self.cache[key];fx=rfft2(X,s=shape);fx2=rfft2(X*X,s=shape);sl=(slice(th-1,H),slice(tw-1,W));sums=irfft2(fx*fm,s=shape)[sl];sq=irfft2(fx2*fm,s=shape)[sl];den=np.sqrt(np.maximum(1e-6,sq-sums*sums/k));vals=irfft2(fx[None]*fv,s=shape,axes=(-2,-1))[:,sl[0],sl[1]];best=np.clip(np.max(vals,axis=0)/den,-1,1)
        iw,ih=cfg['width'],cfg['height'];left,top=cfg['l'],cfg['t'];yy,xx=np.indices(best.shape);xx=xx+a-pad+left;yy=yy+b-pad+top;good=(xx>=0)&(yy>=0)&(xx+iw<=N)&(yy+ih<=N)&(xx+iw/2>=x0)&(xx+iw/2<=x1)&(yy+ih/2>=y0)&(yy+ih/2<=y1);best=np.where(good,best,-2.);out=[]
        for _ in range(3):
            yi,xi=np.unravel_index(np.argmax(best),best.shape);s=float(best[yi,xi]);
            if s<-1:break
            bx=int(xx[yi,xi]);by=int(yy[yi,xi]);out.append({'bbox':[bx,by,bx+iw,by+ih],'score':s,'scale':sc,'band':region});best[max(0,yi-ih//2):min(best.shape[0],yi+ih//2+1),max(0,xi-iw//2):min(best.shape[1],xi+iw//2+1)]=-2
        return out
    def predict(self,image,placement='historical-bottom',fields=FIELDS):
        if image.size!=(640,640):raise ValueError('canonical image required')
        gpad=np.pad(image_feature(image),((40,40),(40,40)),mode='edge');out={}
        for f in fields:
            cfg=self.model['fields'][f];peaks=[]
            for band in REGIONS[placement][f]:
                for sc in self.model['scales']:peaks.extend(self.region(gpad,f,sc,band))
            peaks.sort(key=lambda z:z['score'],reverse=True);p=peaks[0] if peaks else None;runner=next((z for z in peaks[1:] if iou(z['bbox'],p['bbox'])<.3),None) if p else None;margin=float(p['score']-(runner['score'] if runner else -1.)) if p else 0.;accept=bool(p and p['score']>=cfg['threshold'] and margin>=cfg['margin_threshold']);out[f]={'roi':p['bbox'] if accept else None,'diagnostic_roi':p['bbox'] if p else None,'score':p['score'] if p else None,'margin':margin,'scale':p['scale'] if p else None,'reason':'anchor_candidate_only' if accept else 'withheld_anchor_ambiguity_or_low_score','game_state':None}
        return out
