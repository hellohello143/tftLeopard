"""Pure candidate-only field selector, optional independently-derived layout/visibility veto."""
from functools import lru_cache
from hashlib import sha256
import numpy as np
from PIL import Image
from train_selector import HERE,rr,rank
FIELDS={'phase.round_raw':'stage','lobby.level':'level','economy.gold':'gold'}
@lru_cache(maxsize=3)
def load(field):
    with np.load(HERE/f'{FIELDS[field]}-selector.npz',allow_pickle=False) as f:
        return [f[k] for k in ('mean','scale','coef','intercept','map_x','map_y','threshold','strict_threshold')]
def predict_native_crop(crop:Image.Image,field:str,pixel_aspect_restore:float=1.,strict=False,visibility_eligible=None):
    """Visibility false can only come from upstream *automatic* router, not a test label."""
    if field not in FIELDS:raise ValueError('unsupported field')
    if visibility_eligible not in (None,True,False):raise ValueError('visibility eligibility must be automatic machine boolean or None')
    crop=crop.convert('RGB');digest=sha256(crop.tobytes()).hexdigest()
    if visibility_eligible is False:return {'value':None,'score':0.,'reason':'upstream_machine_visibility_veto','roi_sha256_pixels_rgb':digest}
    if min(crop.size)<2:return {'value':None,'score':0.,'reason':'degenerate_crop','roi_sha256_pixels_rgb':digest}
    if not .25<=pixel_aspect_restore<=4:raise ValueError('reviewed display aspect restore required')
    x,quality=rr.to_features_native(crop,pixel_aspect_restore);mean,scale,coef,inter,mx,my,th,st=load(field)
    a,s,pick,prior,new,s0,c1,p0,p1=rank(x[None,:],FIELDS[field],mean,scale,coef,float(inter))
    chosen=a[0];confidence=float(np.interp(float(s[0]),mx,my)) if chosen is not None else 0.;threshold=float(st if strict else th)
    value=chosen if chosen is not None and confidence>=threshold else None
    if value is not None and field!='phase.round_raw':value=int(value)
    return {'value':value,'score':confidence,'raw_sequence':chosen,'winner_raw_score':float(s[0]),'winner_model':'resolution' if pick[0] else 'prior','prior_candidate':prior[0],'robust_candidate':new[0],'prior_candidate_score':float(s0[0]),'robust_candidate_score':float(c1[0]),'prior_gate_correctness_score':float(p0[0]),'robust_gate_correctness_score':float(p1[0]),'threshold':threshold,'reason':'candidate_only' if value is not None else 'abstained','score_type':'synthetic exact-candidate selection calibration, not real TFT probability','roi_sha256_pixels_rgb':digest,'quality':quality}
def predict_crop(crop:Image.Image,field:str,strict=False,visibility_eligible=None):
    """Legacy manually calibrated 640x640 ROI wrapper; optional machine visibility gate."""
    crop=crop.convert('RGB');w,h=crop.size
    box=(4,1,w-5,min(14,h)) if field=='phase.round_raw' else (15,6,min(30,w),h) if field=='lobby.level' else (0,6,w-2,h)
    if not (0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):return {'value':None,'score':0.,'reason':'unsupported_legacy_box'}
    r=predict_native_crop(crop.crop(box),field,16/9,strict,visibility_eligible)
    return {**r,'tight_roi_sha256_pixels_rgb':r.get('roi_sha256_pixels_rgb'),'roi_sha256_pixels_rgb':sha256(crop.tobytes()).hexdigest(),'tight_roi_relative_xyxy':list(box)}
def predict_crop_strict(crop,field):return predict_crop(crop,field,True)
