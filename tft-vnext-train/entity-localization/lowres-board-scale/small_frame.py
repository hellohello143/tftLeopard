"""Optional input-size normalization for the fixed prior; all output boxes in original pixels."""
from PIL import Image
import numpy as np
def body_candidates(im,detector,*,normalize=False):
    rgb=im.convert('RGB');w,h=rgb.size;scale=2 if normalize and h<=400 and w<=800 else 1
    if scale!=1:rgb=rgb.resize((w*scale,h*scale),Image.Resampling.BILINEAR)
    def to_box(b):
        return [max(0,min(dim,round(float(v)/scale))) for v,dim in zip(b,[w,h,w,h])]
    return [to_box(r['estimated_body_xyxy']) for r in detector(np.asarray(rgb))]
