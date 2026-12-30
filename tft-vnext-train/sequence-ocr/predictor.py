"""Frozen legacy-layout OCR predictor. Never takes benchmark labels or visibility metadata."""
from functools import lru_cache
from hashlib import sha256
import pathlib
from train_ocr import to_features,forward,decode
import numpy as np
from PIL import Image
HERE=pathlib.Path(__file__).resolve().parent
FIELDS={'phase.round_raw':'stage','lobby.level':'numeric','economy.gold':'numeric'}
@lru_cache(maxsize=4)
def load(kind,model_dir=HERE):
    with np.load(pathlib.Path(model_dir)/f'{kind}-weights.npz',allow_pickle=False) as f:
        return [f[f'p{i}'] for i in range(6)],float(f['temp']),float(f['threshold'])

def predict_with_model(crop: Image.Image,field: str,model_dir=HERE,threshold_override=None):
    """Only the historical source-specific outer ROI and field enter this function.
    Field-specific margins fix old HUD borders; this is not a localizer.
    score is a synthetic-calibrated slot-probability product, not a TFT probability.
    """
    if field not in FIELDS:raise ValueError('unsupported field')
    crop=crop.convert('RGB')
    digest=sha256(crop.tobytes()).hexdigest()
    # This API expects the frozen historical boxes (stretched 640x640 reference layout).
    w,h=crop.size
    if field=='phase.round_raw':box=(4,1,w-5,min(14,h))
    elif field=='economy.gold':box=(0,6,w-2,h)
    else:box=(15,6,min(30,w),h)
    if box[2]<=box[0] or box[3]<=box[1]:
        return {'value':None,'score':None,'reason':'unsupported_legacy_box_size','roi_sha256_pixels_rgb':digest}
    roi=crop.crop(box)
    x,quality=to_features(roi,16/9)
    p,temp,threshold=load(FIELDS[field],model_dir)
    if threshold_override is not None:threshold=float(threshold_override)
    z,_=forward(x[None,:],p); candidates,sc=decode(z,FIELDS[field],temp)
    raw=candidates[0];score=float(sc[0]);reason='accepted'
    if raw is None:reason='blank_or_invalid_sequence'
    elif score<threshold:reason='below_synthetic_threshold'
    elif field=='lobby.level' and not 1<=int(raw)<=10:reason='invalid_level'
    elif quality['contrast']<20:reason='insufficient_local_contrast'
    value=raw if reason=='accepted' else None
    if field!='phase.round_raw' and value is not None:value=int(value)
    return {'value':value,'score':score,'raw_sequence':raw,'reason':reason,'synthetic_threshold':threshold,'score_type':'synthetic_temperature_scaled_slot_probability_product_not_TFT_calibrated','roi_sha256_pixels_rgb':digest,'tight_roi_sha256_pixels_rgb':sha256(roi.tobytes()).hexdigest(),'tight_roi_relative_xyxy':list(box),'quality':quality}


def predict_crop(crop: Image.Image,field: str):
    return predict_with_model(crop,field,HERE)
