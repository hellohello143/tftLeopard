"""Atlas-compatible, source-local selected-detail association sidecar.

Manual reviewed visual observations only. Machine portrait/body/ring candidates
never manufacture an association. Existing Atlas still schema unchanged; the
companion graph adds typed visual counts and cross-subject references.
"""
from __future__ import annotations
import json,sys,re,io,hashlib
from pathlib import Path
from PIL import Image
from shop_evidence_cascade import ROOT,sha
from shop_source_evidence import roi
def _review(r):
    return isinstance(r,dict) and r.get('verified') is True and isinstance(r.get('reviewers'),list) and len(set(r['reviewers']))>=2 and all(isinstance(k,str) and k for k in r['reviewers'])
def _src(r,h):
    return isinstance(r,dict) and r.get('source_sha256')==h
def _bounded_count(v):return type(v) is int and 0<=v<=5
def export_selected_panel(path,expected_sha256,record,*,locator,group_key,private=True):
    """Caller supplies independent reviewer consensus, not automated inference.
    Unknown/mismatched evidence is withheld, never repaired using machine rank.
    """
    data=Path(path).read_bytes()
    if sha(data)!=expected_sha256 or not _src(record,expected_sha256):raise ValueError('source SHA mismatch')
    im=Image.open(io.BytesIO(data)).convert('RGB')
    if record.get('native_size')!=list(im.size):raise ValueError('source dimensions mismatch')
    if record.get('capture_patch') is not None or record.get('timestamp') is not None or record.get('owner') is not None:raise ValueError('unsupported inferred context')
    side=ROOT.parent/'still-evidence-atlas'
    if str(side) not in sys.path:sys.path.insert(0,str(side))
    from still_builder import Builder
    b=Builder(private=private,label='Reviewed selected detail-panel source evidence, no canonical identity')
    sid=b.still(sha=expected_sha256,locator=locator,group_key=group_key,width=im.width,height=im.height,verified=True,note='Exact still only; capture build, ownership and time unverified.')
    screen=b.subject(sid,'screen','source-screen')
    graph={'schema_version':'tftleopard-selected-visual-evidence/1.0','still_id':sid,'source_sha256':expected_sha256,'frame_size':list(im.size),'capture_patch':None,'owner':None,'timestamp':None,'canonical_identity':None,'subjects':{},'visual_observations':[],'reviewed_associations':[],'unknowns':[]}
    def ev(subrecord,box_key,note):
        if not _src(subrecord,expected_sha256):raise ValueError('cross-source subrecord')
        q=roi(im,subrecord[box_key])
        # If a reviewer saved exact ROI hash, require equality. Otherwise hash
        # the independently reviewed coordinates now, never claim prior hash.
        recorded=subrecord.get(box_key+'_roi_sha256')
        if recorded is not None and recorded!=q['roi_sha256']:raise ValueError('reviewed crop hash mismatch')
        return b.evidence(sid,'visible_pixels',locator,note,q['bbox_xyxy_px'],q['roi_sha256'],'raw_rgb')
    def observation(subject,kind,value,ids,review):
        graph['visual_observations'].append({'subject_id':subject,'kind':kind,'value':value,'review_status':'source_visible_reviewed','evidence_ids':ids,'reviewer_keys':list(review['reviewers'])})
    panel=record.get('panel');body=record.get('body');link=record.get('selection')
    panel_sub=body_sub=None;panel_ev=body_ev=None
    if _src(panel,expected_sha256) and _review(panel) and isinstance(panel.get('printed_name'),str) and panel['printed_name'].strip():
        panel_sub=b.subject(sid,'overlay','selected-detail-panel',screen);graph['subjects']['panel']=panel_sub
        panel_ev=ev(panel,'outer_bbox','Independently reviewed selected detail panel and literal visible name; no canonical mapping.')
        b.claim(sid,panel_sub,'hud.text_raw','manual_label','known','visible_text',value=panel['printed_name'],reviewer='panel-source-consensus',evidence=[panel_ev],note='Literal printed selected detail panel name; no capture patch/canonical ID.')
        observation(panel_sub,'printed_panel_name',panel['printed_name'],[panel_ev],panel)
        stars=record.get('stars')
        if _src(stars,expected_sha256) and _review(stars) and _bounded_count(stars.get('visible_pip_count')):
            st=ev(stars,'bbox','Directly visible star-shaped panel pips, not combat upgrade particles or inferred unit rank.')
            observation(panel_sub,'visible_panel_star_pips',stars['visible_pip_count'],[st],stars)
        else:graph['unknowns'].append('panel_star_pips')
    else:graph['unknowns'].append('panel_printed_name')
    if _src(body,expected_sha256) and _review(body):
        body_sub=b.subject(sid,'unit_body','reviewed-visible-body',screen);graph['subjects']['body']=body_sub
        body_ev=ev(body,'bbox','Reviewed source-local body bounding box, root selected ROI; not proof of identity/ownership/placement.')
        b.claim(sid,body_sub,'geometry.body','manual_label','known','reviewed_geometry',value=list(body['bbox']),reviewer='body-source-consensus',evidence=[body_ev],note='Source-local reviewed geometry, not a canonical unit.')
        b.claim(sid,body_sub,'unit.identity','manual_label','unknown','unknown',reviewer='body-source-consensus',evidence=[body_ev],note='No canonical unit assignment; exact capture patch unverified.')
    else:graph['unknowns'].append('body_geometry')
    linked=False
    if panel_sub and body_sub and _src(link,expected_sha256) and _review(link) and link.get('direct_visible_selection') is True and link.get('evidence_kind')=='unambiguous_visible_selection' and link.get('competing_target_unresolved') is False:
        ring=ev(link,'selection_bbox','Independent source reviewers agree selection highlight directly linked to local body; shape-only model never sufficient.')
        # Reviewed association must actually reference overlapping local body/ring region.
        a=body['bbox'];r=link['selection_bbox'];overlap=max(0,min(a[2],r[2])-max(a[0],r[0]))*max(0,min(a[3],r[3])-max(a[1],r[1]))
        if overlap>0:
            graph['reviewed_associations'].append({'kind':'selected_detail_panel_for_body','from_subject_id':panel_sub,'to_subject_id':body_sub,'status':'reviewed_source_local_association','evidence_ids':[panel_ev,body_ev,ring],'reviewer_keys':list(link['reviewers'])});linked=True
    if not linked:graph['unknowns'].append('selected_body_association')
    groups={}
    for role,subject in (('panel',panel_sub),('body',body_sub)):
        g=record.get(role+'_items')
        if subject and _src(g,expected_sha256) and _review(g) and _bounded_count(g.get('visible_square_count')):
            sub=b.subject(sid,'other',role+'-visible-item-square-group',subject)
            evidence=ev(g,'bbox','Visible icon-square group; count only, names and per-icon assignment not inferred.')
            groups[role]=(sub,evidence,g);graph['subjects'][role+'_item_group']=sub
            observation(sub,'visible_item_square_count',g['visible_square_count'],[evidence],g)
            b.claim(sid,sub,'item.identity','manual_label','unknown','unknown',reviewer='item-square-source-consensus',evidence=[evidence],note='Item identities and inventory ownership not established.')
        else:graph['unknowns'].append(role+'_item_group')
    corr=record.get('icon_group_correspondence')
    if linked and len(groups)==2 and _src(corr,expected_sha256) and _review(corr) and corr.get('matching_visible_square_appearances') is True and corr.get('individual_pairs_verified') is False:
        ps,pe,pg=groups['panel'];bs,be,bg=groups['body']
        if pg['visible_square_count']==bg['visible_square_count'] and pg['visible_square_count']>0:
            graph['reviewed_associations'].append({'kind':'corresponding_visible_icon_groups','from_subject_id':ps,'to_subject_id':bs,'status':'reviewed_appearance_correspondence_only','evidence_ids':[pe,be],'reviewer_keys':list(corr['reviewers'])})
        else:graph['unknowns'].append('icon_group_correspondence')
    else:graph['unknowns'].append('icon_group_correspondence')
    atlas=b.finish();validate_graph(graph,atlas)
    return atlas,graph
