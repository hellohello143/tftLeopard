"""Exact source-local floor-contact review adapter; masks never establish contact."""
import argparse
import hashlib
import io
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import board_coordinates as mapper

PIN='9dc879d8680182d39cad1fb705fa1946983675597e7fe0338a5bf72e9c910732'
REVIEW='tftleopard-independent-contact-review/1'
MASK='tftleopard-visible-foreground-mask/1'
STATES=('visible_floor_contact','visible_mask_only','bbox_bottom_proxy','inferred','occluded','ambiguous','unavailable')
MOTIONS=('stationary','moving','dragged','airborne','unknown')
MAX_BYTES=64*1024*1024
MAX_PIXELS=16*1024*1024


def req(ok,msg):
    if not ok:raise ValueError(msg)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def valid_sha(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None


def read(path,bound=MAX_BYTES):
    with Path(path).open('rb') as f:raw=f.read(bound+1)
    req(0<len(raw)<=bound,'invalid artifact size')
    return raw


def pinned(path,expected):
    raw=read(path)
    req(valid_sha(expected) and sha(raw)==expected,'artifact digest mismatch')
    return raw


def document(path,digest):
    def pairs(rs):
        d={}
        for k,v in rs:
            req(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(v):raise ValueError('nonfinite JSON token')
    return json.loads(pinned(path,digest).decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)


def shape(d,keys):
    req(type(d) is dict and set(d)==set(keys.split()),'unexpected contact/mask fields')


def token(v):
    return type(v) is str and re.fullmatch('[A-Za-z0-9_.:/+-]{1,160}',v) is not None


def reviewer(v):
    req(type(v) is str and 0<len(v.strip())<=128,'reviewer identifier required')
    return ' '.join(unicodedata.normalize('NFKC',v).casefold().split())


def real(v):return type(v) in (int,float) and math.isfinite(v)


def box(b,w,h):
    return type(b) is list and len(b)==4 and all(type(i) is int for i in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h


def contains(b,p,r=0):
    return b[0]<=p[0]-r and p[0]+r<b[2] and b[1]<=p[1]-r and p[1]+r<b[3]


def raster(raw):
    with Image.open(io.BytesIO(raw)) as im:
        req(im.format in ('PNG','JPEG') and im.width*im.height<=MAX_PIXELS and getattr(im,'n_frames',1)==1 and im.getexif().get(274,1)==1,
            'static unrotated native PNG/JPEG required')
        return im.convert('RGB')


def crop_sha(im,roi):return sha(im.crop(roi).tobytes())


def review(doc,im,h):
    shape(doc,'schema scope source_sha256 native_rgb_sha256 frame_size observation_id reviewer_id roi_xyxy_px roi_rgb_sha256 state motion point_xy_px uncertainty_px bbox_xyxy_px direct_visible_floor_contact_verified independent_from_other_review')
    dims=list(im.size)
    req(doc['schema']==REVIEW and doc['scope']=='independent_local_visual_contact_review' and doc['source_sha256']==h
        and doc['native_rgb_sha256']==sha(im.tobytes()) and doc['frame_size']==dims and all(type(x) is int for x in doc['frame_size']),
        'review does not bind exact raster')
    req(token(doc['observation_id']) and reviewer(doc['reviewer_id']) and doc['independent_from_other_review'] is True,'independent review attestation required')
    roi=doc['roi_xyxy_px'];req(box(roi,*dims) and crop_sha(im,roi)==doc['roi_rgb_sha256'],'review ROI hash mismatch')
    state=doc['state'];motion=doc['motion']
    req(state in STATES and motion in MOTIONS and type(doc['direct_visible_floor_contact_verified']) is bool,'invalid review state')
    p=doc['point_xy_px'];u=doc['uncertainty_px'];b=doc['bbox_xyxy_px']
    if b is not None:
        req(box(b,*dims) and roi[0]<=b[0] and roi[1]<=b[1] and b[2]<=roi[2] and b[3]<=roi[3],'bbox outside source ROI')
    if state=='visible_floor_contact':
        req(doc['direct_visible_floor_contact_verified'] is True and type(p) is list and len(p)==2 and all(real(x) for x in p)
            and real(u) and 0<u<=max(dims) and contains(roi,p,u),'visible contact requires directly reviewed point with bounded uncertainty inside ROI')
    elif state=='bbox_bottom_proxy':
        req(doc['direct_visible_floor_contact_verified'] is False and b is not None and p is None and u is None,'proxy may carry box only, not observed contact')
    else:
        req(doc['direct_visible_floor_contact_verified'] is False and p is None and u is None,'unavailable/inferred/mask contact must not carry an observed point')
    return doc


def mask_summary(descriptor,mask_path,im,h,roi,observation_id):
    shape(descriptor,'schema scope source_sha256 native_rgb_sha256 observation_id roi_xyxy_px roi_rgb_sha256 mask_sha256 method_evidence_sha256 reviewer_id')
    req(descriptor['schema']==MASK and descriptor['source_sha256']==h and descriptor['native_rgb_sha256']==sha(im.tobytes())
        and descriptor['observation_id']==observation_id and descriptor['roi_xyxy_px']==roi and all(type(x) is int for x in descriptor['roi_xyxy_px'])
        and descriptor['roi_rgb_sha256']==crop_sha(im,roi),'mask not bound to exact reviewed source ROI')
    scope=descriptor['scope']
    req(scope in ('manual_visible_foreground_only','machine_foreground_proposal_only') and valid_sha(descriptor['method_evidence_sha256']),'unknown mask evidence method')
    req((scope=='manual_visible_foreground_only' and reviewer(descriptor['reviewer_id']))
        or (scope=='machine_foreground_proposal_only' and descriptor['reviewer_id'] is None),'invalid manual/machine mask attribution')
    raw=pinned(mask_path,descriptor['mask_sha256'])
    with Image.open(io.BytesIO(raw)) as mask:
        req(mask.format=='PNG' and mask.mode=='L' and getattr(mask,'n_frames',1)==1 and mask.getexif().get(274,1)==1
            and mask.size==(roi[2]-roi[0],roi[3]-roi[1]),'mask must be native ROI-aligned single-frame grayscale PNG')
        values=mask.histogram()
        req(sum(values[1:255])==0,'mask must contain literal binary values 0 and 255, not heatmap')
        return {'scope':scope,'mask_sha256':descriptor['mask_sha256'],'mask_native_bytes_sha256':sha(mask.tobytes()),
                'visible_foreground_mask_pixel_count':values[255],'roi_pixel_count':mask.width*mask.height,
                'mask_has_no_contact_identity_or_body_authority':True}


def audit(source,source_sha,profile,profile_sha,left,left_sha,right,right_sha,adjudicator,scope,rights_evidence_sha,
          mask=None,mask_descriptor=None,mask_descriptor_sha=None):
    req(sha(Path(mapper.__file__).read_bytes())==PIN,'board mapper dependency changed')
    req(scope in ('generated_software_fixture','authorized_local_postgame_diagnostic') and valid_sha(rights_evidence_sha),'caller-attested local scope/rights commitment required')
    im=raster(pinned(source,source_sha));dims=list(im.size)
    p=document(profile,profile_sha)
    req(type(p) is dict and p.get('source_sha256')==source_sha and p.get('frame_size')==dims,'profile belongs to different source')
    a=review(document(left,left_sha),im,source_sha);b=review(document(right,right_sha),im,source_sha)
    req(len({reviewer(a['reviewer_id']),reviewer(b['reviewer_id']),reviewer(adjudicator)})==3,'two independent reviewers and distinct adjudicator required')
    req(a['observation_id']==b['observation_id'] and a['roi_xyxy_px']==b['roi_xyxy_px'],'review subject/ROI disagreement')
    roi=a['roi_xyxy_px']
    req(all(x is None for x in (mask,mask_descriptor,mask_descriptor_sha)) or all(x is not None for x in (mask,mask_descriptor,mask_descriptor_sha)),'mask and exact descriptor must be supplied together')
    ms=mask_summary(document(mask_descriptor,mask_descriptor_sha),mask,im,source_sha,roi,a['observation_id']) if mask is not None else None
    proxies=[]
    for r in (a,b):
        if r['state']=='bbox_bottom_proxy':
            q=r['bbox_xyxy_px'];proxies.append([(q[0]+q[2])/2,max(q[1],q[3]-1)])
        else:proxies.append(None)
    out={'schema':'tftleopard-contact-evidence-candidate/1','scope':scope,'source_sha256':source_sha,'native_rgb_sha256':sha(im.tobytes()),
         'profile_sha256':profile_sha,'review_sha256':[left_sha,right_sha],'roi_rgb_sha256':a['roi_rgb_sha256'],
         'rights_evidence_sha256':rights_evidence_sha,'observation_id':a['observation_id'],'review_states':[a['state'],b['state']],
         'reviewed_motions':[a['motion'],b['motion']],'mask_evidence':ms,'mask_descriptor_sha256':mask_descriptor_sha,
         'bbox_bottom_proxy_only_not_mapped':proxies,'candidate_screen_slot':None,'selected_reviewed_point_with_joint_uncertainty':None,
         'status':'withheld','reason':None,'occupancy':None,'confirmed_occupancy':False,'body_identity_or_owner_inferred':False,
         'deployment_rc':None,'bench_owner_slot':None,'empty':None,'match_id':None,'timestamp':None,
         'independence_floor_contact_and_rights_truth_caller_attested':True}
    if a['state']!='visible_floor_contact' or b['state']!='visible_floor_contact':
        out['reason']='no_two_direct_visible_floor_contact_reviews';return out
    if a['motion']!='stationary' or b['motion']!='stationary':
        out['reason']='not_independently_reviewed_stationary';return out
    if p.get('phase')!='planning' or p.get('view') not in ('own','scouted'):
        out['reason']='unsupported_or_unknown_planning_view';return out
    pa,pb=a['point_xy_px'],b['point_xy_px'];ua,ub=a['uncertainty_px'],b['uncertainty_px']
    dst=math.hypot(pa[0]-pb[0],pa[1]-pb[1])
    if dst>ua+ub:
        out['reason']='disjoint_reviewed_contact_uncertainty';return out
    radius=max(ua,dst+ub)
    if not contains(roi,pa,radius):
        out['reason']='combined_uncertainty_crosses_review_roi';return out
    out['selected_reviewed_point_with_joint_uncertainty']={'point_xy_px':pa,'uncertainty_px':radius,'selection':'original_left_point_union_enclosing_disk'}
    obs={'source_sha256':source_sha,'frame_size':dims,'observation_id':a['observation_id'],'point_xy_px':pa,'uncertainty_px':radius,
         'anchor_kind':'reviewed_contact','contact_visible':'yes','motion_state':'stationary','region_hint':'unknown',
         'actor_kind':'unknown','actor_is_viewed_owner_unit':None}
    m=mapper.map_frame(p,source_sha,dims,[obs]);r=m['positions'][0]
    if m['calibration_status']!='accepted' or r['status']!='reviewed_point_mapped_under_calibration' or r['cell'] is None or len(r['candidates'])!=1:
        out['reason']='calibration_or_contact_slot_not_unique';return out
    req(r['deployment_rc'] is None and r['bench_owner_slot'] is None,'mapper unexpectedly inferred owner deployment')
    c=r['cell'];out['candidate_screen_slot']=dict(region=c['region'],**({'screen_row':c['screen_row'],'screen_col':c['screen_col']} if c['region']=='board' else {'screen_slot':c['screen_slot']}))
    out['status']='candidate_only';out['reason']='two_direct_stationary_contact_reviews_one_supported_screen_slot'
    return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('source','profile','left','right'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('source-sha','profile-sha','left-sha','right-sha','adjudicator','scope','rights-evidence-sha'):p.add_argument('--'+k,required=True)
    for k in ('mask','mask-descriptor'):p.add_argument('--'+k,type=Path)
    p.add_argument('--mask-descriptor-sha')
    print(json.dumps(audit(**vars(p.parse_args())),indent=2))
