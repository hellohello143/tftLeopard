"""Opt-in target preparation, never contact inference. Uses existing two-review format."""
from pathlib import Path
import sys,math,hashlib,json
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'contact-evidence-adapter'))
from contact_evidence import review,reviewer,req,valid_sha,sha,box,contains,pinned,raster,document

def target(im,source_sha,selection,selection_sha,left,right):
    """Return normalized crop-space target and masks; no side effects.

    The caller must have frozen the selection independently before review.
    Digest proves the supplied document, not actual chronology or independence.
    im must be the exact source decoded by contact_evidence.raster.
    """
    dims=list(im.size)
    req(im.mode=='RGB' and valid_sha(source_sha),'exact RGB source digest required')
    raw=json.dumps(selection,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    req(sha(raw)==selection_sha,'selection freeze mismatch')
    req(type(selection) is dict and set(selection)==set('source_sha256 frame_size observation_id roi_xyxy_px roi_selection_basis'.split()),'minimal fixed crop selection required')
    req(selection['source_sha256']==source_sha and selection['frame_size']==dims
        and selection['roi_selection_basis'] in ('frozen_body_proposal','independent_manual_body_roi')
        and box(selection['roi_xyxy_px'],*dims),'invalid independent crop selection')
    a=review(left,im,source_sha);b=review(right,im,source_sha)
    roi=selection['roi_xyxy_px']
    req(reviewer(a['reviewer_id'])!=reviewer(b['reviewer_id']),'independent distinct review required')
    for r in (a,b):
        req(r['observation_id']==selection['observation_id'] and r['roi_xyxy_px']==roi,'contact review not on frozen crop')
    out={'contact_visibility':None,'visibility_mask':False,'contact_uv':None,
         'uncertainty_uv':None,'keypoint_mask':False,'reason':'unknown_or_unagreed_visibility'}
    if a['state']==b['state']=='occluded':
        out.update(contact_visibility=0,visibility_mask=True,reason='both_verified_occluded')
        return out
    if a['state']!='visible_floor_contact' or b['state']!='visible_floor_contact':
        return out
    if any(r['motion'] in ('dragged','airborne') for r in (a,b)):
        out.update(reason='conflicting_floor_contact_motion')
        return out
    out.update(contact_visibility=1,visibility_mask=True,reason='visible_but_point_disagreement')
    x,y=(float(z) for z in a['point_xy_px']);X,Y=(float(z) for z in b['point_xy_px'])
    d=math.hypot(x-X,y-Y)
    u=float(a['uncertainty_px']);v=float(b['uncertainty_px'])
    if d>u+v:return out
    mx,my=(x+X)/2,(y+Y)/2
    # The disk around the midpoint conservatively encloses both input disks.
    r=max(u,v)+d/2
    if not contains(roi,[mx,my],r):
        out.update(reason='combined_uncertainty_exceeds_crop')
        return out
    l,t,R,B=roi;w=R-l;h=B-t
    # pixel center at x=0 corresponds to normalized x=0.5/W.
    out.update(contact_uv=[(mx-l+.5)/w,(my-t+.5)/h],
               uncertainty_uv=[r/w,r/h],keypoint_mask=True,reason='agreed_visible_point')
    return out


def target_from_source(source,source_sha,selection,selection_sha,left_path,left_sha,right_path,right_sha):
    im=raster(pinned(source,source_sha))
    return target(im,source_sha,selection,selection_sha,document(left_path,left_sha),document(right_path,right_sha))
