"""Change-aware, source-bound scheduling for authorized local timed rasters.

The timestamp/scene review index is an assertion supplied by the caller, not a
media-authentication service. Decisions never copy model observations, create
world state, infer timestamps, or propagate identities. A skipped frame has no
new machine observation. Only confirmed, hash-bound inference artifacts anchor
later decisions. Native RGB comparison is exact before optional conservative
similarity deferral; the default is exact-repeat only.
"""
from __future__ import annotations
from dataclasses import dataclass,asdict
from fractions import Fraction
import hashlib,io,json,math,re
from pathlib import Path
import numpy as np
from PIL import Image
SCHEMA='tftleopard-timed-inference-scheduler/1.0'

def digest(x):return isinstance(x,str) and re.fullmatch('[a-f0-9]{64}',x)is not None
def key(x):return isinstance(x,str)and bool(x.strip())
def sha(b):return hashlib.sha256(b).hexdigest()
def path_checked(base,ref):
 if not isinstance(ref,dict)or not key(ref.get('file'))or not digest(ref.get('sha256')):raise ValueError('invalid hashed file reference')
 p=(base/ref['file']).resolve()
 if base not in p.parents or not p.is_file():raise ValueError('file outside authorized root')
 return p
def file_checked(base,ref):
 p=path_checked(base,ref);h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 if h.hexdigest()!=ref['sha256']:raise ValueError('file hash mismatch')
 return p

def rational(pts,tb):
 if type(pts)is not int or not isinstance(tb,list)or len(tb)!=2 or not all(type(v)is int and v>0 for v in tb):raise ValueError('invalid explicit PTS/time base')
 return pts*Fraction(*tb)

def bbox(b,size):
 if not isinstance(b,list)or len(b)!=4 or not all(type(x)is int for x in b)or not 0<=b[0]<b[2]<=size[0]or not 0<=b[1]<b[3]<=size[1]:raise ValueError('invalid critical ROI')
 return tuple(b)

def crop_rgb(a,b):
 l,t,r,bt=b;return a[t:bt,l:r,:]

@dataclass(frozen=True)
class Policy:
 max_adjacent_gap_ms:int=300
 force_refresh_ms:int=1000
 allow_similarity_deferral:bool=False
 max_mean_abs_channel:float=.25
 max_changed_pixel_fraction:float=.001
 max_tile_mean_abs_channel:float=1.5
 pixel_change_threshold:int=4
 tile_px:int=16
 def __post_init__(self):
  if type(self.max_adjacent_gap_ms)is not int or self.max_adjacent_gap_ms<=0 or type(self.force_refresh_ms)is not int or self.force_refresh_ms<=0 or type(self.allow_similarity_deferral)is not bool or type(self.pixel_change_threshold)is not int or self.pixel_change_threshold<0 or self.pixel_change_threshold>255 or type(self.tile_px)is not int or self.tile_px<=0:raise ValueError('invalid scheduler policy')
  if not all(type(x) in (int,float)and math.isfinite(x)and x>=0 for x in (self.max_mean_abs_channel,self.max_changed_pixel_fraction,self.max_tile_mean_abs_channel))or self.max_changed_pixel_fraction>1:raise ValueError('invalid similarity policy')

def compare(a,b,policy):
 if a.shape!=b.shape:raise ValueError('compare only equal native dimensions')
 delta=np.abs(a.astype(np.int16)-b.astype(np.int16));t=policy.tile_px;h,w=delta.shape[:2]
 # Native-pixel comparison, including partial boundary tiles. Ignore no pixels.
 nt_h=(h+t-1)//t;nt_w=(w+t-1)//t
 pad=np.pad(delta.sum(axis=2,dtype=np.int64),((0,nt_h*t-h),(0,nt_w*t-w)),constant_values=0)
 sums=pad.reshape(nt_h,t,nt_w,t).sum(axis=(1,3));counts=np.outer(np.minimum(t,h-np.arange(nt_h)*t),np.minimum(t,w-np.arange(nt_w)*t))*3
 return {'mean_abs_channel':float(delta.mean()),'changed_pixel_fraction':float(np.mean(np.max(delta,axis=2)>policy.pixel_change_threshold)),'max_tile_mean_abs_channel':float(np.max(sums/counts))}

def ctx(r):
 x=r.get('context')or {}; fields=('segment_id','camera_id','view','phase')
 if x.get('reviewed')is not True or not key(x.get('reviewer_id'))or not all(key(x.get(k))and x[k]!='unknown' for k in fields):return None
 return tuple(x[k]for k in fields)

