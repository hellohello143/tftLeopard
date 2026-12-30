"""Opt-in review-sidecar adapter. No monkeypatch or replacement of accepted facts.
Caller MUST hold analyze_local grant and preserve original candidate observations.
This helper has no media access and cannot grant itself permission.
"""
from common import *
def experimental_candidate(crop,observation,predict_crop,model_artifacts,*,source_sha256,pts,time_base):
 # Existing vision.decode output requires manually calibrated viewport and bbox.
 required={'field','bbox_xyxy_px','roi_rgb_sha256','status','reason','method'}
 if not required<=observation.keys():raise ValueError('legacy evidence contract mismatch')
 if observation['field'] not in FIELDS or observation['method']!='ocr':return None
 # Explicit occlusion/errors block routing. Unsupported phase/visibility should remain unknown.
 if observation['reason'] in ('declared_occlusion','detector_not_installed','not_visible','calibration_missing','resolution_mismatch'):return None
 if not valid_hash(source_sha256) or not isinstance(pts,int) or not isinstance(time_base,str):raise ValueError('invalid frame identity')
 from fractions import Fraction
 if Fraction(time_base)<=0:raise ValueError('invalid time base')
 if crop.mode!='RGB' or pixel_digest(crop)!=observation['roi_rgb_sha256']:raise ValueError('crop evidence hash mismatch')
 b=observation['bbox_xyxy_px']
 if [b[2]-b[0],b[3]-b[1]]!=list(crop.size):raise ValueError('crop geometry mismatch')
 if not isinstance(model_artifacts,dict) or not model_artifacts or any(not valid_hash(v) for v in model_artifacts.values()):raise ValueError('model provenance missing')
 # Predictor never receives time, adjacent/future images or previous scores.
 result=predict_crop(crop,observation['field'])
 validate_value(observation['field'],result['value']);validate_score(result['score'])
 if result['value'] is None and not result.get('reason'):raise ValueError('missing abstention reason')
 return dict(schema='vision-experimental-candidate/1',source_sha256=source_sha256,pts=pts,time_base=time_base,bbox_xyxy_px=b,roi_rgb_sha256=observation['roi_rgb_sha256'],field=observation['field'],value=result['value'],status='experimental_candidate' if result['value'] is not None else 'unknown',raw_score=result['score'],probability=None,reason=result.get('reason'),model_artifacts=model_artifacts,review_only=True,available_ms=None,mode='retrospective',original_status=observation['status'])
