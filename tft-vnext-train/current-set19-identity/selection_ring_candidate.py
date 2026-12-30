"""Selection-ring shape candidates near previously proposed body contacts.

Research cue only. A visually similar floor decoration, skill effect or target
marker can produce the same pixels. No automatic selected-body ID, occupancy,
anchor admission or name propagation. Input exact source-local reviewed or
proposed contacts; no broad raster detector or guessed owner. Native pixels only.
"""
import math, hashlib,re
from dataclasses import dataclass
import numpy as np
from PIL import Image
@dataclass(frozen=True)
class RingPolicy:
 # Geometry ratios and shape gates are uncalibrated initial hypotheses.
 radial_support_ratio:float=.60
 radial_contrast_ratio:float=.22
 uniqueness_margin:float=.14
def digest(s):return type(s) is str and re.fullmatch(r'[a-f0-9]{64}',s) is not None
def ring_pixel_map(rgb):
 a=rgb.astype(np.float32)
 r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
 # Bright neutral/blue-cyan highlights, not saturated red or dark terrain.
 return ((np.maximum.reduce([r,g,b])>=175)&(b>=150)&(g>=130)&((b>=r+12)|(np.minimum.reduce([r,g,b])>=150))).astype(np.float32)
THETA=np.arange(32)*2*math.pi/32
COS,SIN=np.cos(THETA),np.sin(THETA)
def sample(mask,x,y):
 xx=np.rint(x).astype(int);yy=np.rint(y).astype(int)
 if np.any(xx<0) or np.any(yy<0) or np.any(xx>=mask.shape[1]) or np.any(yy>=mask.shape[0]):return None
 return mask[yy,xx]
def rank_contact(mask,bbox,point):
 if not (isinstance(bbox,(tuple,list)) and len(bbox)==4 and isinstance(point,(tuple,list)) and len(point)==2):return None
 l,t,r,b=[float(v) for v in bbox];cx,cy=map(float,point)
 if not np.isfinite([l,t,r,b,cx,cy]).all() or not (0<=l<r<=mask.shape[1] and 0<=t<b<=mask.shape[0]):return None
 bw=r-l;bh=b-t
 # Tiny proposals do not support an ellipse computation; huge effects do not
 # establish normal unit ring scale.
 if not 10<=bw<=160 or not 10<=bh<=260:return None
 best=None
 for dx in (-.10,0,.10):
  for dy in (-.12,0,.12):
   x0=cx+dx*bw;y0=cy+dy*bw
   for rx_ratio in (.35,.48,.62):
    rx=max(3.,bw*rx_ratio)
    for ratio in (.30,.42,.55):
     ry=max(1.8,rx*ratio)
     # Anti-aliased ring may occupy a neighboring pixel; three close radial
     # samples are pooled only for the annulus, inner and outer are controls.
     ring=[]
     for scale in (.93,1.,1.07):
      v=sample(mask,x0+rx*COS*scale,y0+ry*SIN*scale)
      if v is None:break
      ring.append(v)
     if len(ring)!=3:continue
     inside=sample(mask,x0+rx*COS*.58,y0+ry*SIN*.58)
     outside=sample(mask,x0+rx*COS*1.40,y0+ry*SIN*1.40)
     if inside is None or outside is None:continue
     hits=np.max(np.stack(ring),axis=0)
     coverage=float(hits.mean());contrast=coverage-max(float(inside.mean()),float(outside.mean()))
     quadrants=[float(hits[i:i+8].mean())for i in range(0,32,8)]
     # At least three quadrants; full bright disk controls fail ring-vs-fill.
     q=sum(z>=.50 for z in quadrants);quality=coverage*max(0,contrast)
     candidate={'ring_center_xy':[round(x0,3),round(y0,3)],'ring_radii_xy':[round(rx,3),round(ry,3)],
        'angular_support':coverage,'annular_contrast':contrast,'supported_quadrants':q,'heuristic_quality':quality}
     if best is None or candidate['heuristic_quality']>best['heuristic_quality']:best=candidate
 return best
def associate_candidates(im,source_sha256,frame_size,observations,panel_evidence=None,policy=RingPolicy()):
 """Panel evidence must carry source-local reviewed visible panel existence,
 not a body label. Image bytes/hash authenticity is caller responsibility.
 Return all spatial proposals as diagnostics, never a confirmed anchor.
 """
 if not digest(source_sha256) or list(im.size)!=list(frame_size):raise ValueError('source raster mismatch')
 panel=panel_evidence if isinstance(panel_evidence,dict) else {}
 plate_ok=panel.get('source_sha256')==source_sha256 and panel.get('visible_unit_panel_reviewed') is True and isinstance(panel.get('panel_evidence_id'),str) and bool(panel['panel_evidence_id'])
 mask=ring_pixel_map(np.asarray(im.convert('RGB')))
 rows=[];seen=set()
 for o in observations:
  bid=o.get('observation_id')
  if not isinstance(bid,str) or not bid or bid in seen or o.get('source_sha256')!=source_sha256:raise ValueError('invalid or unbound observation')
  seen.add(bid)
  p=rank_contact(mask,o.get('bbox_xyxy_px'),o.get('point_xy_px'))
  if p is not None:
   p['observation_id']=bid;p['ring_shape_eligible']=p['angular_support']>=policy.radial_support_ratio and p['annular_contrast']>=policy.radial_contrast_ratio and p['supported_quadrants']>=3
   rows.append(p)
 rows.sort(key=lambda o:-o['heuristic_quality']);eligible=[r for r in rows if r['ring_shape_eligible']]
 best=None;reason='panel_not_verified'
 if plate_ok:
  if not eligible:reason='no_ring_shape_candidate'
  elif len(eligible)>1 and eligible[0]['heuristic_quality']-eligible[1]['heuristic_quality']<policy.uniqueness_margin:reason='competing_ring_shapes'
  else:best=eligible[0]['observation_id'];reason='unconfirmed_ring_shape_hypothesis'
 return {'source_sha256':source_sha256,'spatial_candidate_id':best,'status':reason,'canonical_id':None,'association_verified':False,'ranked_ring_candidates':rows,'score_type':'uncalibrated_shape_contrast_not_probability'}
