"""Level-only closed-set candidate. Private model path must be explicitly supplied."""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
import numpy as np
from PIL import Image
from train_level import HERE,rr,augment_features,raw
@lru_cache(maxsize=4)
def load(path):
    with np.load(path,allow_pickle=False) as f:
        return [f[f'p{i}'] for i in range(6)],float(f['temp']),float(f['threshold']),float(f['strict_threshold']),f['map_x'],f['map_y']
def predict_native_crop(crop:Image.Image,pixel_aspect_restore:float=1.,strict=False,private_model_path=None,visibility_eligible=None,raw_candidate=False):
    """Already localized numeric level glyphs; optional automatic visibility veto, never label input."""
    if visibility_eligible is not None and type(visibility_eligible) is not bool:raise ValueError('visibility input must be machine boolean or None')
    crop=crop.convert('RGB');digest=sha256(crop.tobytes()).hexdigest()
    if visibility_eligible is False:return {'value':None,'score':0.,'reason':'upstream_machine_visibility_veto','roi_sha256_pixels_rgb':digest}
    if min(crop.size)<2:return {'value':None,'score':0.,'reason':'invalid_crop','roi_sha256_pixels_rgb':digest}
    if not .25<=pixel_aspect_restore<=4:raise ValueError('known display aspect expected')
    path=Path(private_model_path).resolve() if private_model_path is not None else HERE/'level-closedset-synthetic.npz'
    p,t,th,sth,mx,my=load(str(path));x,q=rr.to_features_native(crop,pixel_aspect_restore)
    a,s=raw(p,augment_features(x[None,:]),t);a=a[0];rawscore=float(s[0]);score=float(np.interp(rawscore,mx,my)) if a is not None else 0.;threshold=0.0 if raw_candidate else sth if strict else th
    return {'value':int(a) if a is not None and score>=threshold else None,'raw_class':int(a) if a is not None else 0,'raw_score':rawscore,'score':score,'threshold':threshold,'reason':'raw_candidate_exploratory' if a is not None and raw_candidate else 'candidate_only' if a is not None and score>=threshold else 'abstained','roi_sha256_pixels_rgb':digest,'score_type':'synthetic closed-class calibration score (private adaptation also retains synthetic operating gate); NOT production TFT probability','quality':q,'model_scope':'private_explicit' if private_model_path is not None else 'synthetic_only'}
def predict_crop(crop:Image.Image,field='lobby.level',strict=False,private_model_path=None,visibility_eligible=None,raw_candidate=False):
    if field!='lobby.level':raise ValueError('closed-set level model supports only lobby.level')
    crop=crop.convert('RGB');w,h=crop.size
    if w<30 or h<10:return {'value':None,'score':0.,'reason':'unsupported_legacy_level_box'}
    box=(15,6,min(30,w),h);r=predict_native_crop(crop.crop(box),16/9,strict,private_model_path,visibility_eligible,raw_candidate)
    return {**r,'tight_roi_sha256_pixels_rgb':r.get('roi_sha256_pixels_rgb'),'roi_sha256_pixels_rgb':sha256(crop.tobytes()).hexdigest()}
