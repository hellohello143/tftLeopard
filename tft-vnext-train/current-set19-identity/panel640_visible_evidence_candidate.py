"""640-native clipped/partial selected-panel candidate orchestration.

No automatic panel presence, trusted pip count/tier, body identity, item names,
equipment ownership or association. Every visibility gate is independent human
reviewed source-local context; unknown/partial never assumed absent/completed.
"""
from shop_source_evidence import roi,digest
from auto_shop_geometry import native_xyxy
from panel_star_pip_candidate import candidate_pips
from selected_panel_literal_candidate import SUPPORTED
from item_group_correspondence_candidate import rank_groups
from shop_evidence_cascade import normalize
VIS={'complete_visible','partial_or_hidden','unknown'}
def panel640_candidates(im,source_sha256,reviewed,locale,engine,competitors=(),competitor_set_complete_reviewed=False):
    if not digest(source_sha256):raise ValueError('source hash')
    out={'schema_version':'tftleopard-panel640-candidates/1.0','source_sha256':source_sha256,'native_size':list(im.size),'capture_patch':None,'owner':None,'body_association_verified':False,'canonical_identity':None,'unit_star_tier':None,'panel_literal':{'literal_text_candidate':None,'portrait_art_candidate':None,'corroborated_reference_candidate':None,'status':'unavailable'},'panel_pip_candidate':{'candidate_visible_pip_count':None,'verified_count':False,'status':'unavailable'},'equipment_display':{'reviewed_visible_icon_count':None,'complete_visible_group':False,'visible_regions':[],'item_identities':None,'inventory_state':None},'item_group_rank':{'spatial_candidate_id':None,'association_verified':False,'status':'unavailable'}}
    if im.size!=(640,360):return out|{'status':'unsupported_native_size'}
    if not isinstance(reviewed,dict) or reviewed.get('source_sha256')!=source_sha256 or reviewed.get('reviewed_visible_detail_panel') is not True:return out|{'status':'unreviewed_visible_panel'}
    for k in ('header_visibility','literal_name_visibility','portrait_visibility'):
        if reviewed.get(k,'unknown') not in VIS:raise ValueError('unknown visibility state')
    try:panel=roi(im,reviewed['panel_outer_xyxy'])
    except (ValueError,KeyError,TypeError):return out|{'status':'unsupported_or_clipped_panel_bbox'}
    pb=panel['bbox_xyxy_px'];nom=native_xyxy((1114,119,1280,550),640,360)
    profile=abs(pb[0]-nom[0])<=5 and abs(pb[1]-nom[1])<=7 and abs(pb[2]-nom[2])<=2
    if profile:
        namebox=native_xyxy((1122,231,1246,250),640,360)
        artbox=native_xyxy((1120,136,1280,230),640,360)
        # Do not score a cropped profile region if independently reviewed partial/hidden.
        if reviewed.get('literal_name_visibility')=='complete_visible' and reviewed.get('portrait_visibility')=='complete_visible':
            out['panel_literal']=engine.candidate(im,source_sha256,reviewed,locale)
        else:
            result=out['panel_literal']
            if reviewed.get('portrait_visibility')=='complete_visible':
                result['portrait_roi']=roi(im,artbox)
                result['portrait_art_candidate']=engine.matcher.predict(im.crop(artbox),engine.th)['canonical_id']
            if reviewed.get('literal_name_visibility')=='complete_visible' and isinstance(locale,str) and locale.replace('-','_') in SUPPORTED:
                result['name_roi']=roi(im,namebox)
                result['literal_text_candidate']=engine.ocr.read(im.crop(namebox)) or None
            result['status']='partial_profile_no_corroboration'
    else:out['panel_literal']['status']='unsupported_panel_profile'
    if reviewed.get('header_visibility')=='complete_visible':
        out['panel_pip_candidate']=candidate_pips(im,source_sha256,reviewed)
    else:out['panel_pip_candidate']['status']='header_partial_or_unknown'
    equip=reviewed.get('equipment_display')
    if isinstance(equip,dict):
        if equip.get('source_sha256')!=source_sha256:raise ValueError('cross-source equipment group')
        n=equip.get('reviewed_visible_icon_count');boxes=equip.get('icon_bboxes')
        if equip.get('visible_count_independently_reviewed') is True:
            if type(n) is not int or n<0 or n>4 or not isinstance(boxes,list) or len(boxes)!=n:raise ValueError('unbound visible icon count')
            regs=[roi(im,b) for b in boxes];out['equipment_display']['reviewed_visible_icon_count']=n
            out['equipment_display']['visible_regions']=regs
            # Literal count is visible icons only, not total equipped slots/owner.
            complete=equip.get('visibility')=='complete_visible_square_group' and equip.get('geometry_reviewed_or_proposed') is True and (n>0 or equip.get('explicit_zero_visible_squares_reviewed') is True)
            out['equipment_display']['complete_visible_group']=complete
            if complete and n>0:
                out['item_group_rank']=rank_groups(im,source_sha256,equip,competitors,competitor_set_complete_reviewed=competitor_set_complete_reviewed)
            else:out['item_group_rank']['status']='visible_group_partial_unknown_or_empty'
    return out|{'status':'source_local_candidates_only'}
