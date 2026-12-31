"""Portable single-pass strict/broad palette review ranking (NumPy/Pillow only).

Same descriptor and cosine class maxima as the prior frozen palette candidate;
no training, no shape threshold, no identity acceptance. No ONNX/scikit import
or dependency on the complete dense experiment orchestration. Caller must bind
source bytes, crop and reviewed literal query separately.
"""
import numpy as np
from PIL import Image,ImageOps
from board_3d_reference_eval import feature,SIZE
from panel_conditioned_body_rank import rank_local_bodies

def square_rgb_portable(roi):
 im=roi.convert('RGB');a=np.asarray(im);border=np.r_[a[:min(3,len(a))].reshape(-1,3),a[-min(3,len(a)):].reshape(-1,3),a[:,:min(3,a.shape[1])].reshape(-1,3),a[:,-min(3,a.shape[1]):].reshape(-1,3)]
 b=Image.new('RGB',(SIZE,SIZE),tuple(int(x)for x in np.median(border,axis=0)));r=ImageOps.contain(im,(SIZE,SIZE),Image.Resampling.LANCZOS);b.paste(r,((SIZE-r.width)//2,(SIZE-r.height)//2));return np.array(b)
class PaletteBank:
 def __init__(self,labels,palette,allowed):
  l=np.asarray(labels);a=np.asarray(palette,dtype=np.float32);self.classes=sorted(allowed)
  if l.ndim!=1 or a.ndim!=2 or len(l)!=len(a)or len(self.classes)<2 or not np.isfinite(a).all():raise ValueError('invalid reference gallery')
  m=np.isin(l,self.classes);self.bank=np.ascontiguousarray(a[m]);fl=l[m];self.groups=[np.flatnonzero(fl==k) for k in self.classes]
  if any(len(v)==0 for v in self.groups):raise ValueError('missing allowed reference class')
 def scores(self,x):
  x=np.asarray(x,dtype=np.float32)
  if x.ndim!=2 or x.shape[1]!=self.bank.shape[1]or not np.isfinite(x).all():raise ValueError('invalid query')
  sim=x@self.bank.T
  return np.stack([sim[:,g].max(axis=1) for g in self.groups],axis=1)
 def both(self,im,proposals,target_key):
  """Explicit source-local proposal order, strict subset and broad complete input.
  Input list tuples (frame-local ID, role, bbox); no claim proposal exhaustiveness.
  """
  if not proposals:return {'strict':None,'broad':None,'trusted_identity_assignments':0}
  ids=[p[0]for p in proposals]
  if len(ids)!=len(set(ids)):raise ValueError('duplicate proposal ID')
  x=np.stack([feature(square_rgb_portable(im.crop(p[2])),None)for p in proposals]);scores=self.scores(x)
  strict=[i for i,p in enumerate(proposals)if p[1]=='plausible_unit_body'];broad=rank_local_bodies(scores,self.classes,ids,target_key)
  r=rank_local_bodies(scores[strict],self.classes,[ids[i]for i in strict],target_key)if strict else None
  return {'strict':r,'broad':broad,'trusted_identity_assignments':0}
