"""Manual selected-panel header/slot supplement to local annotation review.

Source, crop and base-review identities are revalidated. Two reviewers must
agree visible facts, including a complete expected on-screen slot inventory,
before a complete display group can enter the stricter panel contract. Unknown
slot/partial or disagreement suppresses completeness. No underlying item
identity, inventory ownership, upgrade tier or body relation inferred.
"""
from __future__ import annotations
import argparse,copy,json,re
from pathlib import Path
from annotation_review import Session,read_checked,read_review,consensus,write_exclusive,strict,valid_box,contains,iou,intersects,region,sha,digest
DISPLAY='tftleopard-local-panel-display-review/1.0'
SLOT={'visible_occupied_icon','visible_empty_slot','partial_or_occluded','unknown'}
COMPLETE={'visible_occupied_icon','visible_empty_slot'}

class PacketSession(Session):
 """One-raster decode/display cache for repeated exact revalidation in a packet.
 Source bytes are rehashed every access; cache never bypasses hash mismatch.
 Existing annotation Session contract remains unchanged.
 """
 def __init__(self,base,manifest):
  super().__init__(base,manifest);self._cached_frame=None
 def frame(self,source_id):
  c=self._cached_frame
  row=self.sources[source_id]
  if c is not None and c[0]==source_id and all(row[k]==c[3][k]for k in ('source_id','sha256','native_size','group_key','scene_key','same_scene_upgrade_of')):
   read_checked(self.base,{'file':row['file'],'sha256':row['sha256']})
   return c[1].copy(),c[2],copy.deepcopy(c[3])
  im,png,meta=super().frame(source_id);self._cached_frame=(source_id,im.copy(),png,copy.deepcopy(meta));return im,png,meta
 def clear_cache(self):self._cached_frame=None

def template(slot_indices=()):
 if any(type(x)is not int or not 0<=x<=3 for x in slot_indices)or len(set(slot_indices))!=len(slot_indices):raise ValueError('invalid proposed slot indices')
 return {'header':{'visibility':'unknown','bbox_xyxy_px':None,'visible_pip_count':None},'slot_layout':{'expected_visible_slot_indices':list(slot_indices)if slot_indices else None,'complete_expected_layout_reviewed':False},'slots':[{'slot':i,'visibility':'unknown','bbox_xyxy_px':None}for i in slot_indices]}

def validate_display(session,base_review_path,draft):
 r,rh=read_review(session,base_review_path);s=r['source'];panel=r['panel'];pb=panel['bbox_xyxy_px'];im,_,meta=session.frame(s['source_id']);assert s==meta
 strict(draft,('header','slot_layout','slots'))
 hd=draft['header'];strict(hd,('visibility','bbox_xyxy_px','visible_pip_count'));header=region(im,hd['visibility'],hd['bbox_xyxy_px']);n=hd['visible_pip_count']
 if hd['visibility']=='visible':
  if type(n)is not int or not 0<=n<=5:raise ValueError('complete visible header requires explicit literal pip count 0..5')
 elif n is not None:raise ValueError('partial/hidden/unknown header count must be null')
 if header['bbox_xyxy_px']is not None and not contains(pb,header['bbox_xyxy_px']):raise ValueError('header ROI not within reviewed panel')
 header['visible_pip_count']=n
 lay=draft['slot_layout'];strict(lay,('expected_visible_slot_indices','complete_expected_layout_reviewed'));idx=lay['expected_visible_slot_indices'];att=lay['complete_expected_layout_reviewed']
 if type(att)is not bool or (idx is not None and (not isinstance(idx,list)or not 1<=len(idx)<=4 or not all(type(i)is int and 0<=i<=3 for i in idx)or len(set(idx))!=len(idx))):raise ValueError('invalid expected visible slot inventory')
 if att and idx is None:raise ValueError('complete layout attestation requires expected slot indices')
 if not isinstance(draft['slots'],list)or len(draft['slots'])>4:raise ValueError('invalid slot rows')
 slots=[];seen=set();boxes=[]
 for x in draft['slots']:
  strict(x,('slot','visibility','bbox_xyxy_px'));k=x['slot'];v=x['visibility'];b=x['bbox_xyxy_px']
  if type(k)is not int or not 0<=k<=3 or k in seen or v not in SLOT:raise ValueError('invalid/duplicate slot index or visibility')
  seen.add(k)
  if idx is not None and att and k not in idx:raise ValueError('slot outside explicitly expected layout')
  if v=='unknown':
   if b is not None:raise ValueError('unknown display slot cannot supply geometry')
   crop=None
  else:
   valid_box(b,im.size)
   if not contains(pb,b):raise ValueError('slot ROI outside reviewed panel')
   if any(intersects(b,old)>0 for old in boxes):raise ValueError('overlapping reviewed slot ROIs')
   boxes.append(b);crop=sha(im.crop(b).tobytes())
  slots.append({'slot':k,'visibility':v,'bbox_xyxy_px':b,'crop_rgb_sha256':crop,'source_sha256':s['sha256']})
 if (header['bbox_xyxy_px']is not None or boxes or att)and panel['visibility']not in ('visible','partial'):raise ValueError('display evidence requires reviewed visible/partial panel')
 # A reviewer may explicitly know layout but not see a slot; missing rows are
 # withheld rather than filled in or called empty. No auto group completion.
 return {'schema_version':DISPLAY,'source':s,'base_review_sha256':rh,'reviewer_key':r['reviewer_key'],'header':header,'slot_layout':{'expected_visible_slot_indices':sorted(idx)if idx is not None else None,'complete_expected_layout_reviewed':att},'slots':sorted(slots,key=lambda x:x['slot']),'canonical_identity':None,'item_identity':None,'inventory_state':None,'owner':None,'unit_star_tier':None,'scope':'literal visible selected-panel screen display only; no world inventory/body association'}

