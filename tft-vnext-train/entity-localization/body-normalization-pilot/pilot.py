"""Prospective source-diverse body geometry pilot request planner. No labels or predictions."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from collections import Counter
from PIL import Image
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'body-training-contract-v2'))
from contract import source_image,file_under,compact_hash
KEYS=('creator_group','recording_group','match_group','duplicate_group')
ROUTES={(1280,720):'paired_1280', (640,360):'lowres_context'}
HINTS={'crowding':('sparse','moderate','crowded','unknown'),'board_view':('visible','partial','unknown'),'bench_view':('visible','partial','unknown'),'possible_empty_bench':('candidate','not_candidate','unknown')}
def require(x,m):
    if not x:raise ValueError(m)
def text(x):return isinstance(x,str) and bool(x.strip())
def hexsha(x):return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{64}',x))
def allowed(r):
    d=r.get('rights')
    return isinstance(d,dict) and d.get('basis') in ('authorized_private_diagnostic','owner_authorized_recording','explicit_license') and d.get('analysis_allowed') is True and d.get('redistribute_allowed') is False and all(text(d.get(k)) for k in ('permission_reference','reviewed_by','scope_note'))
def prior_registry(doc):
    require(isinstance(doc,dict) and doc.get('version')=='tft-body-pilot-exclusions/1.0' and doc.get('scope')=='all_prior_model_development_and_evaluation_sources' and text(doc.get('steward_reference')) and isinstance(doc.get('rows'),list),'qualified prior exclusion registry required')
    hashes=set();groups={k:set() for k in KEYS};dhashes=[]
    for r in doc['rows']:
        require(hexsha(r.get('sha256')) and all(text(r.get(k)) for k in KEYS),'prior registry requires conservative group identifiers')
        hashes.add(r['sha256'])
        for k in KEYS:groups[k].add(r[k])
        h=r.get('dhash64')
        require(isinstance(h,str) and re.fullmatch('[0-9a-f]{16}',h),'prior registry requires perceptual screening digest')
        dhashes.append(int(h,16))
    return hashes,groups,dhashes
def eligible(doc,prior,root):
    hashes,groups,dhs=prior_registry(prior)
    require(isinstance(doc,dict) and doc.get('version')=='tft-body-normalization-pilot-candidates/1.0' and text(doc.get('steward_reference')) and isinstance(doc.get('rows'),list),'invalid prospective candidate manifest')
    out=[];ex=Counter();seen=set();ids=set()
    for r in doc['rows']:
        sid=r.get('id');digest=r.get('sha256')
        require(text(sid) and sid not in ids and hexsha(digest) and digest not in seen and all(text(r.get(k)) for k in KEYS),'missing/duplicate source ID/hash or group')
        ids.add(sid);seen.add(digest)
        if digest in hashes or any(r[k] in groups[k] for k in KEYS):ex['prior_source_or_group']+=1;continue
        if not allowed(r):ex['analysis_rights_unapproved']+=1;continue
        p=r.get('provenance',{})
        if not isinstance(p,dict) or p.get('status')!='current_set_nonqualifying_development' or not all(text(p.get(k)) for k in ('source_locator','set_context_evidence','reviewed_by','source_family_evidence')):ex['provenance_unconfirmed']+=1;continue
        # Distinct source context, not publication date or current-live assertion.
        require(p.get('capture_native_verified') in (True,False) and p.get('current_live_verified') in (True,False),'explicit capture/live provenance flags required')
        size=r.get('delivered_size');require(isinstance(size,list) and len(size)==2 and all(type(x) is int for x in size),'exact delivered raster required')
        route=ROUTES.get(tuple(size))
        if route is None:ex['unsupported_delivered_raster']+=1;continue
        hints=r.get('observation_hints',{});require(isinstance(hints,dict) and set(hints)<=set(HINTS)|{'arena_skin_group'} and all(hints.get(k,'unknown') in v for k,v in HINTS.items()),'bad observation hints')
        arena=hints.get('arena_skin_group','unknown');require(text(arena),'invalid arena hint')
        _,im,h=source_image(file_under(root,r['file']),digest)
        require(list(im.size)==size,'delivered dimension mismatch')
        dh=compact_hash(im)
        if any((dh-x).bit_count()<=3 for x in dhs):ex['possible_prior_near_duplicate']+=1;continue
        out.append(dict(row=r,route=route,dh=dh,hints={**{k:hints.get(k,'unknown') for k in HINTS},'arena_skin_group':arena}))
    return out,dict(ex)
def choose(pool,quotas):
    remaining=list(pool);picked=[];counts=Counter();seen={k:set() for k in KEYS};used_hints=Counter();chosen_dhash=[]
    for route in ('paired_1280','lowres_context'):
        while counts[route]<quotas[route]:
            candidates=[q for q in remaining if q['route']==route and not any(q['row'][k] in seen[k] for k in KEYS) and not any((q['dh']^d).bit_count()<=3 for d in chosen_dhash)]
            if not candidates:break
            def rank(q):
                h=q['hints'];unknown=sum(h[k]=='unknown' for k in h)
                return (-sum(h[k]!='unknown' and used_hints[k,h[k]]==0 for k in h),unknown,q['row']['sha256'])
            q=min(candidates,key=rank);remaining.remove(q);picked.append(q);counts[route]+=1;chosen_dhash.append(q['dh'])
            for k in KEYS:seen[k].add(q['row'][k])
            for k,v in q['hints'].items():used_hints[k,v]+=1
    return picked
def plan(doc,prior,root,quotas=None):
    quota=quotas or {'paired_1280':8,'lowres_context':4}
    require(set(quota)==set(ROUTES.values()) and all(type(x) is int and 0<=x<=100 for x in quota.values()),'invalid route quotas')
    pool,excluded=eligible(doc,prior,root);picked=choose(pool,quota);requests=[];summary={}
    for route in ROUTES.values():
        qq=[q for q in picked if q['route']==route];summary[route]=dict(target=quota[route],selected=len(qq),shortfall=quota[route]-len(qq),eligible_pool=sum(q['route']==route for q in pool),observed_hint_counts={k:dict(Counter(q['hints'][k] for q in qq)) for k in (*HINTS,'arena_skin_group')})
    for q in picked:
        r=q['row'];requests.append(dict(source_id=r['id'],source_sha256=r['sha256'],request='independent_blind_visible_body_review_board_and_bench_separately',regions=['board','bench'],required_review_fields=['explicit_reviewed_region','visibility_status','visible_body_boxes','partial_body_boxes','marker_only_not_body','ignored_or_unobserved_regions','full_visible_coverage_attestation','separate_verified_empty_if_exhaustive'],independent_reviewers_required=2,adjudication_required=True))
    return dict(version='tft-body-normalization-pilot-plan/1.0',requests=requests,private_steward_summary=summary,excluded=excluded,labels_created=0,predictions_created=0,training_admitted=0,qualifying_live=False)
def read_exact(path,expected):
    raw=path.read_bytes();require(hexsha(expected) and hashlib.sha256(raw).hexdigest()==expected,'input digest mismatch')
    return json.loads(raw)
def cli():
    p=argparse.ArgumentParser()
    for k in ('candidates','prior_registry','source_root','output'):p.add_argument(k,type=Path)
    p.add_argument('--candidates-sha256',required=True);p.add_argument('--prior-registry-sha256',required=True);p.add_argument('--allow-private-output',action='store_true');a=p.parse_args()
    if not a.allow_private_output:p.error('private review requests require consent')
    q=plan(read_exact(a.candidates,a.candidates_sha256),read_exact(a.prior_registry,a.prior_registry_sha256),a.source_root)
    with a.output.open('x') as f:json.dump(q,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps(dict(selected=len(q['requests']),excluded=q['excluded'],training_admitted=0)))
if __name__=='__main__':cli()
