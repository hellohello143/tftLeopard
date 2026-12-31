"""Retrospective, immutable proposal-stage diagnostics for partial body evidence."""
import argparse
import json
import math
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'partial-region-detection-audit'))
import region_audit as region

PLAN='tftleopard-body-stage-plan/1'
TRACE='tftleopard-body-stage-trace/1'
STAGES=('raw','rank_cap','classification','nms_final')
ALLOWED={
    'rank_cap':{'keep','drop_rank_cap'},
    'classification':{'keep','drop_classification','refine','merge'},
    'nms_final':{'keep','suppress_nms','drop_final_filter','refine','merge'},
}
MAX_ROWS=256
REGION_PIN="50a5afbf02761c3cc4b0a81af33e3c1aa941a53ca283cd52c7a51ce8889ecdc6"


def req(ok,msg):
    if not ok:raise ValueError(msg)


def shape(o,k):
    req(type(o) is dict and set(o)==set(k.split()),'unexpected stage fields')


def key(v):
    return type(v) is str and re.fullmatch('[A-Za-z0-9_.:/+-]{1,160}',v) is not None


def box(b,w,h):
    return type(b) is list and len(b)==4 and all(type(v) in (int,float) and math.isfinite(v) for v in b) and 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h


def as_exact_box(b):
    return [Fraction(str(v)) for v in b]


def graph_for(refs,rows):
    boxes=[as_exact_box(r['box']) for r in rows];refs=[as_exact_box(q) for q in refs]
    return [[j for j,b in enumerate(boxes) if region.at_least_half(r,b)] for r in refs]


def assignment(graph,omit=None):
    right={}
    def aug(i,seen):
        for j in graph[i]:
            if j in seen:continue
            seen.add(j)
            if j not in right or aug(right[j],seen):
                right[j]=i;return True
        return False
    for i in range(len(graph)):
        if i!=omit:aug(i,set())
    return right

def maximum(graph,omit=None):return len(assignment(graph,omit))

def guaranteed(graph,assigned):
    # Alternating paths from any unmatched left vertex: all reachable left
    # vertices can be unmatched in some maximum assignment by a path flip.
    matched=set(assigned.values());reachable=set(range(len(graph)))-matched;todo=list(reachable)
    while todo:
        i=todo.pop()
        for j in graph[i]:
            k=assigned.get(j)
            if k is not None and k not in reachable:
                reachable.add(k);todo.append(k)
    return matched-reachable

def assess(refs,rows,labels):
    graph=graph_for(refs,rows);assigned=assignment(graph);m=len(assigned)
    loose={i for i,x in enumerate(graph) if x}
    always=guaranteed(graph,assigned)
    reverse=Counter(j for js in graph for j in js)
    c=Counter({k:0 for k in ('known_label_correct_candidate','known_label_wrong_candidate','known_label_candidate_unknown','known_label_geometry_not_mutually_unique','gold_identity_unknown')})
    for i,lab in enumerate(labels):
        if lab is None:c['gold_identity_unknown']+=1
        elif len(graph[i])!=1 or reverse[graph[i][0]]!=1:c['known_label_geometry_not_mutually_unique']+=1
        else:
            p=rows[graph[i][0]]['identity_candidate']
            c['known_label_candidate_unknown' if p is None else 'known_label_correct_candidate' if p==lab else 'known_label_wrong_candidate']+=1
    return {'proposals':len(rows),'known_references':len(refs),'maximum_one_to_one_iou_matches':m,
            'known_references_without_one_to_one_match':len(refs)-m,'loose_any_candidate_iou_support_ceiling':len(loose),
            'guaranteed_matched_references_across_all_maximum_assignments':len(always),
            'assignment_ambiguous_supported_references':len(loose-always),'known_label_candidate_comparison':dict(c)},loose,always


