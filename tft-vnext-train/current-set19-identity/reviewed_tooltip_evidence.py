"""Manual source-local tooltip and armory literal evidence companion to Atlas.

Literal reviewed UI text is not an equipped item identity, clicked outcome,
consumable application, or holder/world-body relation. Machine OCR/icon ranks
cannot satisfy the two-reviewer input contract.
"""
from __future__ import annotations
import io,sys
from pathlib import Path
from PIL import Image
from shop_evidence_cascade import ROOT,sha
from shop_source_evidence import roi
from selected_panel_evidence import _review,_src
ROLES={'printed_equipped_item_owner_footer','printed_consumable_target_footer','printed_footer_semantics_unknown'}
def _text(v):return isinstance(v,str) and bool(v.strip()) and len(v)<=512
def export_tooltip_review(path,expected_sha256,record,*,locator,group_key,private=True):
 data=Path(path).read_bytes()
 if sha(data)!=expected_sha256 or not _src(record,expected_sha256):raise ValueError('source SHA mismatch')
 im=Image.open(io.BytesIO(data)).convert('RGB')
 if list(im.size)!=record.get('native_size'):raise ValueError('source dimensions mismatch')
 if any(record.get(k) is not None for k in ('capture_patch','timestamp','owner','clicked_outcome','world_body_holder','canonical_item_id')):raise ValueError('unverified inferred fact')
 side=ROOT.parent/'still-evidence-atlas'
 if str(side) not in sys.path:sys.path.insert(0,str(side))
 from still_builder import Builder
 b=Builder(private=private,label='Reviewed literal tooltip and armory source-local evidence')
 sid=b.still(sha=expected_sha256,locator=locator,group_key=group_key,width=im.width,height=im.height,verified=True,note='Static source tooltip/offer display only; no capture patch, time or holder assignment.')
 screen=b.subject(sid,'screen','source-screen')
 graph={'schema_version':'tftleopard-tooltip-visual-evidence/1.0','still_id':sid,'source_sha256':expected_sha256,'frame_size':list(im.size),'capture_patch':None,'owner':None,'timestamp':None,'clicked_outcome':None,'world_body_holder':None,'canonical_item_id':None,'subjects':{},'visual_observations':[],'display_associations':[],'unknowns':[]}
 def ev(obj,key,note):
  if not _src(obj,expected_sha256):raise ValueError('cross-source review')
  q=roi(im,obj[key]);stored=obj.get(key+'_roi_sha256')
  if stored is not None and stored!=q['roi_sha256']:raise ValueError('reviewed crop hash mismatch')
  return b.evidence(sid,'visible_pixels',locator,note,q['bbox_xyxy_px'],q['roi_sha256'],'raw_rgb')
 def observe(sub,kind,value,evidence,obj,*,literal):
  graph['visual_observations'].append({'subject_id':sub,'kind':kind,'value':value,'literal_text':literal,'review_status':'reviewed_source_visible','evidence_ids':evidence,'reviewer_keys':list(obj['reviewers'])})
  if literal:b.claim(sid,sub,'hud.text_raw','manual_label','known','visible_text',value=value,reviewer='source-review-consensus',evidence=evidence,note='Literal reviewed UI text; not canonical item or holder fact. '+kind)
 tooltip=record.get('tooltip');tip_sub=None;tip_ev=None
 if _src(tooltip,expected_sha256) and _review(tooltip) and _text(tooltip.get('printed_title')):
  tip_sub=b.subject(sid,'overlay','visible-item-tooltip',screen);graph['subjects']['tooltip']=tip_sub
  tip_ev=ev(tooltip,'outer_bbox','Reviewed visible item tooltip panel, no activation/click proof.')
  title=ev(tooltip,'title_bbox','Literal reviewed tooltip title.')
  ids=[tip_ev,title]
  if tooltip.get('icon_bbox') is not None:ids.append(ev(tooltip,'icon_bbox','Reviewed icon square appearance; not an identified item icon.'))
  observe(tip_sub,'printed_item_tooltip_title',tooltip['printed_title'],ids,tooltip,literal=True)
  b.claim(sid,tip_sub,'item.identity','manual_label','unknown','unknown',reviewer='source-review-consensus',evidence=ids,note='No canonical equipped-item identity; literal tooltip title recorded separately.')
  # Preserve exact stat tokens separately. Description summaries are nonliteral.
  stats=record.get('stats',[])
  for i,x in enumerate(stats):
   if not _src(x,expected_sha256) or not _review(x) or not _text(x.get('printed_stat_text')):graph['unknowns'].append('stat_text_'+str(i));continue
   sub=b.subject(sid,'hud_field','tooltip-literal-stat-'+str(i),tip_sub);e=ev(x,'bbox','Reviewed visible text token; ROI may be coarse tooltip panel, not exact individual glyphs.')
   observe(sub,'printed_tooltip_stat_text',x['printed_stat_text'],[e],x,literal=True)
  remaining=record.get('remaining_uses')
  if _src(remaining,expected_sha256) and _review(remaining) and remaining.get('consumable_context_reviewed') is True and type(remaining.get('visible_uses_count')) is int and 0<=remaining['visible_uses_count']<=9999:
   sub=b.subject(sid,'other','visible-consumable-use-count',tip_sub);e=ev(remaining,'bbox','Reviewed visible consumable uses count, not inferred inventory or use/action.')
   observe(sub,'visible_consumable_remaining_uses_count',remaining['visible_uses_count'],[e],remaining,literal=False)
  elif remaining is not None:graph['unknowns'].append('visible_consumable_remaining_uses')
  desc=record.get('description_summary')
  if _src(desc,expected_sha256) and _review(desc) and _text(desc.get('reviewed_visible_summary')):
   sub=b.subject(sid,'other','tooltip-description-review',tip_sub);e=ev(desc,'bbox','Reviewed visible tooltip description region; nonliteral summary, not raw OCR.')
   observe(sub,'reviewed_tooltip_description_summary',desc['reviewed_visible_summary'],[e],desc,literal=False)
 else:graph['unknowns'].append('tooltip_title')
 footer=record.get('footer')
 if tip_sub and _src(footer,expected_sha256) and _review(footer):
  role=footer.get('role')
  if role in ROLES and _text(footer.get('printed_text')):
   fs=b.subject(sid,'hud_field','tooltip-footer-literal',tip_sub);graph['subjects']['footer']=fs
   ft=ev(footer,'text_bbox','Literal reviewed tooltip footer text, source-display only.')
   fe=[ft]
   if footer.get('portrait_bbox') is not None:fe.append(ev(footer,'portrait_bbox','Reviewed footer portrait appearance; no canonical unit assignment.'))
   observe(fs,role,footer['printed_text'],fe,footer,literal=True)
   graph['display_associations'].append({'kind':'tooltip_footer_display_relation','role':role,'from_subject_id':tip_sub,'to_subject_id':fs,'status':'reviewed_ui_display_only','evidence_ids':[tip_ev]+fe,'reviewer_keys':list(footer['reviewers'])})
  elif role=='reviewed_no_visible_footer' and footer.get('printed_text') is None:
   e=ev(footer,'reviewed_region_bbox','Reviewers established no visible footer text in supplied tooltip panel; no assertion about actual item owner.')
   observe(tip_sub,'no_visible_tooltip_footer',None,[e],footer,literal=False)
  else:graph['unknowns'].append('footer_literal_or_semantics')
 else:graph['unknowns'].append('footer_literal_or_semantics')
 armory=record.get('armory')
 if _src(armory,expected_sha256) and _review(armory):
  group=b.subject(sid,'overlay','visible-armory-offers',screen);graph['subjects']['armory']=group
  arm=ev(armory,'outer_bbox','Reviewed offered choices display; no selected or equipped outcome.')
  for i,q in enumerate(armory.get('offers',[])):
   if not _src(q,expected_sha256) or not _review(q) or not _text(q.get('printed_title')):graph['unknowns'].append('offer_'+str(i));continue
   sub=b.subject(sid,'item_slot','visible-offer-'+str(i),group)
   title=ev(q,'title_bbox','Reviewed literal printed offered item title.')
   outer=ev(q,'outer_bbox','Reviewed offer display box, not acquired item.')
   ids=[arm,outer,title]
   if q.get('icon_bbox') is not None:ids.append(ev(q,'icon_bbox','Visible offered icon square, not independently recognized item identity.'))
   observe(sub,'printed_armory_offer_title',q['printed_title'],ids,q,literal=True)
   b.claim(sid,sub,'item.identity','manual_label','unknown','unknown',reviewer='source-review-consensus',evidence=ids,note='Offered display label is not chosen/acquired/equipped item identity.')
 else:graph['unknowns'].append('armory_offers')
 release=b.finish();validate_tooltip_graph(graph,release)
 return release,graph
