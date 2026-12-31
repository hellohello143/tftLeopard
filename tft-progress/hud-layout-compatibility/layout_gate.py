"""Fail-closed explicit layout compatibility contract, not automatic era detection."""
from __future__ import annotations
import hashlib,json,math,re
SCHEMA='leopard-hud-layout-compatibility/1'
SIGNATURE_FIELDS=('set_id','marketing_patch','client_build','platform','channel','queue','locale_layout_profile','hud_scale_profile','layout_revision','native_viewport')
MODELS=('entrypoint_sha256','code_manifest_sha256','profile_manifest_sha256')
REVIEW_SCOPES={'authorized_reviewed_recording':'authorized_local_reviewed_recording','generated_fixture_only':'generated_fixture'}
CORE=('phase.round_raw','lobby.level','economy.gold')
UNKNOWN={'unknown','unverified','unresolved','unspecified','n/a','null','none','mixed','?','*'}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())
def valid_sha(v):return isinstance(v,str) and bool(re.fullmatch('[0-9a-f]{64}',v))
def known(v):return isinstance(v,str) and bool(v.strip()) and v.strip()==v and v.casefold() not in UNKNOWN and '*' not in v
def dimensions(x):return type(x) is list and len(x)==2 and all(type(v) is int and v>0 for v in x)
def signature_valid(s):
    require(type(s) is dict and set(s)==set(SIGNATURE_FIELDS),'exact signature fields required')
    for k in SIGNATURE_FIELDS[:-1]:require(known(s[k]),f'unknown signature {k}')
    require(dimensions(s['native_viewport']),'native viewport missing')
def bindings(m):
    require(type(m) is dict and set(m)==set(MODELS) and all(valid_sha(m[k]) for k in MODELS),'exact model provenance required')
def rect(v,w,h):return type(v) is list and len(v)==4 and all(type(x) is int for x in v) and 0<=v[0]<v[2]<=w and 0<=v[1]<v[3]<=h
def anchor_contract_valid(a,viewport):
    require(type(a) is list and len(a)>=2,'at least two stable anchor features required')
    names=set();families=set();w,h=viewport
    for r in a:
        require(known(r.get('anchor_id')) and known(r.get('feature_family')) and r['anchor_id'] not in names,'duplicate/unknown visual anchor')
        names.add(r['anchor_id']);families.add(r['feature_family']);e=r.get('envelope');require(rect(e,w,h),'invalid native anchor envelope')
        for k,limit in [('width_range',w),('height_range',h)]:
            z=r.get(k);require(type(z) is list and len(z)==2 and all(type(v) is int for v in z) and 0<z[0]<=z[1]<=limit,'invalid anchor size envelope')
    require(len(families)>=2,'distinct non-text structural families required')
def registry_valid(r):
    require(type(r) is dict and r.get('schema')==SCHEMA and r.get('scope') in REVIEW_SCOPES,'unsupported registry scope')
    bindings(r.get('model_binding'))
    require(r.get('independent_compatibility_registry_reviewed') is True and valid_sha(r.get('registry_review_sha256')),'registry review evidence required')
    q=r.get('entries');require(isinstance(q,list),'missing registry entries')
    seen=set();profile_contracts={}
    for row in q:
        require(row.get('source_kind')==REVIEW_SCOPES[r['scope']],'registry fixture/recording scope mismatch')
        s=row.get('signature');signature_valid(s);h=digest(s);require(h not in seen,'duplicate compatibility signature');seen.add(h)
        require(known(row.get('profile_id')) and valid_sha(row.get('compatibility_review_sha256')) and row.get('compatibility_independently_reviewed') is True,'unreviewed compatibility profile')
        anchor_contract_valid(row.get('anchors'),s['native_viewport'])
        identity=row['profile_id'];contract=(s['native_viewport'],row['anchors'])
        require(identity not in profile_contracts or profile_contracts[identity]==contract,'inconsistent visual anchor contract for same profile')
        profile_contracts[identity]=contract
    return {digest(row['signature']):row for row in q}
def rgb_hash(im):
    if im.mode!='RGB':raise ValueError('source RGB mode required')
    w,h=im.size
    return sha(f'RGB:{w}x{h}\0'.encode()+im.tobytes())
