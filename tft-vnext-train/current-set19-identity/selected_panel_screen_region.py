"""Source-local reviewed display-region companion, no board/bench ownership.

Accepts the existing private Atlas selected-panel review and graph; tests a
reviewed contact inside a reviewed source-pixel region with margin. No inferred
team, slot number, unit deployment, true board/bench ownership or temporal facts.
"""
from __future__ import annotations
import io,math
from pathlib import Path
from PIL import Image
from shop_evidence_cascade import sha
from shop_source_evidence import roi
from selected_panel_evidence import validate_graph,_src,_review
REGIONS={'near_bench_display_strip','far_bench_display_strip','visible_field_region','other_visible_region'}
VIEW={'own','scout','observer','staged','unknown'}
def export_screen_region(path,atlas,selected_graph,record):
 validate_graph(selected_graph,atlas)
 data=Path(path).read_bytes();h=sha(data)
 if h!=selected_graph['source_sha256'] or not _src(record,h):raise ValueError('source mismatch')
 im=Image.open(io.BytesIO(data)).convert('RGB')
 if list(im.size)!=selected_graph['frame_size'] or record.get('native_size')!=list(im.size):raise ValueError('native raster mismatch')
 if any(record.get(k) is not None for k in ('owner','capture_patch','timestamp','canonical_identity','deployment_cell','bench_slot')):raise ValueError('inferred global or positional fact')
 b=selected_graph['subjects'].get('body')
 linked=any(e['kind']=='selected_detail_panel_for_body' and e['to_subject_id']==b for e in selected_graph['reviewed_associations'])
 out={'schema_version':'tftleopard-selected-display-region/1.0','still_id':selected_graph['still_id'],'source_sha256':h,'frame_size':list(im.size),'selected_body_subject_id':b,'view_role':'unknown','view_evidence':None,'display_region_kind':None,'region_evidence':None,'contact_xy_px':None,'contact_uncertainty_px':None,'display_region_association_status':'unknown','ownership':None,'capture_patch':None,'timestamp':None,'canonical_identity':None,'deployment_cell':None,'bench_slot':None}
 view=record.get('view')
 if _src(view,h) and _review(view) and view.get('reviewed_visible_context') is True and view.get('role') in VIEW and view.get('role')!='unknown':
  out['view_role']=view['role'];out['view_evidence']=roi(im,view['bbox'])
 if not linked or b is None:return out
 region=record.get('region');contact=record.get('contact')
 if not _src(region,h) or not _review(region) or region.get('display_region_kind') not in REGIONS:return out
 if not _src(contact,h) or not _review(contact) or contact.get('contact_observed') is not True:return out
 q=roi(im,region['bbox']);l,t,r,bot=q['bbox_xyxy_px'];pt=contact.get('point_xy_px');u=contact.get('uncertainty_px')
 if not isinstance(pt,(list,tuple)) or len(pt)!=2 or not all(type(x) in (int,float) and math.isfinite(x) for x in pt) or type(u) not in (int,float) or not math.isfinite(u) or u<0:return out
 # Ensure point physically corresponds to same previously reviewed body
 # bbox (allow only uncertainty contact intersecting lower edge).
 claims=[c for c in atlas['claims'] if c['subject_id']==b and c['field']=='geometry.body' and c['status']=='known']
 if len(claims)!=1:return out
 bl,bt,br,bb=claims[0]['value'];x,y=pt
 if not (bl-u<=x<=br+u and bt<=y<=bb+u):return out
 # Region must fully contain possible contact. A boundary-overlapping case
 # cannot be promoted to a reviewed display-region relation.
 if not (l<=x-u and x+u<r and t<=y-u and y+u<bot):return out
 out.update(display_region_kind=region['display_region_kind'],region_evidence=q,contact_xy_px=list(pt),contact_uncertainty_px=u,display_region_association_status='reviewed_source_display_region_only')
 return out
