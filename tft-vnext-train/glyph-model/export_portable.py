"""Trusted local training artifact -> numeric NPZ, plus synthetic roundtrip verification."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import json,hashlib,math
from pathlib import Path
import numpy as np
import joblib
import glyph_model as gm
import portable_predict as pp
ROOT=Path(__file__).resolve().parent
w=joblib.load(ROOT/'weights.joblib') # own locally trained artifact only
a={}
def lr(key,x):
    a[key+'_coef']=x.coef_;a[key+'_intercept']=x.intercept_
    if hasattr(x,'classes_'):a[key+'_classes']=np.asarray(x.classes_)
lr('linear',w['classifier']);lr('cal',w['calibrator'])
meta={'version':w['version'],'thresholds':{k:v if math.isfinite(v) else None for k,v in w['thresholds'].items()}}
if 'mlp' in w:
    meta['mlp_layers']=len(w['mlp'].coefs_)
    for i,(coef,b) in enumerate(zip(w['mlp'].coefs_,w['mlp'].intercepts_)):
        a[f'mlp_coef_{i}']=coef;a[f'mlp_intercept_{i}']=b
if 'length_heads' in w:
    meta['length_fields']=list(w['length_heads'])
    for i,f in enumerate(meta['length_fields']):lr(f'len_{i}',w['length_heads'][f])
a['metadata']=np.array(json.dumps(meta))
np.savez_compressed(ROOT/'weights.npz',**a)
portable=pp.load()
if (ROOT/'synthetic.py').exists():import synthetic as syn
else:import train_glyphs as syn
checks=[]
for f,y,img in syn.sequence_set('test',17):
    p=gm.predict_crop(img,f);q=pp.predict_crop(img,f)
    assert p['value']==q['value'] and p['reason']==q['reason'],(p,q)
    if p['score'] is not None:
        assert abs(p['score']-q['score'])<2e-5,(p,q)
    checks.append(1)
out={'checked_synthetic_rows':len(checks),'status':'same typed predictions and reasons, raw scores within 2e-5','npz_bytes':(ROOT/'weights.npz').stat().st_size,'npz_sha256':hashlib.sha256((ROOT/'weights.npz').read_bytes()).hexdigest(),'source_joblib_sha256':hashlib.sha256((ROOT/'weights.joblib').read_bytes()).hexdigest(),'secure_load':'numpy.load(allow_pickle=False)'}
(ROOT/'portable-verification.json').write_text(json.dumps(out,indent=2));print(out)