def _draft(r):
 return {'header':{k:r['header'][k]for k in ('visibility','bbox_xyxy_px','visible_pip_count')},'slot_layout':r['slot_layout'],'slots':[{k:x[k]for k in ('slot','visibility','bbox_xyxy_px')}for x in r['slots']]}
def read_display(session,base,path):
 p=Path(path);raw=p.read_bytes();r=json.loads(raw)
 if r!=validate_display(session,base,_draft(r)):raise ValueError('display review differs from exact source revalidation')
 return r,sha(raw)

def _header_gate(a,b,panel_bbox):
 if a['visibility']!='visible'or b['visibility']!='visible':return 'partial_or_hidden'if a['visibility']==b['visibility']=='partial'else 'unknown'
 l,t,r,bt=panel_bbox;w=r-l;c=(l+r)/2;nom=[round(c-.18*w),t,round(c+.18*w),round(t+.15*w)]
 return 'complete_visible'if contains(a['bbox_xyxy_px'],nom)and contains(b['bbox_xyxy_px'],nom)else 'unknown'

def review_ref(session,path,h):
 p=Path(path).resolve()
 if session.base not in p.parents or not digest(h) or sha(p.read_bytes())!=h:raise ValueError('review input outside authorized base or changed')
 return {'file':str(p.relative_to(session.base)),'sha256':h}

