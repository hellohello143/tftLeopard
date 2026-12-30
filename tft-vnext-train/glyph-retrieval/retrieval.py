"""Synthetic-trained whole-token PCA retrieval, no per-character segmentation."""
from pathlib import Path
import re,json,math
import numpy as np
from scipy.ndimage import label
from PIL import Image
import glyph_model as glyph
ROOT=Path(__file__).resolve().parent
GRAMMAR=glyph.GRAMMAR
TH=(.40,.51,.62,.73)
FIELDS=list(GRAMMAR)
UNKNOWN="!"
CACHE=None

def line_feature(im,threshold,soft=None):
    ss=glyph.prep(im) if soft is None else soft
    if ss is None:return None
    h,w=ss.shape
    mask=ss>=threshold;labs,n=label(mask);good=np.zeros_like(mask)
    for k in range(1,n+1):
        yy,xx=np.where(labs==k)
        if len(xx)<7:continue
        hh=yy.max()-yy.min()+1;ww=xx.max()-xx.min()+1
        if hh>=h*.90 or ww>=w*.95:continue
        if ww<3 or hh<3:continue
        good[yy,xx]=True
    yy,xx=np.where(good)
    if not len(xx):return None
    x1,x2=max(0,xx.min()-1),min(w,xx.max()+2);y1,y2=max(0,yy.min()-1),min(h,yy.max()+2)
    box=ss[y1:y2,x1:x2]
    # Whole token image feature; even touching digits are retained as a single strip.
    feat=glyph.feature(box)
    # Keep shape information alongside PCA rather than treating length as grammar.
    aspect=float(np.log(max(1,box.shape[1])/max(1,box.shape[0])))
    density=float(good[y1:y2,x1:x2].mean())
    return np.r_[feat,aspect,density].astype(np.float32)

def _map(x,model):
    a=np.asarray(x,np.float32);p=(a[...,:-2]-model['mean'])@model['components'].T
    p=p/model['scale']
    # Shape guard: missing leading or trailing character should not go unnoticed.
    return np.c_[p,a[...,-2]*2.8,a[...,-1]*2.0].astype(np.float32)

def query_raw(im,field,w):
    if field not in FIELDS:return {'value':None,'score':None,'reason':'unsupported_field','raw':None,'alternatives':[]}
    soft=glyph.prep(im)
    if soft is None:return {'value':None,'score':None,'reason':'low_native_contrast','raw':None,'alternatives':[]}
    fs=[line_feature(im,t,soft) for t in TH]
    feats=[x for x in fs if x is not None]
    if len(feats)<2:return {'value':None,'score':None,'reason':'unstable_whole_roi','raw':None,'alternatives':[]}
    m=w[field];q=_map(np.stack(feats),m)
    p=m['proto'];d=(q*q).sum(1)[:,None]+m['norm'][None,:]-2*q@p.T
    d=np.maximum(d,0)
    group={}
    for row in d:
        # Retrieve nearest prototypes, retaining best competing class and density support.
        idx=np.argpartition(row,min(20,len(row)-1))[:20]
        idx=idx[np.argsort(row[idx])]
        labs=m['labels'][idx]
        best=labs[0]
        if best==UNKNOWN:continue
        alt=next((int(i) for i in idx if m['labels'][i]!=best),None)
        if alt is None:continue
        dd=float(row[idx[0]]);other=float(row[alt]);margin=(other-dd)/max(1.e-6,other)
        support=float(np.mean(labs[:8]==best))
        group.setdefault(str(best),[]).append((dd,margin,support))
    if not group:return {'value':None,'score':None,'reason':'unknown_prototypes','raw':None,'alternatives':[]}
    alts=[]
    for text,vs in group.items():
        if not re.fullmatch(GRAMMAR[field],text):continue
        arr=np.array(vs,np.float32);a={'text':text,'votes':len(vs),'distance':float(np.median(arr[:,0])),'margin':float(np.median(arr[:,1])),'support':float(np.median(arr[:,2]))}
        alts.append(a)
    alts.sort(key=lambda a:(-a['votes'],-a['margin'],-a['support'],a['distance']))
    if not alts or alts[0]['votes']<2:return {'value':None,'score':None,'reason':'no_whole_roi_stability','raw':None,'alternatives':alts[:5]}
    best=alts[0];other=alts[1]['votes'] if len(alts)>1 else 0
    if best['votes']==other:return {'value':None,'score':None,'reason':'competing_token_hypotheses','raw':None,'alternatives':alts[:5]}
    raw=np.array([best['votes']/len(TH),best['margin'],best['support'],math.log1p(best['distance']),(best['votes']-other)/len(TH),len(feats)/len(TH)],np.float32)
    val=best['text'] if field=='phase.round_raw' else int(best['text'])
    return {'value':val,'score':None,'reason':None,'raw':raw,'alternatives':alts[:5]}

def score_raw(d,field,m):
    if d['raw'] is None:return d
    z=float(d['raw']@m['gate_coef']+m['gate_intercept'])
    return {**d,'score':float(1/(1+np.exp(-np.clip(z,-700,700))))}

def load():
    with np.load(ROOT/'weights.npz',allow_pickle=False) as z:
        meta=json.loads(str(z['metadata']));out={}
        for i,f in enumerate(FIELDS):
            out[f]={k:z[f'{i}_{k}'] for k in ['proto','labels','mean','components','scale','norm','gate_coef','gate_intercept']}
            out[f]['threshold']=float('inf') if meta['thresholds'][f] is None else meta['thresholds'][f]
        return out

def predict_crop(crop,field):
    global CACHE
    if CACHE is None:CACHE=load()
    d=query_raw(crop,field,CACHE)
    if d['raw'] is None:return {k:v for k,v in d.items() if k!='raw'}
    d=score_raw(d,field,CACHE[field])
    if d['score']<CACHE[field]['threshold']:d={**d,'value':None,'reason':'below_synthetic_calibrated_acceptance_threshold'}
    return {k:v for k,v in d.items() if k!='raw'}