def validate_graph(g,atlas):
    expected={'schema_version','still_id','source_sha256','frame_size','capture_patch','owner','timestamp','canonical_identity','subjects','visual_observations','reviewed_associations','unknowns'}
    if set(g)!=expected:raise ValueError('unexpected graph keys')
    if g.get('schema_version')!='tftleopard-selected-visual-evidence/1.0' or any(g.get(k) is not None for k in ('canonical_identity','capture_patch','owner','timestamp')):raise ValueError('inferred global fact prohibited')
    still=next((s for s in atlas['stills'] if s['id']==g['still_id']),None)
    if not still or [still['width'],still['height']]!=g['frame_size'] or next(s['sha256'] for s in atlas['sources'] if s['id']==still['source_id'])!=g['source_sha256']:raise ValueError('source identity mismatch')
    subjects={s['id']:s for s in atlas['subjects'] if s['still_id']==still['id']};evidence={e['id'] for e in atlas['evidence'] if e['still_id']==still['id']}
    if any(x not in subjects for x in g['subjects'].values()):raise ValueError('cross-source subject')
    observed={}
    for o in g['visual_observations']:
        if set(o)!={'subject_id','kind','value','review_status','evidence_ids','reviewer_keys'} or o['review_status']!='source_visible_reviewed':raise ValueError('unexpected observation fields')
        if o['subject_id'] not in subjects or not o['evidence_ids'] or any(e not in evidence for e in o['evidence_ids']) or len(set(o['reviewer_keys']))<2:raise ValueError('unbound observation')
        key=(o['subject_id'],o['kind'])
        if key in observed:raise ValueError('duplicate visual observation')
        observed[key]=o['value']
        if o['kind']=='printed_panel_name':
            if o['subject_id']!=g['subjects'].get('panel') or not isinstance(o['value'],str) or not o['value']:raise ValueError('invalid literal name')
        elif o['kind']=='visible_panel_star_pips':
            if o['subject_id']!=g['subjects'].get('panel') or not _bounded_count(o['value']):raise ValueError('invalid star pips')
        elif o['kind']=='visible_item_square_count':
            if o['subject_id'] not in (g['subjects'].get('panel_item_group'),g['subjects'].get('body_item_group')) or not _bounded_count(o['value']):raise ValueError('invalid icon count')
        else:raise ValueError('unknown visual observation')
    linked=False;corr=False
    for r in g['reviewed_associations']:
        if set(r)!={'kind','from_subject_id','to_subject_id','status','evidence_ids','reviewer_keys'}:raise ValueError('unexpected association fields')
        if any(r[k] not in subjects for k in ('from_subject_id','to_subject_id')) or not r['evidence_ids'] or any(e not in evidence for e in r['evidence_ids']) or len(set(r['reviewer_keys']))<2:raise ValueError('unbound association')
        if r['kind']=='selected_detail_panel_for_body':
            if linked or r['status']!='reviewed_source_local_association' or r['from_subject_id']!=g['subjects'].get('panel') or r['to_subject_id']!=g['subjects'].get('body'):raise ValueError('invalid selection edge')
            if (r['from_subject_id'],'printed_panel_name') not in observed or len(r['evidence_ids'])<3:raise ValueError('selection edge must retain literal and source body selection evidence')
            linked=True
        elif r['kind']=='corresponding_visible_icon_groups':
            if corr or not linked or r['status']!='reviewed_appearance_correspondence_only' or r['from_subject_id']!=g['subjects'].get('panel_item_group') or r['to_subject_id']!=g['subjects'].get('body_item_group'):raise ValueError('invalid item group edge')
            a=observed.get((r['from_subject_id'],'visible_item_square_count'));b=observed.get((r['to_subject_id'],'visible_item_square_count'))
            if a is None or a!=b or a<=0:raise ValueError('icon groups require equal reviewed positive square counts')
            corr=True
        else:raise ValueError('unsupported association kind')
    if any(c['status']=='known' and c['field'] in ('unit.identity','item.identity','item.holder_relation') for c in atlas['claims']):raise ValueError('no canonical identity or holder assignment')
    return True
