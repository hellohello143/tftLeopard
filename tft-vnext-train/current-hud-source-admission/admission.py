"""Optional current-standard still scope gate, not native/accuracy qualification."""
from __future__ import annotations
import hashlib,io,json,re
from PIL import Image
SCHEMA='current_hud_source_admission/1'
MODES={'standard','revival','other','unknown'}
GEOMETRY={'complete_reviewed_delivered','partial','resampled','unknown'}
ROLES={'stage_anchor','level_anchor','gold_anchor','own_board_anchor'}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def keys(x,k):return type(x) is dict and set(x)==set(k.split())
def token(x):return isinstance(x,str) and 0<len(x.strip())<=256
def box(b,w,h):return type(b) is list and len(b)==4 and all(type(z) is int for z in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h
def strict_json(b):
 def pairs(xs):
  d={}
  for k,v in xs:
   require(k not in d,'duplicate JSON key');d[k]=v
  return d
 return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def admit(source_bytes,context_bytes,receipt_bytes,receipt_sha256):
 """Current-standard private candidate scope only; no model, verified truth or native qualification."""
 require(type(source_bytes) is bytes and 0<len(source_bytes)<=32*1024*1024,'source bound')
 require(type(context_bytes) is bytes and 0<len(context_bytes)<=2_000_000,'context bound')
 require(type(receipt_bytes) is bytes and 0<len(receipt_bytes)<=100_000 and sha(receipt_bytes)==receipt_sha256,'receipt pin mismatch')
 r=strict_json(receipt_bytes)
 require(keys(r,'schema source_sha256 source_rgb_sha256 delivered_size source_context reviewer anchors review_before_model geometry viewport mode_conflict'),'receipt keys')
 require(r['schema']==SCHEMA and r['source_sha256']==sha(source_bytes),'source binding')
 c=r['source_context'];require(keys(c,'sha256 source_sha256 declaration_kind platform set_id mode status reviewer') and c['sha256']==sha(context_bytes) and c['source_sha256']==r['source_sha256'],'context binding')
 require(c['declaration_kind']=='explicit_source_context' and c['status'] in ('source_asserted','unknown') and c['mode'] in MODES and token(c['reviewer']) and token(r['reviewer']),'source declaration')
 require(c['status']!='unknown' or c['mode']=='unknown','unknown declaration cannot assign mode')
 cc=strict_json(context_bytes)
 require(keys(cc,'schema source_sha256 platform set_id mode status evidence_kind source_text_sha256') and cc['schema']=='current_hud_declared_source_context/1','context schema')
 require(all(type(cc[k]) is type(c[k]) and cc[k]==c[k] for k in ('source_sha256','platform','set_id','mode','status')),'frozen context mismatch')
 if cc['status']=='source_asserted':
  require(cc['evidence_kind']=='explicit_source_statement' and type(cc['source_text_sha256']) is str and bool(re.fullmatch('[0-9a-f]{64}',cc['source_text_sha256'])),'asserted source context needs exact text hash')
 else:require(cc['evidence_kind']=='none' and cc['source_text_sha256'] is None,'unknown declaration evidence mismatch')
 require(type(r['mode_conflict']) is bool and r['review_before_model'] is True and r['geometry'] in GEOMETRY,'review state')
 with Image.open(io.BytesIO(source_bytes)) as z:
  require(z.format in ('PNG','JPEG','WEBP') and not getattr(z,'is_animated',False) and z.width*z.height<=12_000_000,'static bounded image')
  im=z.convert('RGB')
 w,h=im.size;require(r['delivered_size']==[w,h] and r['source_rgb_sha256']==sha(im.tobytes()),'RGB binding')
 vp=r['viewport'];require(vp is None or box(vp,w,h),'viewport bounds')
 require(r['geometry']!='complete_reviewed_delivered' or vp is not None,'complete geometry needs viewport')
 anchors=r['anchors'];require(type(anchors) is list and len(anchors)<=len(ROLES),'anchor membership')
 seen=set()
 for a in anchors:
  require(keys(a,'role source_sha256 roi_xyxy roi_rgb_sha256') and a['role'] in ROLES and a['role'] not in seen and a['source_sha256']==r['source_sha256'],'anchor source/role binding')
  seen.add(a['role']);b=a['roi_xyxy'];require(box(b,w,h) and a['roi_rgb_sha256']==sha(im.crop(b).tobytes()),'anchor ROI binding')
  if vp is not None:require(vp[0]<=b[0]<b[2]<=vp[2] and vp[1]<=b[1]<b[3]<=vp[3],'anchor outside viewport')
 reasons=[]
 if c['status']!='source_asserted' or c['platform']!='global_pc' or type(c['set_id']) is not int or c['set_id']!=19 or c['mode']!='standard':reasons.append('not_explicit_standard_set19')
 if c['reviewer']==r['reviewer']:reasons.append('source_and_anchor_reviewer_not_distinct')
 if r['mode_conflict']:reasons.append('reviewed_mode_conflict')
 if r['geometry']!='complete_reviewed_delivered':reasons.append('geometry_not_complete_reviewed')
 if seen!=ROLES:reasons.append('anchor_review_incomplete')
 return dict(schema=SCHEMA,current_standard_private_candidate_route_allowed=not reasons,reasons=reasons,candidate_only=True,qualification=False,native_capture_verified=False,training=False,redistribution=False,source_authentication_verified=False,source_sha256=r['source_sha256'],receipt_sha256=receipt_sha256)
