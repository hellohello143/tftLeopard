"""Explicit source-claimed recent-layout diagnostic route, never production."""
from datetime import date
from layout_gate import (require,known,sha,digest,valid_sha,bindings,dimensions,rect,rgb_hash,
                         anchor_contract_valid,CORE)
SCHEMA='leopard-hud-layout-diagnostic/1'
def day(s):
    require(isinstance(s,str) and len(s)==10,'invalid source publication date')
    d=date.fromisoformat(s);require(str(d)==s,'noncanonical source date');return d
def gate(im,receipt,expected_receipt_sha,visual,expected_visual_sha,registry,expected_registry_sha,model):
    # This route uses source-reported set/publication date as a bounded
    # research scope hint, never a verified capture date or client build.
    try:
        bindings(model);require(valid_sha(expected_registry_sha) and digest(registry)==expected_registry_sha,'diagnostic_registry_pin_mismatch')
        require(registry.get('schema')==SCHEMA and registry.get('scope')=='source_claim_diagnostic_only' and registry.get('model_binding')==model,'diagnostic_registry_scope_model_mismatch')
        require(registry.get('independently_reviewed_diagnostic_registry') is True and valid_sha(registry.get('registry_review_sha256')),'missing diagnostic registry review')
        require(registry.get('source_kind') in ('authorized_local_diagnostic_recording','authorized_local_diagnostic_static_preview','generated_diagnostic_fixture'),'invalid registry source kind')
        rows=registry.get('entries');require(isinstance(rows,list),'invalid diagnostic entries');seen=set()
        for p in rows:
            require(known(p.get('profile_id')) and p['profile_id'] not in seen and known(p.get('claimed_set_id')) and known(p.get('layout_revision')) and dimensions(p.get('reviewed_decoded_viewport')),'invalid diagnostic profile')
            seen.add(p['profile_id']);require(day(p['published_from'])<=day(p['published_to']),'invalid publication bounds')
            require(p.get('diagnostic_profile_independently_reviewed') is True and valid_sha(p.get('layout_review_sha256')),'unreviewed diagnostic layout profile')
            anchor_contract_valid(p.get('anchors'),p['reviewed_decoded_viewport'])
        for doc,h in ((receipt,expected_receipt_sha),(visual,expected_visual_sha)):
            require(isinstance(doc,dict) and valid_sha(h) and digest(doc)==h,'diagnostic_receipt_pin_mismatch')
            require(doc.get('schema')==SCHEMA and doc.get('scope')=='source_claim_diagnostic_only' and doc.get('model_binding')==model,'diagnostic_receipt_scope_model_mismatch')
            require(known(doc.get('reviewer_id')),'missing reviewer')
            require(valid_sha(doc.get('asset_sha256')) and valid_sha(doc.get('frame_sha256')) and type(doc.get('pts')) is int and isinstance(doc.get('time_base'),list) and len(doc['time_base'])==2 and all(type(x) is int and x>0 for x in doc['time_base']),'missing exact frame provenance')
            require(im.mode=='RGB' and list(im.size)==doc.get('reviewed_decoded_viewport') and rgb_hash(im)==doc.get('decoded_rgb_sha256'),'diagnostic_source_binding_mismatch')
        require(receipt['reviewer_id']!=visual['reviewer_id'],'independent visual reviewer required')
        require(all(receipt[k]==visual[k] for k in ('asset_sha256','frame_sha256','pts','time_base','decoded_rgb_sha256')),'diagnostic visual/source frame mismatch')
        require(receipt.get('source_kind')==registry['source_kind'],'diagnostic source kind/fixture registry mismatch')
        require(receipt.get('source_use_authorized') is True and valid_sha(receipt.get('authorization_evidence_sha256')),'missing diagnostic rights')
        require(receipt.get('source_version_evidence_type')=='source_claim_title_and_publication_date' and valid_sha(receipt.get('source_claim_evidence_sha256')) and known(receipt.get('claimed_set_id')),'missing explicit source claim')
        require(visual.get('structural_geometry_independently_reviewed') is True and visual.get('target_numeric_ocr_used') is False and valid_sha(visual.get('anchor_evidence_sha256')),'missing independently reviewed non-OCR anchors')
        published=day(receipt['source_published_date'])
        candidates=[p for p in rows if p['claimed_set_id']==receipt['claimed_set_id'] and day(p['published_from'])<=published<=day(p['published_to']) and p['reviewed_decoded_viewport']==list(im.size)]
        if not candidates:return {'eligible':False,'status':'unsupported_diagnostic_layout','reason':'source_claim_or_publication_outside_predeclared_diagnostic_scope','qualification_allowed':False}
        by={}
        for o in visual.get('observations',[]):
            k=o.get('anchor_id');status=o.get('status');b=o.get('bbox')
            require(known(k) and k not in by and status in ('visible','occluded','absent','unknown','contradictory'),'invalid/duplicate anchor')
            require(rect(b,*im.size) if status=='visible' else b is None,'invalid anchor rectangle')
            by[k]=o
        good=[];missing=[]
        for p in candidates:
            states=[]
            for a in p['anchors']:
                o=by.get(a['anchor_id'])
                if o is None or o['status'] in ('occluded','unknown'):states.append('missing');continue
                if o['status'] in ('absent','contradictory'):states.append('wrong');continue
                b=o['bbox'];e=a['envelope'];w=b[2]-b[0];h=b[3]-b[1]
                ok=e[0]<=b[0] and e[1]<=b[1] and e[2]>=b[2] and e[3]>=b[3] and a['width_range'][0]<=w<=a['width_range'][1] and a['height_range'][0]<=h<=a['height_range'][1]
                states.append('good' if ok else 'wrong')
            if 'wrong' in states:continue
            if 'missing' in states:missing.append(p['profile_id'])
            else:good.append(p['profile_id'])
        if len(good)==1 and not missing:return {'eligible':True,'status':'diagnostic_layout_candidate_only','reason':'source_claim_in_scope_and_reviewed_non_ocr_structure_matches','profile_id':good[0],'qualification_allowed':False,'capture_build_verified':False}
        return {'eligible':False,'status':'unverified_diagnostic_layout' if missing or len(good)>1 else 'unsupported_diagnostic_layout','reason':'missing_ambiguous_or_conflicting_visual_geometry','qualification_allowed':False}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return {'eligible':False,'status':'unverified_diagnostic_layout','reason':str(exc),'qualification_allowed':False}
def predict(im,receipt,expected_receipt_sha,visual,expected_visual_sha,registry,expected_registry_sha,model,predictor):
    result=gate(im,receipt,expected_receipt_sha,visual,expected_visual_sha,registry,expected_registry_sha,model)
    if not result['eligible']:
        return {'status':result['status'],'layout_gate':result,'fields':{f:{'value':None,'attempts':[],'accepted_game_state':None,'reason':result['reason']} for f in CORE},'game_state':None,'predictor_invoked':False,'qualification_allowed':False}
    return {'status':'diagnostic_layout_candidate_only','layout_gate':result,'frozen_prediction':predictor(im),'predictor_invoked':True,'game_state':None,'qualification_allowed':False}
