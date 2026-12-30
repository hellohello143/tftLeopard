"""Candidate-only private real-still OCR research checkpoint API; no truth or image path input."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='2'
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'tft-vnext-train'/'sequence-ocr'))
from train_ocr import to_features,forward,decode
FIELDS={'phase.round_raw':'stage','lobby.level':'numeric','economy.gold':'numeric'}
@lru_cache(maxsize=3)
def load(field):
    w=HERE/'private-real-still-models'/f'{field.replace(".","_")}-PRIVATE-still-finetuned.npz'
    with np.load(w,allow_pickle=False) as f:return [f[f'p{i}'] for i in range(6)],float(f['temp']),float(f['threshold'])
def predict_crop(crop:Image.Image,field:str):
    if field not in FIELDS:raise ValueError('unsupported field')
    crop=crop.convert('RGB');w,h=crop.size
    box=(4,1,w-5,min(14,h)) if field=='phase.round_raw' else (15,6,min(30,w),h) if field=='lobby.level' else (0,6,w-2,h)
    if not(0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):return {'value':None,'score':None,'reason':'unsupported_legacy_box'}
    x,_=to_features(crop.crop(box),16/9)
    p,t,thr=load(field);raw,s=decode(forward(x[None,:],p)[0],FIELDS[field],t);a=raw[0];score=float(s[0])
    v=a if a is not None and score>=thr else None
    if field!='phase.round_raw' and v is not None:v=int(v)
    if field=='lobby.level' and v is not None and not 1<=v<=10:v=None
    return {'value':v,'raw_sequence':a,'score':score,'threshold':thr,'reason':'candidate_only' if v is not None else 'abstained','roi_sha256_pixels_rgb':sha256(crop.tobytes()).hexdigest(),'score_type':'fixed research threshold; not production calibrated'}