def compatible(im,receipt,expected_receipt_sha256,registry,expected_registry_sha256,current_model_binding):
    """Pure metadata compatibility result; does not inspect HUD content."""
    try:
        bindings(current_model_binding)
        require(valid_sha(expected_registry_sha256) and digest(registry)==expected_registry_sha256,'registry_pin_mismatch')
        table=registry_valid(registry)
        require(registry['model_binding']==current_model_binding,'registry_model_mismatch')
        require(type(receipt) is dict and valid_sha(expected_receipt_sha256) and digest(receipt)==expected_receipt_sha256,'source_receipt_pin_missing_or_mismatch')
        require(receipt.get('schema')==SCHEMA and receipt.get('scope')==registry['scope'],'source_scope_mismatch')
        require(receipt.get('source_kind')==REVIEW_SCOPES[registry['scope']],'source_kind_mismatch')
        require(receipt.get('model_binding')==current_model_binding,'receipt_model_mismatch')
        require(receipt.get('source_use_authorized') is True and receipt.get('build_independently_verified') is True and receipt.get('layout_independently_verified') is True,'missing_independent_layout_or_build_review')
        require(known(receipt.get('reviewer_id')),'missing source reviewer')
        for k in ('build_evidence_sha256','layout_evidence_sha256','authorization_evidence_sha256','asset_sha256','frame_sha256','decoded_rgb_sha256'):
            require(valid_sha(receipt.get(k)),f'missing {k}')
        pts=receipt.get('pts');tb=receipt.get('time_base')
        require(type(pts) is int and isinstance(tb,list) and len(tb)==2 and all(type(x) is int and x>0 for x in tb),'missing source timestamp')
        sig=receipt.get('signature');signature_valid(sig)
        require(im.mode=='RGB' and list(im.size)==sig['native_viewport'],'source_shape_mismatch')
        require(rgb_hash(im)==receipt['decoded_rgb_sha256'],'decoded_source_mismatch')
        key=digest(sig)
        if key not in table:return {'eligible':False,'status':'unsupported_layout','reason':'no_independently_reviewed_exact_compatible_signature'}
        p=table[key]
        return {'eligible':True,'status':'compatible_layout_research_candidate','reason':'reviewed_signature_matches_exact_profile','profile_id':p['profile_id']}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        # No exception paths silently allow inference.
        return {'eligible':False,'status':'unverified_layout','reason':str(exc)}
