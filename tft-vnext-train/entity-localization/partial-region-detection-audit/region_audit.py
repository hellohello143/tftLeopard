"""Offline one-class body geometry audit: partial truth never supplies negatives."""
import argparse
import io
import json
import math
import re
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'body-review-receipts'))
import review_receipts as rr

SEAL='tftleopard-partial-body-evaluation-freeze/1'
TRACE='tftleopard-frozen-body-proposals/1'
CLASS='visible_body_region'
MAX_PROPOSALS=256
MAX_REFS=128
PINS={rr.__file__:'7b180ffff0a632f69aa571d107661670455cacdf1bc6811f721b4222b3c53865',rr.contract.__file__:'7441aabe6c7dbccaaee445850321588247e13e340f5315af07a520e33c579d8f'}


def req(ok,msg):
    if not ok:raise ValueError(msg)


def sha(x):
    return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None


def same(x,y):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(y,sort_keys=True,separators=(',',':'),allow_nan=False)


def shape(o,k):
    req(type(o) is dict and set(o)==set(k.split()),'unexpected fields')


def read_pin(p,h):
    doc,d=rr.read(p);req(sha(h) and d==h,'pinned artifact SHA mismatch')
    return doc


def area(b):return (b[2]-b[0])*(b[3]-b[1])


def intersection(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))


def at_least_half(a,b):
    i=intersection(a,b)
    # exact native integer geometry, no floating comparison near the threshold
    return 3*i>=area(a)+area(b)


def contains(a,b):
    return a[0]<=b[0]<b[2]<=a[2] and a[1]<=b[1]<b[3]<=a[3]


def consensus(a,b):
    for k in ('coverage','review_region','scene','verified_empty_actor_region'):
        req(same(a[k],b[k]),'independent review disagreement: '+k)
    def masks(g):
        return sorted((tuple(z['bbox_xyxy_px']),z['reason']) for z in g['ignore_regions'])
    req(masks(a)==masks(b),'independent ignore region/reason disagreement')
    aa,bb=a['bodies'],b['bodies']
    req(len(aa)==len(bb)<=MAX_REFS,'reviewed body count mismatch or bound')
    req(len(a['ignore_regions'])<=MAX_REFS,'ignore region bound')
    opts=[[j for j,y in enumerate(bb) if at_least_half(x['bbox_xyxy_px'],y['bbox_xyxy_px'])] for x in aa]
    inv=[[i for i,js in enumerate(opts) if j in js] for j in range(len(bb))]
    req(all(len(x)==1 for x in opts+inv),'ambiguous or unmatched independent body geometry')
    for i,js in enumerate(opts):
        y=bb[js[0]]
        req(all(aa[i][k]==y[k] for k in ('kind','visibility','zone_hint')),'review body category/visibility/zone disagreement')
    # One explicitly verified empty reviewed region may contain ignore areas;
    # it says nothing about masked or outside areas. Entirely masked region
    # has no provably negative support, and will produce zero scored negatives.
    return [[i,js[0]] for i,js in enumerate(opts)]


