"""Synthetic candidate gate and normalized localizer. Never emits game-state truth."""
import numpy as np
from PIL import Image
from render import FIELDS
FEATURE_VERSION="v1-spatial-contrast"
def features(image):
 im=image.convert('RGB').resize((192,128),Image.Resampling.BILINEAR)
 rgb=np.asarray(im,dtype=np.float32)/255
 grey=rgb@np.array([.299,.587,.114],dtype=np.float32)
 sat=rgb.max(-1)-rgb.min(-1)
 x=np.abs(np.diff(grey,axis=1,prepend=grey[:,:1]));y=np.abs(np.diff(grey,axis=0,prepend=grey[:1,:]))
 # Coarse spatial pyramids, local band/edge distributions plus normalized absolute brightness.
 def pool(a,w,h,func='mean'):
  b=a.reshape(h,128//h,w,192//w)
  return (b.mean((1,3)) if func=='mean' else b.max((1,3))).ravel()
 out=[]
 for a in (grey,sat,x,y):
  out.extend([pool(a,24,16),pool(a,12,8),pool(a,6,4)])
  out.extend([a.mean(),a.std(),np.quantile(a,[.1,.5,.9]).ravel()])
  if a is x or a is y:out.append(pool(a,24,16,'max'))
 # Summarize location relative to local and global brightness.
 out.append(pool((grey-grey.mean())/max(.03,grey.std()),24,16))
 out.append((y.mean(1)).reshape(32,4).mean(1))
 out.append((x.mean(0)).reshape(48,4).mean(1))
 return np.concatenate([np.atleast_1d(z).astype(np.float32) for z in out])
def candidate(model,image):
 if model.get('feature_version')!=FEATURE_VERSION:raise ValueError('feature-version mismatch')
 ft=features(image)[None,:]; out={}
 for field in FIELDS:
  c=model['classifiers'][field]; p=c.predict_proba(ft)[0]
  proba={str(k):float(v) for k,v in zip(c.classes_,p)}
  visible_classes={'visible'} if field!='shop' else {'empty','partial','occupied'}
  pv=sum(v for k,v in proba.items() if k in visible_classes)
  best=max(proba,key=proba.get)
  cfg=model['thresholds'][field]
  cand='withheld'
  if best in visible_classes and pv>=cfg['visibility']:
   cand='candidate_visible'
  # Shop estimated occupancy is only exposed as candidate score. A hidden, obscured or uncertain
  # shop cannot be mapped to empty. Even visible 'empty' is not emitted as final emptiness.
  occupancy_candidate=None
  if field=='shop' and cand=='candidate_visible' and best in visible_classes and proba[best]>=cfg['occupancy']:
   occupancy_candidate=best
  box=np.clip(model['localizers'][field].predict(ft)[0],0,1).tolist()
  out[field]={"visibility_candidate":cand,"p_visible":round(pv,6),"raw_state_top":best,"raw_state_scores":{k:round(v,6) for k,v in proba.items()},"proposal_xyxy":box if cand=='candidate_visible' else None,"diagnostic_proposal_xyxy":box,"occupancy_candidate":occupancy_candidate,"accepted_game_state":None}
 return out