def validate_trace(stages,dims):
    req(type(stages) is list and len(stages)==len(STAGES),'all four stages required')
    old={};seen=set();out=[];events={}
    for i,(stage,name) in enumerate(zip(stages,STAGES)):
        shape(stage,'stage rows dispositions')
        req(stage['stage']==name,'stage order mismatch')
        rows=stage['rows'];trans=stage['dispositions']
        req(type(rows) is list and len(rows)<=MAX_ROWS and type(trans) is list and len(trans)<=MAX_ROWS,'stage capacity exceeded')
        cur={}
        for r in rows:
            shape(r,'id box identity_candidate');k=r['id'];lab=r['identity_candidate']
            req(key(k) and k not in cur and box(r['box'],*dims),'duplicate ID or invalid native proposal box')
            req(lab is None or key(lab),'invalid identity hypothesis token')
            req(i>=2 or lab is None,'identity cannot originate in raw/rank geometry')
            cur[k]=r
        if i==0:
            req(not trans,'raw proposals cannot have previous-stage dispositions')
            seen.update(cur);old=cur;out.append(rows);continue
        consumed=set();produced=set();c=Counter()
        for t in trans:
            shape(t,'parents child reason suppressor')
            ps=t['parents'];ch=t['child'];reason=t['reason'];sup=t['suppressor']
            req(type(reason) is str and reason in ALLOWED[name] and type(ps) is list and 0<len(ps)<=MAX_ROWS
                and all(key(k) and k in old and k not in consumed for k in ps) and len(set(ps))==len(ps),'unknown/duplicated parent or invalid disposition')
            req(ch is None or key(ch) and ch in cur and ch not in produced,'unknown or duplicate child')
            if reason=='keep':
                req(len(ps)==1 and ch==ps[0] and sup is None and region.same(cur[ch]['box'],old[ch]['box']),'unchanged keep requires same immutable ID/geometry')
                if name!='classification':req(cur[ch]['identity_candidate']==old[ch]['identity_candidate'],'identity changed outside classifier')
            elif reason in ('refine','merge'):
                req(ch is not None and ch not in seen and sup is None and (len(ps)==1 if reason=='refine' else len(ps)>1),'derived candidate must use new ID and explicit lineage')
                if reason=='refine':req(not region.same(cur[ch]['box'],old[ps[0]]['box']),'refine must change geometry')
                if name=='nms_final':
                    req(cur[ch]['identity_candidate'] is None or reason=='refine' and cur[ch]['identity_candidate']==old[ps[0]]['identity_candidate'],'derived final box cannot invent identity')
            else:
                req(len(ps)==1 and ch is None,'dropped/suppressed candidate cannot persist')
                if reason=='suppress_nms':
                    req(key(sup) and sup in cur and sup!=ps[0],'NMS requires explicit retained suppressor')
                else:req(sup is None,'unexpected suppressor link')
            consumed.update(ps)
            if ch is not None:produced.add(ch)
            c[reason]+=1
            c[reason+'_parent_count']+=len(ps)
        req(consumed==set(old) and produced==set(cur),'every parent needs disposition and every child needs provenance')
        seen.update(cur);old=cur;out.append(rows);events[name]=dict(sorted(c.items()))
    return out,events


def score(geom,stages,dims,labels):
    refs=[r['bbox_xyxy_px'] for r in geom['bodies']]
    req(type(labels) is list and len(labels)==len(refs),'missing independent identity-review state')
    rows,events=validate_trace(stages,dims);res={};lost_loose=Counter();lost_always=Counter();recovered_loose=0;recovered_always=0
    lists=[]
    for name,rr in zip(STAGES,rows):
        a,b,c=assess(refs,rr,labels);res[name]=a;lists.append((b,c))
    for i in range(len(refs)):
        ls=[i in b for b,c in lists];gs=[i in c for b,c in lists]
        for flags,cnt in ((ls,lost_loose),(gs,lost_always)):
            absent=next((j for j,v in enumerate(flags) if not v),None)
            cnt['never_absent' if absent is None else STAGES[absent]]+=1
        recovered_loose+=any(not x and y for x,y in zip(ls,ls[1:]));recovered_always+=any(not x and y for x,y in zip(gs,gs[1:]))
    final=rows[-1];opt=None
    # No rounding float geometry to manufacture a regional FP claim.
    if geom['coverage']=='exhaustive_visible' and all(all(type(v) is int for v in r['box']) for r in final):
        opt=region.score(geom,[{'class':region.CLASS,'bbox_xyxy_px':r['box'],'score':1} for r in final],dims,0)
    return {'stages':res,'reported_disposition_counts':events,
            'first_stage_without_any_compatible_candidate':dict(lost_loose),
            'first_stage_not_guaranteed_matched_in_maximum_assignment':dict(lost_always),
            'refs_with_later_loose_support_recovery':recovered_loose,'refs_with_later_guaranteed_support_recovery':recovered_always,
            'exhaustive_final_region_audit_if_native_integer_boxes':opt,
            'first_loss_is_descriptive_not_causal':True,'whole_frame_precision_or_ap_reported':False}


