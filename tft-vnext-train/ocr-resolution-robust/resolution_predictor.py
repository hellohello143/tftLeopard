"""Native-reviewed-glyph candidate API. Legacy adapter exists for historical test boxes only."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import numpy as np
from PIL import Image
from train_resolution import to_features_native,o,HERE
FIELDS={'phase.round_raw':'stage','lobby.level':'level','economy.gold':'gold'}
@lru_cache(maxsize=3)
def load(field):
    with np.load(HERE/f'{FIELDS[field]}-weights.npz',allow_pickle=False) as f:
        return [f[f'p{i}'] for i in range(6)],float(f['temp']),float(f['threshold']),float(f['strict_threshold']),f['map_x'],f['map_y']
def predict_native_crop(crop:Image.Image,field:str,pixel_aspect_restore:float=1.,strict=False):
    """Input is an already reviewed tight native glyph crop, with known display aspect; no field locator/visibility claims."""
    if field not in FIELDS:raise ValueError('unsupported field')
    if not .25<=pixel_aspect_restore<=4:raise ValueError('reviewed display aspect restore required')
    crop=crop.convert('RGB')
    if min(crop.size)<2:return {'value':None,'score':0.,'reason':'degenerate_crop'}
    p,t,thr,sthr,mx,my=load(field);th=sthr if strict else thr
    x,q=to_features_native(crop,pixel_aspect_restore)
    a,s=o.decode(o.forward(x[None,:],p)[0],'stage' if field=='phase.round_raw' else 'numeric',t)
    raw=a[0];score=float(s[0])
    if field=='lobby.level' and raw is not None and not 1<=int(raw)<=10:raw=None
    mapped=float(np.interp(score,mx,my)) if raw is not None else 0.
    v=raw if raw is not None and mapped>=th else None
    if v is not None and field!='phase.round_raw':v=int(v)
    return {'value':v,'score':mapped,'raw_sequence':raw,'raw_slot_product':score,'threshold':th,'reason':'research_candidate' if v is not None else 'abstained','score_type':'synthetic conditional exact-string isotonic score; NOT real TFT probability','roi_sha256_pixels_rgb':sha256(crop.tobytes()).hexdigest(),'reviewed_pixel_aspect_restore':pixel_aspect_restore,'quality':q}
def predict_crop(crop:Image.Image,field:str):
    """Historical square-distorted HUD calibration only; use native API for other layout geometries."""
    crop=crop.convert('RGB');w,h=crop.size
    box=(4,1,w-5,min(14,h)) if field=='phase.round_raw' else (15,6,min(30,w),h) if field=='lobby.level' else (0,6,w-2,h)
    if not (0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):return {'value':None,'score':0.,'reason':'unsupported_legacy_box'}
    r=predict_native_crop(crop.crop(box),field,16/9)
    return {**r,'tight_roi_sha256_pixels_rgb':r.get('roi_sha256_pixels_rgb'),'roi_sha256_pixels_rgb':sha256(crop.tobytes()).hexdigest(),'tight_roi_relative_xyxy':list(box)}
def predict_crop_strict(crop:Image.Image,field:str):
    crop=crop.convert('RGB');w,h=crop.size
    box=(4,1,w-5,min(14,h)) if field=='phase.round_raw' else (15,6,min(30,w),h) if field=='lobby.level' else (0,6,w-2,h)
    if not(0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):return {'value':None,'score':0.,'reason':'unsupported_legacy_box'}
    r=predict_native_crop(crop.crop(box),field,16/9,True)
    return {**r,'tight_roi_sha256_pixels_rgb':r.get('roi_sha256_pixels_rgb'),'roi_sha256_pixels_rgb':sha256(crop.tobytes()).hexdigest()}