class TimedInferenceScheduler:
 def __init__(self,base,asset,index,policy=Policy()):
  self.base=Path(base).resolve();self.asset=dict(asset);self.index=dict(index);self.policy=policy
  self.policy_sha256=sha(json.dumps(asdict(policy),sort_keys=True,separators=(',',':')).encode())
  if asset.get('kind')not in ('user_provided_video','user_provided_frame_sequence','generated_fixture_sequence'):raise ValueError('unsupported asset kind')
  file_checked(self.base,self.asset);p=file_checked(self.base,self.index);raw=p.read_bytes()
  if sha(raw)!=self.index['sha256']:raise ValueError('timestamp index changed during access')
  doc=json.loads(raw);basis='generated_fixture_pts'if asset['kind']=='generated_fixture_sequence'else 'reviewed_explicit_pts'
  if doc.get('schema_version')!=SCHEMA or doc.get('asset_sha256')!=asset['sha256']or doc.get('basis')!=basis or not isinstance(doc.get('rows'),list)or not doc['rows']:raise ValueError('invalid source timestamp index')
  self.rows=doc['rows'];self.time_basis=basis;self.times=[];self.ids=set()
  for r in self.rows:
   if not key(r.get('frame_id'))or r['frame_id']in self.ids or not digest(r.get('source_sha256'))or not key(r.get('file'))or r.get('timestamp_reviewed')is not True or not key(r.get('timestamp_reviewer_id')):raise ValueError('invalid timestamp row')
   now=rational(r.get('pts'),r.get('time_base'))
   if self.times and now<=self.times[-1]:raise ValueError('timestamp index is not strictly increasing')
   s=r.get('frame_size')
   if not isinstance(s,list)or len(s)!=2 or not all(type(z)is int and z>0 for z in s):raise ValueError('invalid native frame size')
   crit=r.get('critical_rois',[])
   if not isinstance(crit,list):raise ValueError('invalid critical ROI list')
   if any(not isinstance(z,dict)or not key(z.get('roi_id'))or not digest(z.get('rgb_sha256')) for z in crit):raise ValueError('missing critical ROI provenance')
   names=[z['roi_id']for z in crit]
   if len(names)!=len(set(names)):raise ValueError('duplicate critical ROI IDs')
   for z in crit:bbox(z.get('bbox_xyxy_px'),s)
   self.ids.add(r['frame_id']);self.times.append(now)
  self.pos=0;self.previous=None;self.anchor=None;self.pending=None;self.last_raster=None
 def _frame(self,r):
  ref={'file':r['file'],'sha256':r['source_sha256']};p=path_checked(self.base,ref);raw=p.read_bytes()
  # Hash exact decoded bytes once; same encoded raster may reuse only verified
  # RGB decode, never prior observations or timing. Recheck each declared ROI.
  if sha(raw)!=r['source_sha256']:raise ValueError('source bytes changed during access')
  cached=self.last_raster
  if cached is not None and cached['source_sha256']==r['source_sha256']:
   a=cached['rgb'];rh=cached['rgb_sha256']
  elif self.anchor is not None and self.anchor['row']['source_sha256']==r['source_sha256']:
   a=self.anchor['rgb'];rh=self.anchor['rgb_sha256']
  else:
   with Image.open(io.BytesIO(raw))as im:a=np.array(im.convert('RGB'))
   rh=sha(a.tobytes())
  if [a.shape[1],a.shape[0]]!=r['frame_size']:raise ValueError('native frame mismatch')
  for z in r.get('critical_rois',[]):
   b=bbox(z['bbox_xyxy_px'],r['frame_size'])
   if sha(crop_rgb(a,b).tobytes())!=z['rgb_sha256']:raise ValueError('critical ROI checksum mismatch')
  self.last_raster={'source_sha256':r['source_sha256'],'rgb':a,'rgb_sha256':rh}
  return a,rh
 def _continuity(self,r,previous):
  x=r.get('interval')or {}
  return (x.get('reviewed')is True and key(x.get('reviewer_id'))and x.get('state')=='clear' and x.get('previous_frame_id')==previous['frame_id'] and x.get('previous_source_sha256')==previous['source_sha256'] and x.get('camera_cut')is False)
 def step(self,frame_id):
  if self.pos>=len(self.rows)or self.rows[self.pos]['frame_id']!=frame_id:raise ValueError('frame must follow exact indexed order')
  r=self.rows[self.pos];now=self.times[self.pos];a,rgb_hash=self._frame(r);previous=self.previous;old_anchor=self.anchor
  out={'schema_version':SCHEMA,'frame_id':frame_id,'source_sha256':r['source_sha256'],'raster_rgb_sha256':rgb_hash,'frame_size':r['frame_size'],'asset_sha256':self.asset['sha256'],'timestamp_index_sha256':self.index['sha256'],'scheduler_policy_sha256':self.policy_sha256,'pts':r['pts'],'time_base':r['time_base'],'time_basis':self.time_basis,'context_index_assertion_only':True,'current_observation_status':'not_produced_by_scheduler','canonical_identity':None,'owner':None,'interpolated':False,'assignment_verified':False,'anchor_reference':None,'difference':None,'reset':False}
  reason=None;reset=False
  if previous is None:reason='initial_frame';reset=True
  elif self.pending is not None:reason='prior_inference_not_confirmed';reset=True
  elif ctx(r)is None or ctx(previous['row'])is None:reason='scene_context_unknown';reset=True
  elif r['frame_size']!=previous['row']['frame_size']:reason='native_raster_changed';reset=True
  elif ctx(r)!=ctx(previous['row']):reason='scene_context_changed';reset=True
  elif not self._continuity(r,previous['row']):reason='cut_or_continuity_unverified';reset=True
  elif (now-previous['time'])*1000>self.policy.max_adjacent_gap_ms:reason='adjacent_time_gap';reset=True
  elif old_anchor is None:reason='no_confirmed_inference_anchor';reset=True
  elif (now-old_anchor['time'])*1000>=self.policy.force_refresh_ms:reason='periodic_refresh_due'
  if reason is None:
   # Compare to the last confirmed inference, NOT merely the previous frame.
   old=old_anchor['row'];old_rgb=old_anchor['rgb_sha256'];curcrit=r.get('critical_rois',[]);oldcrit=old.get('critical_rois',[])
   layout=lambda z:[(q['roi_id'],q['bbox_xyxy_px'])for q in z]
   if layout(curcrit)!=layout(oldcrit):reason='critical_roi_layout_changed';reset=True
   elif rgb_hash==old_rgb:
    kind='exact_source_bytes_repeat'if r['source_sha256']==old['source_sha256']else 'exact_decoded_rgb_repeat'
    out.update(decision='skip_exact_repeat',reason=kind,anchor_reference=self._anchor_ref(old_anchor))
   elif not self.policy.allow_similarity_deferral:reason='nonidentical_raster'
   elif not curcrit or r.get('critical_roi_layout_reviewed')is not True or old.get('critical_roi_layout_reviewed')is not True:reason='critical_roi_coverage_unreviewed'
   elif any(x['rgb_sha256']!=y['rgb_sha256']for x,y in zip(curcrit,oldcrit)):reason='critical_roi_changed'
   else:
    diff=compare(a,old_anchor['rgb'],self.policy);out['difference']=diff
    if diff['mean_abs_channel']<=self.policy.max_mean_abs_channel and diff['changed_pixel_fraction']<=self.policy.max_changed_pixel_fraction and diff['max_tile_mean_abs_channel']<=self.policy.max_tile_mean_abs_channel:
     out.update(decision='defer_similar_frame',reason='bounded_native_change_since_confirmed_inference')
    else:reason='native_visual_change'
  if reason is not None:
   if reset:self.anchor=None
   out.update(decision='run_inference',reason=reason,reset=reset)
   self.pending={'row':r,'time':now,'rgb':a,'rgb_sha256':rgb_hash}
  else:self.pending=None
  self.previous={'row':r,'time':now};self.pos+=1
  return out
 def _anchor_ref(self,a):
  r=a['row'];return {'frame_id':r['frame_id'],'source_sha256':r['source_sha256'],'raster_rgb_sha256':a['rgb_sha256'],'pts':r['pts'],'time_base':r['time_base'],'inference_artifact_sha256':a['artifact_sha256'],'scope':'prior_exact_raster_compute_reference_only_no_current_observation'}
 def confirm_inference(self,frame_id,artifact):
  """Bind exact local result document to the scheduled source and index.
  Result payload is never interpreted, copied or marked machine-verified here.
  """
  q=self.pending
  if q is None or q['row']['frame_id']!=frame_id:raise ValueError('no eligible pending inference')
  p=file_checked(self.base,artifact);raw=p.read_bytes()
  if sha(raw)!=artifact['sha256']:raise ValueError('inference artifact changed during access')
  doc=json.loads(raw);r=q['row']
  if doc.get('frame_id')!=frame_id or doc.get('source_sha256')!=r['source_sha256']or doc.get('raster_rgb_sha256')!=q['rgb_sha256']or doc.get('timestamp_index_sha256')!=self.index['sha256']or doc.get('inference_completed')is not True:raise ValueError('inference artifact not bound to request')
  self.anchor=q|{'artifact_sha256':artifact['sha256']};self.pending=None
 def fail_inference(self,frame_id):
  if self.pending is None or self.pending['row']['frame_id']!=frame_id:raise ValueError('no eligible pending inference')
  self.anchor=None;self.pending=None