def audit(intake,source_root,left,right,region_seal,region_seal_sha,plan,plan_sha,trace,trace_sha):
    req(region.rr.sha(Path(region.__file__).read_bytes())==REGION_PIN,"regional audit dependency changed")
    s=region.read_pin(region_seal,region_seal_sha)
    req(type(s) is dict and s.get('schema')==region.SEAL,'incorrect source region freeze')
    exact=region.freeze(intake,source_root,left,right,s['adjudicator'],s['model_manifest_sha256'],s['score_threshold_milli'],
                        s['caller_attested_rights_evidence_sha256'],s['scope'])
    req(region.same(s,exact),'region freeze geometry/rights or source changed')
    p=region.read_pin(plan,plan_sha);shape(p,'schema scope region_freeze_sha256 identity_review_scope identity_reviews')
    req(p['schema']==PLAN and p['scope']=='caller_attested_frozen_pre_prediction_stage_audit_only' and p['region_freeze_sha256']==region_seal_sha,'invalid pre-frozen stage plan')
    refs=s['geometry']['bodies'];labels=[None]*len(refs)
    if p['identity_review_scope']=='none':
        req(p['identity_reviews']==[],'unexpected unverified identity claims')
    else:
        req(p['identity_review_scope']=='independent_direct_visible_name_review_not_geometry_inference','identity scope not supported')
        d,_=region.rr.read(intake);rec,_=region.rr.reread(d,s['intake_sha256'],source_root,left)
        r=region.rr.source(d,rec['source_id']);_,im,_=region.rr.contract.source_image(region.rr.contract.file_under(source_root,r['file']),s['source_sha256'])
        ii=p['identity_reviews'];req(type(ii) is list and len(ii)<=len(refs),'invalid identity review count');seen=set()
        for z in ii:
            shape(z,'reference_index exact_candidate_key visible_name_box rgb_crop_sha256 separate_review_evidence_sha256')
            i=z['reference_index'];b=z['visible_name_box']
            req(type(i) is int and 0<=i<len(refs) and i not in seen and key(z['exact_candidate_key']),'invalid reference identity review')
            req(region.rr.contract.box(b,*s['frame_size']) and region.sha(z['separate_review_evidence_sha256']) and region.rr.sha(im.crop(b).tobytes())==z['rgb_crop_sha256'],'identity evidence not exact native crop')
            labels[i]=z['exact_candidate_key'];seen.add(i)
    t=region.read_pin(trace,trace_sha);shape(t,'schema scope stage_plan_sha256 region_freeze_sha256 source_sha256 native_rgb_sha256 frame_size model_manifest_sha256 stages')
    req(t['schema']==TRACE and t['scope']=='frozen_stage_snapshots_with_reported_dispositions' and t['stage_plan_sha256']==plan_sha and t['region_freeze_sha256']==region_seal_sha,'trace not bound to plan and pre-frozen region')
    for k in ('source_sha256','native_rgb_sha256','frame_size','model_manifest_sha256'):req(region.same(t[k],s[k]),'trace/source/model mismatch')
    return {'schema':'tftleopard-stage-loss-audit/1','source_scope':s['scope'],'source_sha256':s['source_sha256'],'region_freeze_sha256':region_seal_sha,
            'stage_plan_sha256':plan_sha,'trace_sha256':trace_sha,'coverage':s['geometry']['coverage'],
            'independent_name_review_caller_attested':True,'identity_labels_or_training_admitted':False,
            **score(s['geometry'],t['stages'],s['frame_size'],labels)}


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('intake','source-root','left','right','region-seal','plan','trace'):a.add_argument('--'+k,type=Path,required=True)
    for k in ('region-seal-sha','plan-sha','trace-sha'):a.add_argument('--'+k,required=True)
    print(json.dumps(audit(**vars(a.parse_args())),indent=2))