def visual_compatible(im,visual,expected_visual_sha256,registry,expected_registry_sha256,current_model_binding,source_reviewer_id=None):
    """Check independently reviewed geometry evidence, not numeric OCR."""
    try:
        bindings(current_model_binding)
        require(valid_sha(expected_registry_sha256) and digest(registry)==expected_registry_sha256,'registry_pin_mismatch')
        table=registry_valid(registry)
        require(registry['model_binding']==current_model_binding,'registry_model_mismatch')
        require(type(visual) is dict and valid_sha(expected_visual_sha256) and digest(visual)==expected_visual_sha256,'visual_receipt_pin_missing_or_mismatch')
        require(visual.get('schema')==SCHEMA and visual.get('scope')==registry['scope'] and visual.get('model_binding')==current_model_binding,'visual_scope_or_model_mismatch')
        require(known(visual.get('reviewer_id')) and visual.get('reviewer_id')!=source_reviewer_id,'distinct independent structural reviewer required')
        require(visual.get('structural_geometry_independently_reviewed') is True and visual.get('target_numeric_ocr_used') is False and valid_sha(visual.get('anchor_evidence_sha256')),'independent non-OCR visual evidence missing')
        require(im.mode=='RGB' and list(im.size)==visual.get('native_viewport') and rgb_hash(im)==visual.get('decoded_rgb_sha256'),'visual_source_binding_mismatch')
        require(valid_sha(visual.get('asset_sha256')) and valid_sha(visual.get('frame_sha256')) and type(visual.get('pts')) is int and isinstance(visual.get('time_base'),list) and len(visual['time_base'])==2 and all(type(x) is int and x>0 for x in visual['time_base']),'visual_frame_provenance_missing')
        obs=visual.get('observations');require(type(obs) is list,'missing structural observations')
        by={};allowed={'visible','occluded','absent','unknown','contradictory'}
        for o in obs:
            k=o.get('anchor_id');status=o.get('status');b=o.get('bbox')
            require(known(k) and k not in by and status in allowed,'ambiguous/invalid visual anchor')
            require(rect(b,*im.size) if status=='visible' else b is None,'bad visual observation geometry')
            by[k]=o
        profiles={p['profile_id']:p for p in table.values() if p['signature']['native_viewport']==list(im.size)}
        good=[];missing=[];wrong=[]
        for identity,p in profiles.items():
            states=[]
            for a in p['anchors']:
                o=by.get(a['anchor_id'])
                if o is None or o['status'] in ('occluded','unknown'):states.append('missing');continue
                if o['status'] in ('absent','contradictory'):states.append('contradiction');continue
                b=o['bbox'];e=a['envelope'];w=b[2]-b[0];h=b[3]-b[1]
                fits=e[0]<=b[0] and e[1]<=b[1] and e[2]>=b[2] and e[3]>=b[3] and a['width_range'][0]<=w<=a['width_range'][1] and a['height_range'][0]<=h<=a['height_range'][1]
                states.append('good' if fits else 'contradiction')
            if 'contradiction' in states:wrong.append(identity)
            elif 'missing' in states:missing.append(identity)
            else:good.append(identity)
        if len(good)==1 and not missing:return {'eligible':True,'status':'visual_profile_compatible_research_candidate','reason':'reviewed_non_ocr_structural_anchors_match','profile_id':good[0]}
        if len(good)>1 or (good and missing):return {'eligible':False,'status':'unverified_layout','reason':'multiple_or_unresolved_visual_profile_matches'}
        if missing:return {'eligible':False,'status':'unverified_layout','reason':'required_visual_anchors_missing_or_occluded'}
        return {'eligible':False,'status':'unsupported_layout','reason':'structural_geometry_contradiction_or_no_profile'}
    except (ValueError,TypeError,KeyError,AttributeError) as exc:
        return {'eligible':False,'status':'unverified_layout','reason':str(exc)}
def both_compatible(im,receipt,expected_receipt_sha256,visual,expected_visual_sha256,registry,expected_registry_sha256,current_model_binding):
    meta=compatible(im,receipt,expected_receipt_sha256,registry,expected_registry_sha256,current_model_binding)
    review_id=receipt.get('reviewer_id') if isinstance(receipt,dict) else None
    vis=visual_compatible(im,visual,expected_visual_sha256,registry,expected_registry_sha256,current_model_binding,review_id)
    if not meta['eligible']:return meta|{'metadata':meta,'visual':vis}
    if not vis['eligible']:return vis|{'metadata':meta,'visual':vis}
    if any(visual.get(k)!=receipt.get(k) for k in ('asset_sha256','frame_sha256','pts','time_base','decoded_rgb_sha256')):return {'eligible':False,'status':'unverified_layout','reason':'source_visual_frame_provenance_mismatch','metadata':meta,'visual':vis}
    if meta['profile_id']!=vis['profile_id']:return {'eligible':False,'status':'unsupported_layout','reason':'metadata_visual_profile_contradiction','metadata':meta,'visual':vis}
    return {'eligible':True,'status':'compatible_layout_research_candidate','reason':'independent_metadata_and_visual_profile_match','profile_id':meta['profile_id'],'metadata':meta,'visual':vis}
def predict(im,receipt,expected_receipt_sha256,visual,expected_visual_sha256,registry,expected_registry_sha256,current_model_binding,predictor):
    gate=both_compatible(im,receipt,expected_receipt_sha256,visual,expected_visual_sha256,registry,expected_registry_sha256,current_model_binding)
    if not gate['eligible']:
        return {'status':gate['status'],'layout_gate':gate,'fields':{f:{'value':None,'roi':None,'attempts':[],'accepted_game_state':None,'reason':gate['reason']} for f in CORE},'game_state':None,'predictor_invoked':False}
    # Metadata+structural compatibility cannot establish visible fields or state.
    return {'status':'compatible_layout_research_candidate','layout_gate':gate,'frozen_prediction':predictor(im),'predictor_invoked':True,'game_state':None}