def validate_tooltip_graph(g,atlas):
 expected={'schema_version','still_id','source_sha256','frame_size','capture_patch','owner','timestamp','clicked_outcome','world_body_holder','canonical_item_id','subjects','visual_observations','display_associations','unknowns'}
 if set(g)!=expected:raise ValueError('unexpected graph keys')
 if g.get('schema_version')!='tftleopard-tooltip-visual-evidence/1.0' or any(g.get(k) is not None for k in ('capture_patch','owner','timestamp','clicked_outcome','world_body_holder','canonical_item_id')):raise ValueError('inferred global fact prohibited')
 still=next((s for s in atlas['stills'] if s['id']==g['still_id']),None)
 if not still or [still['width'],still['height']]!=g['frame_size'] or next(s['sha256'] for s in atlas['sources'] if s['id']==still['source_id'])!=g['source_sha256']:raise ValueError('source mismatch')
 subjects={s['id']:s for s in atlas['subjects'] if s['still_id']==still['id']};evs={e['id']for e in atlas['evidence'] if e['still_id']==still['id']}
 if any(x not in subjects for x in g['subjects'].values()):raise ValueError('cross-still subject')
 literal={'printed_item_tooltip_title','printed_tooltip_stat_text','printed_armory_offer_title'}|ROLES
 observed={}
 for o in g['visual_observations']:
  if set(o)!={'subject_id','kind','value','literal_text','review_status','evidence_ids','reviewer_keys'} or o['review_status']!='reviewed_source_visible':raise ValueError('unexpected observation fields')
  if o['subject_id'] not in subjects or not o['evidence_ids'] or any(e not in evs for e in o['evidence_ids']) or len(set(o['reviewer_keys']))<2:raise ValueError('unbound visual observation')
  k=o['kind'];v=o['value'];key=(o['subject_id'],k)
  if key in observed:raise ValueError('duplicate observation')
  observed[key]=o
  if k in literal:
   if o['literal_text'] is not True or not _text(v):raise ValueError('literal text required')
  elif k=='reviewed_tooltip_description_summary':
   if o['literal_text'] is not False or not _text(v):raise ValueError('nonliteral description summary required')
  elif k=='visible_consumable_remaining_uses_count':
   if o['literal_text'] is not False or type(v) is not int or not 0<=v<=9999:raise ValueError('visible consumable count required')
  elif k=='no_visible_tooltip_footer':
   if o['literal_text'] is not False or v is not None:raise ValueError('unknown visible footer value')
  else:raise ValueError('unsupported typed visual observation')
  if k=='printed_item_tooltip_title' and o['subject_id']!=g['subjects'].get('tooltip'):raise ValueError('title subject mismatch')
  if k in ROLES and o['subject_id']!=g['subjects'].get('footer'):raise ValueError('footer subject mismatch')
  if k=='printed_armory_offer_title' and subjects[o['subject_id']]['parent_subject_id']!=g['subjects'].get('armory'):raise ValueError('offer subject mismatch')
  if k in ('printed_tooltip_stat_text','reviewed_tooltip_description_summary','visible_consumable_remaining_uses_count') and subjects[o['subject_id']]['parent_subject_id']!=g['subjects'].get('tooltip'):raise ValueError('tooltip child subject mismatch')
 if len(g['display_associations'])>1:raise ValueError('multiple footer associations')
 for r in g['display_associations']:
  if set(r)!={'kind','role','from_subject_id','to_subject_id','status','evidence_ids','reviewer_keys'}:raise ValueError('unexpected display relation fields')
  if r['kind']!='tooltip_footer_display_relation' or r['role'] not in ROLES or r['status']!='reviewed_ui_display_only' or r['from_subject_id']!=g['subjects'].get('tooltip') or r['to_subject_id']!=g['subjects'].get('footer') or any(r[k] not in subjects for k in ('from_subject_id','to_subject_id')) or not r['evidence_ids'] or any(e not in evs for e in r['evidence_ids']) or len(set(r['reviewer_keys']))<2:raise ValueError('unsupported footer edge')
  if (r['from_subject_id'],'printed_item_tooltip_title') not in observed or (r['to_subject_id'],r['role']) not in observed or (r['from_subject_id'],'no_visible_tooltip_footer') in observed:raise ValueError('footer edge must match its literal reviewed display role')
 if any(c['status']=='known' and c['field'] in ('unit.identity','item.identity','item.holder_relation') for c in atlas['claims']):raise ValueError('no canonical or world holder fact')
 return True