def compare_display(session,left_base,left_display,right_base,right_display,locale):
 if not isinstance(locale,str)or not re.fullmatch('[a-z]{2}_[A-Z]{2}',locale):raise ValueError('explicit caller-declared locale required (e.g. en_US)')
 a,ha=read_display(session,left_base,left_display);b,hb=read_display(session,right_base,right_display)
 if a['source']!=b['source']or a['reviewer_key']==b['reviewer_key']:raise ValueError('two distinct reviewers of exact same raster/index required')
 br_a,_=read_review(session,left_base);br_b,_=read_review(session,right_base);main=consensus(session,left_base,right_base);s=a['source'];h=s['sha256'];reviewers=[a['reviewer_key'],b['reviewer_key']]
 pb=br_a['panel'];qb=br_b['panel'];panel_ok=pb['visibility']in ('visible','partial')and qb['visibility']in ('visible','partial')and iou(pb['bbox_xyxy_px'],qb['bbox_xyxy_px'])>=.5
 dis=[]
 if not panel_ok:dis.append('panel_geometry_or_visibility')
 x=a['header'];y=b['header'];pip_known=False
 if x['visibility']!=y['visibility']:dis.append('header_visibility')
 elif x['bbox_xyxy_px']is not None or y['bbox_xyxy_px']is not None:
  if iou(x['bbox_xyxy_px'],y['bbox_xyxy_px'])<.5:dis.append('header_geometry')
  elif x['visible_pip_count']!=y['visible_pip_count']:dis.append('header_pip_count')
  elif panel_ok and x['visibility']=='visible':pip_known=True
 pips=x['visible_pip_count']if pip_known else None
 header_record={'visibility':'visible'if pip_known else 'unknown','visible_pip_count':pips,'source_sha256':h,'bbox_xyxy_px':x['bbox_xyxy_px']if pip_known else None,'crop_rgb_sha256':x['crop_rgb_sha256']if pip_known else None,'other_review_bbox_xyxy_px':y['bbox_xyxy_px']if pip_known else None,'other_review_crop_rgb_sha256':y['crop_rgb_sha256']if pip_known else None,'unit_star_tier':None}
 al=a['slot_layout'];bl=b['slot_layout'];expected=al['expected_visible_slot_indices'];layout_agreed=bool(panel_ok and al['complete_expected_layout_reviewed']and bl['complete_expected_layout_reviewed']and expected is not None and expected==bl['expected_visible_slot_indices'])
 if not layout_agreed:dis.append('slot_inventory_unattested_or_disagreed')
 am={z['slot']:z for z in a['slots']};bm={z['slot']:z for z in b['slots']};indices=sorted(set(am)|set(bm)|set(expected or [])|set(bl['expected_visible_slot_indices']or []))
 slots=[];guard_slots=[];occupied=[]
 for k in indices:
  f=am.get(k);g=bm.get(k);state='unknown';bbox=None;crop=None;ind=False
  if f is None or g is None:dis.append(f'slot_{k}_missing_review')
  elif f['visibility']!=g['visibility']:dis.append(f'slot_{k}_visibility')
  elif f['visibility']=='unknown':pass
  elif iou(f['bbox_xyxy_px'],g['bbox_xyxy_px'])<.5:dis.append(f'slot_{k}_geometry')
  elif not panel_ok:dis.append(f'slot_{k}_panel_unresolved')
  else:
   state=f['visibility'];bbox=f['bbox_xyxy_px'];crop=f['crop_rgb_sha256'];ind=True
   if state=='visible_occupied_icon':occupied.append(bbox)
  slots.append({'slot':k,'visibility':state,'source_sha256':h,'bbox_xyxy_px':bbox,'crop_rgb_sha256':crop,'independently_reviewed':ind,'left_review':f,'right_review':g})
  guard_slots.append({z:slots[-1][z]for z in ('slot','visibility','source_sha256','bbox_xyxy_px','crop_rgb_sha256','independently_reviewed')})
 complete=bool(layout_agreed and indices==expected and all(z['visibility']in COMPLETE and z['independently_reviewed']for z in slots))
 count=len(occupied)if complete else None
 # Preserve the known visible lower bound separately when the total is unknown.
 display={'source_sha256':h,'expected_slot_indices':expected if layout_agreed else None,'expected_layout_consensus':layout_agreed,'complete_display_group':complete,'reviewed_visible_icon_count':count,'reviewed_visible_occupied_lower_bound':len(occupied),'slots':slots,'item_identities':None,'inventory_state':None,'owner':None}
 guard=None;candidate_row=None;selected=copy.deepcopy(main['selected_panel_evidence_record'])
 if panel_ok:
  ed={'source_sha256':h,'slot_observations':guard_slots,'reviewed_expected_visible_slot_indices':expected if layout_agreed else None,'slot_layout_reviewers':reviewers,'slot_layout_complete_reviewed':layout_agreed,'reviewed_visible_icon_count':count,'visible_count_independently_reviewed':complete,'icon_bboxes':occupied if complete else [],'visibility':'complete_visible_square_group'if complete else 'partial_or_unknown','geometry_reviewed_or_proposed':True,'explicit_zero_visible_squares_reviewed':count==0}
  guard={'source_sha256':h,'reviewed_visible_detail_panel':True,'panel_outer_xyxy':pb['bbox_xyxy_px'],'header_visibility':_header_gate(x,y,pb['bbox_xyxy_px'])if pip_known else 'unknown','literal_name_visibility':'complete_visible'if main['literal_agreement']else 'unknown','portrait_visibility':'unknown','equipment_display':ed}
  if selected is not None:
   if pip_known:selected['stars']={'source_sha256':h,'verified':True,'reviewers':reviewers,'bbox':x['bbox_xyxy_px'],'bbox_roi_sha256':x['crop_rgb_sha256'],'visible_pip_count':pips}
   if complete:
    im,_,_=session.frame(s['source_id']);boxes=[z['bbox_xyxy_px']for z in slots];bbox=[min(v[0]for v in boxes),min(v[1]for v in boxes),max(v[2]for v in boxes),max(v[3]for v in boxes)];selected['panel_items']={'source_sha256':h,'verified':True,'reviewers':reviewers,'bbox':bbox,'bbox_roi_sha256':sha(im.crop(bbox).tobytes()),'visible_square_count':count}
  if s['native_size']==[1280,720]:
   candidate_row={'file':session.sources[s['source_id']]['file'],'source_sha256':h,'native_size':s['native_size'],'group':s['group_key'],'group_key':s['group_key'],'scene_key':s['scene_key'],'same_scene_upgrade_of':s['same_scene_upgrade_of'],'locale':locale,'locale_caller_declared':True,'reviewed_printed_name':main['palette_query_panel_review']['printed_name']if main['palette_query_panel_review']is not None else None,'reviewed_visible_pip_count':pips,'reviewed_visible_icon_count':count,'reviewed_panel':guard,'competing_body_item_groups':[],'competitor_set_complete_reviewed':False}
 refs={'left_base':review_ref(session,left_base,main['review_document_sha256'][0]),'left_display':review_ref(session,left_display,ha),'right_base':review_ref(session,right_base,main['review_document_sha256'][1]),'right_display':review_ref(session,right_display,hb)}
 return {'schema_version':'tftleopard-local-panel-display-consensus/1.0','review_input_refs':refs,'source':s,'reviewer_keys':reviewers,'base_review_sha256':main['review_document_sha256'],'display_review_sha256':[ha,hb],'locale':locale,'locale_caller_declared':True,'header':header_record,'equipment_display':display,'display_discrepancies':dis,'base_discrepancies':main['discrepancies'],'panel1280_review':guard if s['native_size']==[1280,720]else None,'panel1280_candidate_row':candidate_row,'selected_panel_evidence_record':selected,'palette_query_panel_review':main['palette_query_panel_review'],'palette_query_body_proposals':main['palette_query_body_proposals'],'relation_consensus_status':main['relation_consensus_status'],'competitor_set_complete_verified':False,'canonical_identity':None,'item_identity':None,'inventory_state':None,'owner':None,'unit_star_tier':None,'scope':'Two supplied exact-source manual reviews, first ROI retained; literal display only; no independent model score, no inventory/body ownership, no verified capture patch or time relation.'}