def freeze(intake,source_root,left,right,adjudicator,model_manifest_sha256,threshold_milli,
           rights_evidence_sha256,scope):
    for f,h in PINS.items():req(rr.sha(Path(f).read_bytes())==h,'pinned review dependency changed')
    req(type(threshold_milli) is int and 0<=threshold_milli<=1000,'predeclare score threshold in milliunits')
    req(sha(model_manifest_sha256) and sha(rights_evidence_sha256),'model/rights commitment required')
    req(scope in ('generated_software_fixture','authorized_local_postgame_diagnostic'),'explicit diagnostic scope required')
    d,dh=rr.read(intake)
    a,ah=rr.reread(d,dh,source_root,left);b,bh=rr.reread(d,dh,source_root,right)
    req(len({rr.key(a['reviewer']),rr.key(b['reviewer']),rr.key(adjudicator)})==3,'distinct reviewers and adjudicator required')
    req(a['source_id']==b['source_id'] and a['source_sha256']==b['source_sha256'] and a['frame_size']==b['frame_size'],'inconsistent review source')
    geom=a['review'];pairs=consensus(geom,b['review'])
    row=rr.source(d,a['source_id'])
    raw,im,h=rr.contract.source_image(rr.contract.file_under(source_root,row['file']),a['source_sha256'])
    with Image.open(io.BytesIO(raw)) as i:
        req(i.format in ('PNG','JPEG') and getattr(i,'n_frames',1)==1 and i.getexif().get(274,1)==1,'static unrotated PNG/JPEG source required')
    req(h==a['source_sha256'] and list(im.size)==a['frame_size'],'raster mismatch')
    roi=geom['review_region']
    body_hashes=[rr.sha(im.crop(z['bbox_xyxy_px']).tobytes()) for z in geom['bodies']]
    mask_hashes=[rr.sha(im.crop(z['bbox_xyxy_px']).tobytes()) for z in geom['ignore_regions']]
    return {'schema':SEAL,'scope':scope,'source_sha256':h,'native_rgb_sha256':rr.sha(im.tobytes()),'frame_size':a['frame_size'],
            'intake_sha256':dh,'review_sha256':[ah,bh],'adjudicator':adjudicator,
            'review_region_rgb_sha256':rr.sha(im.crop(roi).tobytes()),'reference_crop_rgb_sha256':body_hashes,
            'ignored_crop_rgb_sha256':mask_hashes,'selected_geometry':'left_review_exact_native_integer_geometry',
            'paired_indices':pairs,'geometry':geom,'class':CLASS,'score_threshold_milli':threshold_milli,'iou_threshold':'1/2',
            'model_manifest_sha256':model_manifest_sha256,'caller_attested_rights_evidence_sha256':rights_evidence_sha256,
            'caller_attested_pre_prediction_independent_review_and_adjudication':True,
            'training_or_qualification_authorized':False}


def region_class(box,region,masks,exhaustive):
    if not intersection(box,region):return 'outside_review_region'
    if not contains(region,box):return 'crosses_review_border'
    if any(intersection(box,m) for m in masks):return 'intersects_ignore_region'
    return 'exhaustive_region' if exhaustive else 'partial_review_region'


def matching(edges,prioritized):
    """Maximum cardinality, then maximal matched exhaustive-eligible rows.
    Augment high-priority proposals first; later augmentations preserve those
    covered vertices. No selected arbitrary pairing is reported."""
    assigned={}
    def add(i,seen):
        for j in edges[i]:
            if j in seen:continue
            seen.add(j)
            if j not in assigned or add(assigned[j],seen):
                assigned[j]=i;return True
        return False
    for i in sorted(range(len(edges)),key=lambda i:(not prioritized[i],i)):
        add(i,set())
    return set(assigned.values()),len(assigned)


def score(geom,predictions,dims,threshold_milli):
    w,h=dims;region=geom['review_region'];masks=[z['bbox_xyxy_px'] for z in geom['ignore_regions']]
    refs=[z['bbox_xyxy_px'] for z in geom['bodies']]
    req(type(predictions) is list and len(predictions)<=MAX_PROPOSALS,'proposal count exceeds audit bound')
    boxes=[];ignored=0
    for p in predictions:
        shape(p,'class bbox_xyxy_px score')
        req(p['class']==CLASS and rr.contract.box(p['bbox_xyxy_px'],w,h),'invalid source box or unsupported class')
        s=p['score'];req(type(s) in (float,int) and math.isfinite(s) and 0<=s<=1,'invalid proposal score')
        if s>=threshold_milli/1000:boxes.append(p['bbox_xyxy_px'])
        else:ignored+=1
    typ=[region_class(q,region,masks,geom['coverage']=='exhaustive_visible') for q in boxes]
    edges=[[j for j,r in enumerate(refs) if at_least_half(b,r)] for b in boxes]
    matched,count=matching(edges,[k=='exhaustive_region' for k in typ])
    classes=('exhaustive_region','outside_review_region','crosses_review_border','intersects_ignore_region','partial_review_region')
    unmatched={k:dict(proposals=0,duplicate_like=0,without_known_iou_link=0) for k in classes}
    matched_region={k:0 for k in classes}
    for i,k in enumerate(typ):
        if i in matched:matched_region[k]+=1
        else:
            unmatched[k]['proposals']+=1
            unmatched[k]['duplicate_like' if edges[i] else 'without_known_iou_link']+=1
    fp=unmatched['exhaustive_region']['proposals']
    return {'known_reference_count':len(refs),'matched_known_references':count,'missed_known_references':len(refs)-count,
            'known_reference_match_fraction':count/len(refs) if refs else None,
            'predictions_total':len(predictions),'predictions_below_predeclared_threshold':ignored,'retained_predictions':len(boxes),
            'matched_prediction_region_counts':matched_region,'unmatched_prediction_subgroups':unmatched,
            'unmatched_proposals_in_reviewed_exhaustive_region_fp':fp,
            'fp_duplicate_like_in_exhaustive_region':unmatched['exhaustive_region']['duplicate_like'],
            'fp_without_known_iou_link_in_exhaustive_region':unmatched['exhaustive_region']['without_known_iou_link'],
            'unmatched_proposals_unresolved_not_fp_or_tn':len(boxes)-count-fp,
            'explicit_empty_reviewed_region_asserted':geom['verified_empty_actor_region'],
            'empty_region_has_scored_false_proposal':bool(fp) if geom['verified_empty_actor_region'] else None}


