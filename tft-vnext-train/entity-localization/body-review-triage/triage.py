"""Private prelabel review scheduling. No labels, split changes, or permissions granted."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'body-training-contract-v2'))
from contract import VERSION,PART,text,file_under,source_image,compact_hash
SPLITS=('train','calibration','locked_test')
FIELDS={'scene_hint':('gameplay','carousel','postgame','other','unknown'),'crowding_hint':('sparse','moderate','crowded','unknown'),'scale_hint':('small','medium','large','unknown'),'zone_hint':('field','bench','mixed','unknown'),'empty_control_hint':('candidate','not_candidate','unknown')}
DISAGREE=('high','low','unknown')
GROUPS=('creator_group','video_group','match_group','duplicate_group')
def require(x,msg):
    if not x:raise ValueError(msg)
def approved(r):
    d=r.get('rights')
    return isinstance(d,dict) and d.get('basis') in ('owner_authorized_recording','explicit_training_license') and d.get('training_allowed') is True and d.get('diagnostic_only') is not True and d.get('redistribute_allowed') is False and d.get('authorization_review_status')=='explicitly_reviewed' and all(text(d.get(k)) for k in ('permission_reference','authorization_reviewed_by','authorization_scope_note'))
def validate_drafts(doc,hints,root):
    require(isinstance(doc,dict) and doc.get('version')==VERSION,'intake version mismatch')
    policy=doc.get('split_policy','creator_disjoint')
    require(policy in ('creator_disjoint','within_creator_match_disjoint'),'invalid split policy')
    rows=doc.get('sources');require(isinstance(rows,list) and rows,'no intake rows')
    ids={};sha=set();slots={k:{} for k in GROUPS}
    for r in rows:
        require(isinstance(r,dict),'invalid row')
        i=r.get('id');h=r.get('sha256');p=r.get('partition')
        require(text(i) and i not in ids and isinstance(h,str) and re.fullmatch('[a-f0-9]{64}',h) and h not in sha,'missing or duplicate source identity')
        require(p in PART,'invalid partition')
        ids[i]=r;sha.add(h)
        for k,g in slots.items():
            val=r.get(k);require(text(val),'missing '+k)
            if k=='creator_group' and policy=='within_creator_match_disjoint':continue
            require(g.get(val,p)==p,'group leakage '+k);g[val]=p
    require(isinstance(hints,dict) and hints.get('version')=='tft-body-triage-hints/1.0' and isinstance(hints.get('rows'),list),'invalid sidecar version')
    hh={}
    for q in hints['rows']:
        require(isinstance(q,dict) and set(q)<=set(FIELDS)|{'source_id','source_sha256','kind','model_disagreement'},'unexpected sidecar field')
        sid=q.get('source_id')
        require(sid in ids and sid not in hh and q.get('source_sha256')==ids[sid]['sha256'],'sidecar must match exact source ID and digest')
        require(q.get('kind')=='prelabel_observation_hint','sidecar not a prelabel observation')
        require(all(q.get(k,'unknown') in vals for k,vals in FIELDS.items()),'invalid observation hint')
        require(q.get('model_disagreement','unknown') in DISAGREE,'invalid disagreement hint')
        require(ids[sid]['partition']=='train' or 'model_disagreement' not in q,'heldout/diagnostic selection must not use model evidence')
        hh[sid]={k:q.get(k,'unknown') for k in (*FIELDS,'model_disagreement')}
    eligible=[];ex=Counter();phash=[]
    for r in rows:
        if r['partition']=='diagnostic_only':ex['diagnostic_only']+=1;continue
        if not approved(r):ex['rights_unapproved']+=1;continue
        _,im,_=source_image(file_under(root,r['file']),r['sha256'])
        require(list(im.size)==r.get('frame_size'),'source dimension mismatch')
        dh=compact_hash(im)
        for old,part in phash:
            if part!=r['partition']:require((old^dh).bit_count()>3,'possible near-duplicate cross-partition; regroup before review')
        phash.append((dh,r['partition']))
        if r.get('review_status')!='unreviewed':ex['already_reviewed_or_in_progress']+=1;continue
        require(r.get('scene')=='unknown' and r.get('coverage')=='partial_diagnostic' and r.get('verified_empty_actor_region') is False and r.get('bodies')==[] and r.get('ignore_regions')==[] and r.get('reviewers')==[],'triage expects unlabeled exact intake draft')
        eligible.append((r,hh.get(r['id'],{k:'unknown' for k in (*FIELDS,'model_disagreement')}),dh))
    return policy,eligible,dict(ex)
def choose(rows,budget):
    # Group balance before metadata coverage. Stable source hash tie break.
    chosen=[];remaining=list(rows);counts={k:Counter() for k in GROUPS};seen=Counter();pixel_families=[]
    def pick(pool):
        if not pool or len(chosen)>=budget:return
        def key(q):
            r,h,dh=q
            repeat=sum((old^dh).bit_count()<=3 for old in pixel_families)
            # Prioritize distinct capture/match/creator groups and low same-split near duplication.
            return (counts['match_group'][r['match_group']],counts['creator_group'][r['creator_group']],counts['video_group'][r['video_group']],counts['duplicate_group'][r['duplicate_group']],repeat,-sum(1 for k in FIELDS if h[k]!='unknown' and not seen[k,h[k]]),-int(h['model_disagreement']=='high'),r['sha256'])
        q=min(pool,key=key);remaining.remove(q);chosen.append(q)
        r,h,dh=q
        for k in GROUPS:counts[k][r[k]]+=1
        for k in FIELDS:seen[k,h[k]]+=1
        pixel_families.append(dh)
    # Reserve approximately 20% for possible empty/non-board controls, never label them empty.
    target=min(max(1,budget//5),budget-1) if budget>=2 else 0
    for _ in range(target):pick([q for q in remaining if q[1]['empty_control_hint']=='candidate'])
    if budget>=2:pick([q for q in remaining if q[1]['scene_hint']=='gameplay' and q[1]['empty_control_hint']!='candidate'])
    while remaining and len(chosen)<budget:pick(remaining)
    return chosen,target
def plan(doc,hints,root,budgets):
    require(isinstance(budgets,dict) and set(budgets)==set(SPLITS) and all(type(v) is int and 0<=v<=10000 for v in budgets.values()),'invalid per-partition review budgets')
    policy,eligible,ex=validate_drafts(doc,hints,root)
    stats={};jobs={}
    for p in SPLITS:
        pool=[q for q in eligible if q[0]['partition']==p];picked,target=choose(pool,budgets[p]);jobs[p]=[{'source_id':q[0]['id'],'source_sha256':q[0]['sha256'],'request':'independent_full_frame_body_review'} for q in picked]
        def aggregate(rr):
            return {k:dict(Counter(q[1][k] for q in rr)) for k in (*FIELDS,'model_disagreement')}
        stats[p]=dict(eligible_unreviewed=len(pool),selected=len(picked),budget=budgets[p],unfilled=max(0,budgets[p]-len(picked)),unique_groups={k:len({q[0][k] for q in picked}) for k in GROUPS},possible_empty_control_target=target,possible_empty_control_selected=sum(q[1]['empty_control_hint']=='candidate' for q in picked),pool_hint_counts=aggregate(pool),selected_hint_counts=aggregate(picked))
        stats[p]['possible_empty_control_shortfall']=max(0,target-stats[p]['possible_empty_control_selected'])
    # Stewards can see private aggregate priorities; reviewer jobs deliberately lack hints and predicted boxes.
    return dict(version='tft-body-triage-plan/1.0',split_policy=policy,review_queue=jobs,private_steward_summary=stats,excluded=ex,training_admitted=0,labels_created=0,no_automatic_negative=True)
def cli():
    a=argparse.ArgumentParser()
    for k in ('intake','source_root','hints','output'):a.add_argument(k,type=Path)
    for k in SPLITS:a.add_argument('--'+k.replace('_','-'),dest=k,type=int,required=True)
    a.add_argument('--allow-private-output',action='store_true')
    q=a.parse_args()
    if not q.allow_private_output:a.error('private reviewer queue requires explicit output consent')
    result=plan(json.loads(q.intake.read_text()),json.loads(q.hints.read_text()),q.source_root,{k:getattr(q,k) for k in SPLITS})
    with q.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'selected_per_partition':{k:len(v) for k,v in result['review_queue'].items()},'excluded_counts':result['excluded'],'training_admitted':0}))
if __name__=='__main__':cli()