def compile_candidate_manifest(session,packet_paths,*,allow_same_scene_resolution_diagnostics=False):
 return _compile_rows([(session,path)for path in packet_paths],allow_same_scene_resolution_diagnostics=allow_same_scene_resolution_diagnostics)

def compile_review_batches(base,batches,*,allow_same_scene_resolution_diagnostics=False):
 """Merge independently frozen immutable source manifests under one authorized base.
 Every packet is revalidated using its own exact manifest; no editing old manifests.
 """
 base=Path(base).resolve();sessions={};pairs=[]
 for b in batches:
  strict(b,('manifest','packet'));mf=(base/b['manifest']).resolve();pk=(base/b['packet']).resolve()
  if base not in mf.parents or base not in pk.parents:raise ValueError('batch files outside authorized base')
  if mf not in sessions:sessions[mf]=PacketSession(base,mf)
  pairs.append((sessions[mf],pk))
 return _compile_rows(pairs,allow_same_scene_resolution_diagnostics=allow_same_scene_resolution_diagnostics)

def _compile_rows(pairs,*,allow_same_scene_resolution_diagnostics=False):
 if not pairs:raise ValueError('at least one reviewed packet required')
 rows=[];seen=set();scenes=set();packet_hashes=[];manifest_hashes=set()
 for session,path in pairs:
  manifest_hashes.add(session.manifest_sha256)
  raw=Path(path).read_bytes();p=json.loads(raw)
  if p.get('schema_version')!='tftleopard-local-panel-display-consensus/1.0' or any(p.get(k)is not None for k in ('canonical_identity','item_identity','inventory_state','owner','unit_star_tier')):raise ValueError('unsafe/unrecognized display packet')
  refs=p.get('review_input_refs');strict(refs,('left_base','left_display','right_base','right_display'))
  inpaths=[]
  for k in ('left_base','left_display','right_base','right_display'):
   q=refs[k];strict(q,('file','sha256'));f=(session.base/q['file']).resolve()
   if review_ref(session,f,q['sha256'])!=q:raise ValueError('review input path/hash mismatch')
   inpaths.append(f)
  if p!=compare_display(session,*inpaths,p['locale']):raise ValueError('display consensus packet differs from source/reviewer revalidation')
  source=p.get('source')or {};r=p.get('panel1280_candidate_row')
  if r is None:raise ValueError('packet has no supported native1280 candidate row')
  im,_,meta=session.frame(source.get('source_id'));g=r['reviewed_panel']['equipment_display']
  if source!=meta or r['source_sha256']!=source['sha256']or r['native_size']!=source['native_size']or r['file']!=session.sources[source['source_id']]['file']or r['group_key']!=source['group_key']or r['scene_key']!=source['scene_key']or r['same_scene_upgrade_of']!=source['same_scene_upgrade_of']or r['source_sha256']in seen or r['competitor_set_complete_reviewed']is not False or r['competing_body_item_groups']!=[]:raise ValueError('unbound or duplicate candidate row')
  # Packet is a private derived assertion, not authentication of reviewers.
  # Recheck the geometry/hash and expected-slot invariant using the strict input contract.
  from panel1280_source_contract import validate_layout
  checked=validate_layout(im,source['sha256'],r['reviewed_panel'])
  if checked['equipment_display']['visibility']!=g['visibility'] and g['visibility']=='complete_visible_square_group':raise ValueError('candidate packet claimed unattested complete display')
  sk=(source['group_key'],source['scene_key'])
  if not allow_same_scene_resolution_diagnostics and (sk in scenes or source['same_scene_upgrade_of']is not None):raise ValueError('same-scene/upgrade not an independent prospective row')
  scenes.add(sk);seen.add(r['source_sha256']);rows.append(copy.deepcopy(r));packet_hashes.append(sha(raw))
  if isinstance(session,PacketSession):session.clear_cache()
 return {'schema_version':'tftleopard-local-panel1280-candidate-input/1.0','scope':'Exact private two-review candidate rows, source and slot geometry rechecked. Caller must separately freeze sources before predictions and establish independence; no model benchmark or canonical truth. Same-scene resolution diagnostics allowed only by explicit separate flag.' if allow_same_scene_resolution_diagnostics else 'Exact private two-review candidate rows; same-scene upgrades excluded by default. Caller must separately freeze source/label/model versions and establish independence before any prospective benchmark; no model benchmark or canonical truth.','packet_sha256':packet_hashes,'source_manifest_sha256s':sorted(manifest_hashes),'declared_distinct_scenes':len(scenes),'source_groups':len({r['group_key']for r in rows}),'rows':rows}

