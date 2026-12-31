"""Opt-in metadata guard for the fixed size prior; no semantic/native verification or adjustment."""
import hashlib,json,re
HEX=re.compile(r'^[0-9a-f]{64}$')
KEYS={'source_sha256','raster_dimensions','viewport_xyxy','capture_status','scope','world_region_xyxy','panel_outer_xyxy','geometry_review_sha256','scale_review_sha256','scale_status'}
def hex64(s):return type(s) is str and HEX.fullmatch(s) is not None
def rect(b,W,H):return type(b) is list and len(b)==4 and all(type(n)is int for n in b) and 0<=b[0]<b[2]<=W and 0<=b[1]<b[3]<=H
def overlaps(a,b):return max(a[0],b[0])<min(a[2],b[2]) and max(a[1],b[1])<min(a[3],b[3])
def contains(a,b):return a[0]<=b[0] and a[1]<=b[1] and b[2]<=a[2] and b[3]<=a[3]
def read_receipt(raw):
 def pairs(seq):
  out={}
  for k,v in seq:
   if k in out:raise ValueError('duplicate JSON key')
   out[k]=v
  return out
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
def admission(raw,*,expected_receipt_sha256,verified_source_sha256,verified_dimensions,expected_scale_review_sha256,expected_geometry_review_sha256):
 if not all(hex64(x) for x in (expected_receipt_sha256,verified_source_sha256,expected_scale_review_sha256,expected_geometry_review_sha256)):return None,'external_trust_anchors_required'
 if type(raw)is not bytes or len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=expected_receipt_sha256:return None,'receipt_digest_mismatch'
 try:d=read_receipt(raw)
 except (ValueError,UnicodeError):return None,'invalid_receipt'
 if type(d)is not dict or set(d)!=KEYS:return None,'unknown_missing_scope_fields'
 if type(verified_dimensions) not in (list,tuple) or len(verified_dimensions)!=2 or not all(type(i)is int and i>0 for i in verified_dimensions):return None,'invalid_verified_dimensions'
 W,H=verified_dimensions
 if d['source_sha256']!=verified_source_sha256 or type(d['raster_dimensions'])is not list or any(type(i)is not int for i in d['raster_dimensions']) or d['raster_dimensions']!=[W,H]:return None,'source_mismatch'
 if d['capture_status']!='verified_native_untransformed_full_frame' or d['viewport_xyxy']!=[0,0,W,H] or not rect(d['viewport_xyxy'],W,H):return None,'native_full_viewport_unverified'
 if d['scale_status']!='independently_reviewed_compatible_with_fixed_prior' or d['scale_review_sha256']!=expected_scale_review_sha256:return None,'prior_scale_incompatible_or_unverified'
 if d['geometry_review_sha256']!=expected_geometry_review_sha256 or not rect(d['world_region_xyxy'],W,H):return None,'world_geometry_unverified'
 if d['scope']=='reviewed_world_only':
  if d['panel_outer_xyxy'] is not None:return None,'contradictory_world_scope'
 elif d['scope']=='reviewed_world_with_panel':
  if not rect(d['panel_outer_xyxy'],W,H):return None,'panel_geometry_unverified'
 else:return None,'unknown_scope'
 return d,'metadata_admitted_not_semantic_truth'
def correction_allowed(scope,original_box,adjusted_box):
 """Use only a scope returned by admission with independently trusted anchors."""
 if scope is None:return False
 W,H=scope['raster_dimensions'];world=scope['world_region_xyxy'];panel=scope['panel_outer_xyxy']
 if not all(rect(x,W,H) for x in (original_box,adjusted_box)):return False
 return all(contains(world,x) and (panel is None or not overlaps(panel,x)) for x in (original_box,adjusted_box))