def audit(intake,source_root,left,right,seal_file,seal_sha,trace_file,trace_sha):
    s=read_pin(seal_file,seal_sha)
    # Recompute all commitments from actual independent records and verified source.
    req(type(s) is dict and s.get('schema')==SEAL,'missing frozen review receipt')
    computed=freeze(intake,source_root,left,right,s['adjudicator'],s['model_manifest_sha256'],s['score_threshold_milli'],
                    s['caller_attested_rights_evidence_sha256'],s['scope'])
    req(same(computed,s),'frozen review, source, ROI, masks, policy or model mismatch')
    t=read_pin(trace_file,trace_sha);shape(t,'schema scope frozen_review_sha256 source_sha256 native_rgb_sha256 frame_size model_manifest_sha256 predictions')
    req(t['schema']==TRACE and t['scope']=='raw_frozen_single_class_geometry_predictions' and t['frozen_review_sha256']==seal_sha,'prediction trace not bound to pre-frozen review')
    for k in ('source_sha256','native_rgb_sha256','frame_size','model_manifest_sha256'):
        req(same(t[k],s[k]),'prediction/source/model binding mismatch')
    return {'schema':'tftleopard-partial-region-detection-audit/1','scope':s['scope'],'class':CLASS,'source_sha256':s['source_sha256'],
            'freeze_sha256':seal_sha,'trace_sha256':trace_sha,'roi_rgb_sha256':s['review_region_rgb_sha256'],
            'coverage':s['geometry']['coverage'],'score_threshold_milli':s['score_threshold_milli'],'iou_threshold':s['iou_threshold'],
            'caller_attested_review_independence_and_prefreeze_chronology':True,'whole_frame_precision_ap_or_tn_reported':False,
            'identity_training_or_qualification_claimed':False,
            **score(s['geometry'],t['predictions'],s['frame_size'],s['score_threshold_milli'])}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('intake','source-root','left','right'):p.add_argument('--'+k,type=Path,required=True)
    sub=p.add_subparsers(dest='command',required=True)
    f=sub.add_parser('freeze')
    for k in ('adjudicator','model-manifest-sha256','rights-evidence-sha256','scope'):f.add_argument('--'+k,required=True)
    f.add_argument('--threshold-milli',type=int,required=True);f.add_argument('--confirm-independent-review-before-predictions',action='store_true')
    f.add_argument('output',type=Path)
    a=sub.add_parser('audit')
    for k in ('seal-file','trace-file'):a.add_argument('--'+k,type=Path,required=True)
    for k in ('seal-sha','trace-sha'):a.add_argument('--'+k,required=True)
    args=vars(p.parse_args());cmd=args.pop('command')
    if cmd=='freeze':
        output=args.pop('output');req(args.pop('confirm_independent_review_before_predictions'),'explicit prefreeze attestation required')
        rr.exclusive(output,freeze(**args))
    else:print(json.dumps(audit(**args),indent=2))