def main():
 p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--manifest',type=Path);sub=p.add_subparsers(dest='command',required=True)
 t=sub.add_parser('template');t.add_argument('--slot',type=int,action='append',default=[]);t.add_argument('--output',required=True,type=Path)
 t=sub.add_parser('record');t.add_argument('--review',required=True,type=Path);t.add_argument('--draft',required=True,type=Path);t.add_argument('--output',required=True,type=Path)
 t=sub.add_parser('compare');t.add_argument('--left-review',required=True,type=Path);t.add_argument('--left-display',required=True,type=Path);t.add_argument('--right-review',required=True,type=Path);t.add_argument('--right-display',required=True,type=Path);t.add_argument('--locale',required=True);t.add_argument('--output',required=True,type=Path)
 t=sub.add_parser('compile');t.add_argument('--packet',required=True,type=Path,action='append');t.add_argument('--allow-same-scene-resolution-diagnostics',action='store_true');t.add_argument('--output',required=True,type=Path)
 t=sub.add_parser('compile-batches');t.add_argument('--batch-list',required=True,type=Path);t.add_argument('--allow-same-scene-resolution-diagnostics',action='store_true');t.add_argument('--output',required=True,type=Path)
 x=p.parse_args()
 if x.command!='compile-batches' and x.manifest is None:p.error('--manifest required for this command')
 s=PacketSession(x.base,x.manifest)if x.command!='compile-batches'else None
 if x.command=='template':r=template(x.slot)
 elif x.command=='record':r=validate_display(s,x.review,json.loads(x.draft.read_text()))
 elif x.command=='compare':r=compare_display(s,x.left_review,x.left_display,x.right_review,x.right_display,x.locale)
 elif x.command=='compile':r=compile_candidate_manifest(s,x.packet,allow_same_scene_resolution_diagnostics=x.allow_same_scene_resolution_diagnostics)
 else:r=compile_review_batches(x.base,json.loads(x.batch_list.read_text()),allow_same_scene_resolution_diagnostics=x.allow_same_scene_resolution_diagnostics)
 print(write_exclusive(x.output,r))
if __name__=='__main__':main()
