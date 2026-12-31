"""Optional stricter native1280 caller contract; no change to frozen v1 metrics.

Exact source file and reviewer-declared on-screen slot extent are required to
claim a complete display group. Every known slot/crop is source-bound. Never
infer equipment/body ownership, world inventory, or canonical identity.
"""
import copy,io
from pathlib import Path
from PIL import Image
from shop_source_evidence import digest,roi
from shop_evidence_cascade import sha
from panel1280_visible_evidence_candidate import panel1280_candidates
VISIBLE={'visible_occupied_icon','visible_empty_slot'}

def nonoverlap(boxes):
 for i,a in enumerate(boxes):
  for b in boxes[:i]:
   if min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1]):return False
 return True

def validate_layout(im,h,review):
 """Return safe copy. Insufficient completeness evidence withholds only group.
 A contradiction, wrong source, or false crop hash is an input error.
 """
 if not isinstance(review,dict) or review.get('source_sha256')!=h:raise ValueError('unbound review')
 q=copy.deepcopy(review);e=q.get('equipment_display')
 if not isinstance(e,dict):return q
 if e.get('source_sha256')!=h:raise ValueError('unbound display')
 p=roi(im,q['panel_outer_xyxy'])['bbox_xyxy_px'];slots=e.get('slot_observations',[])
 expected=e.get('reviewed_expected_visible_slot_indices');reviewers=e.get('slot_layout_reviewers',[])
 complete_attestation=(isinstance(expected,list) and len(expected)in (1,2,3,4) and all(type(i)is int and 0<=i<=3 for i in expected) and len(expected)==len(set(expected)) and isinstance(reviewers,list) and all(isinstance(v,str)and v.strip()for v in reviewers)and len(set(reviewers))>=2 and e.get('slot_layout_complete_reviewed')is True)
 seen=set();boxes=[];occupied=[]
 for s in slots:
  k=s.get('slot');b=s.get('bbox_xyxy_px');v=s.get('visibility')
  if type(k)is not int or k in seen or not 0<=k<=3 or s.get('source_sha256')!=h:raise ValueError('unbound/duplicate slot')
  seen.add(k)
  if b is not None:
   r=roi(im,b);bb=r['bbox_xyxy_px']
   if r['roi_sha256']!=s.get('crop_rgb_sha256'):raise ValueError('slot crop checksum mismatch')
   if bb[0]<p[0] or bb[1]<p[1] or bb[2]>p[2] or bb[3]>p[3]:raise ValueError('slot outside panel')
   boxes.append(bb)
   if v=='visible_occupied_icon' and s.get('independently_reviewed')is True:occupied.append(bb)
  elif v in VISIBLE:raise ValueError('visible slot requires exact crop')
  if v not in VISIBLE or s.get('independently_reviewed')is not True:complete_attestation=False
 if not nonoverlap(boxes):raise ValueError('overlapping reviewed slot boxes')
 if complete_attestation and seen!=set(expected):complete_attestation=False
 if e.get('visible_count_independently_reviewed')is True:
  supplied=e.get('icon_bboxes');n=e.get('reviewed_visible_icon_count')
  if not isinstance(supplied,list) or type(n)is not int or n!=len(supplied) or sorted(map(tuple,supplied))!=sorted(map(tuple,occupied)):raise ValueError('visible count/icon crops must match independently occupied slots')
 else:complete_attestation=False
 if not complete_attestation:e['visibility']='partial_or_unattested_slot_layout'
 return q

def run_source(path,expected_sha256,review,locale,engine,competitors=(),competitor_set_complete_reviewed=False):
 if not digest(expected_sha256):raise ValueError('expected source hash')
 raw=Path(path).read_bytes()
 if sha(raw)!=expected_sha256:raise ValueError('source checksum mismatch')
 im=Image.open(io.BytesIO(raw)).convert('RGB');safe=validate_layout(im,expected_sha256,review)
 return panel1280_candidates(im,expected_sha256,safe,locale,engine,competitors,competitor_set_complete_reviewed)
