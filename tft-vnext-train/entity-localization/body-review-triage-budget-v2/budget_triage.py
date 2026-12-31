"""Private cost-aware source-balanced review queue. Requests only, never training labels."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from collections import Counter
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'body-review-triage'))
from triage import validate_drafts,require,SPLITS,FIELDS,GROUPS
MACHINE={'model_disagreement':('high','low','unknown'),'zero_prediction':('yes','no','unknown'),'miss_suspicion':('high','low','unknown')}
EXTRA={'source_id','source_sha256','kind','estimated_minutes'}
def normalize(doc,hints,root):
    require(isinstance(hints,dict) and hints.get('version')=='tft-body-budget-triage-hints/2.0' and isinstance(hints.get('rows'),list),'invalid budget sidecar')
    require(isinstance(doc,dict) and isinstance(doc.get('sources'),list),'invalid intake')
    source={r.get('id'):r for r in doc['sources'] if isinstance(r,dict)}
    h1=[];extra={}
    for q in hints['rows']:
        require(isinstance(q,dict) and not set(q)-(set(FIELDS)|EXTRA|set(MACHINE)),'unknown sidecar field')
        sid=q.get('source_id')
        require(sid in source and sid not in extra and source[sid].get('sha256')==q.get('source_sha256'),'hint not uniquely bound to exact source')
        require(q.get('kind')=='prelabel_observation_hint','not a prelabel hint')
        require(source[sid].get('partition')=='train' or not set(q)&set(MACHINE),'heldout/diagnostic machine hints forbidden')
        require(all(q.get(k,'unknown') in vals for k,vals in MACHINE.items()),'invalid machine priority hint')
        cost=q.get('estimated_minutes')
        require(type(cost) is int and 1<=cost<=120,'caller cost must be whole person-minutes 1..120')
        extra[sid]=dict(estimated_minutes=cost,zero_prediction=q.get('zero_prediction','unknown'),miss_suspicion=q.get('miss_suspicion','unknown'))
        h1.append({k:v for k,v in q.items() if k in set(FIELDS)|{'source_id','source_sha256','kind','model_disagreement'}})
    policy,eligible,excluded=validate_drafts(doc,{'version':'tft-body-triage-hints/1.0','rows':h1},root)
    out=[];missing=0
    for r,h,dh in eligible:
        if r['id'] not in extra:missing+=1;continue
        out.append((r,{**h,**extra[r['id']]},dh))
    excluded['missing_cost_estimate']=missing
    return policy,out,excluded
def difficult(h):
    return h['zero_prediction']=='yes' or h['miss_suspicion']=='high' or h['model_disagreement']=='high'
def select(rows,budget,partition,seed,mode='stratified'):
    require(mode in ('stratified','group_random'),'invalid allocation mode')
    remaining=list(rows);chosen=[];g={k:Counter() for k in GROUPS};coverage=Counter();known=[]
    spent=0;spent_by=Counter();counts_by=Counter()
    def stable(q):
        return hashlib.sha256((str(seed)+'\0'+q[0]['sha256']).encode()).hexdigest()
    def key(q,stratum):
        r,h,dh=q
        base=(g['match_group'][r['match_group']],g['creator_group'][r['creator_group']],g['video_group'][r['video_group']],g['duplicate_group'][r['duplicate_group']],sum((x^dh).bit_count()<=3 for x in known))
        if stratum=='hard_train':
            return base+(-int(h['miss_suspicion']=='high'),-int(h['zero_prediction']=='yes'),-int(h['model_disagreement']=='high'),stable(q))
        if stratum=='coverage':
            return base+(-sum(coverage[k,h[k]]==0 for k in FIELDS if h[k]!='unknown'),stable(q))
        return base+(stable(q),)
    def allocate(name,allowance,predicate):
        nonlocal spent
        left=allowance
        while left>0 and spent<budget:
            pool=[q for q in remaining if predicate(q[1]) and q[1]['estimated_minutes']<=min(left,budget-spent)]
            if not pool:break
            q=min(pool,key=lambda x:key(x,name));remaining.remove(q);chosen.append((q,name))
            r,h,dh=q;m=h['estimated_minutes'];left-=m;spent+=m;spent_by[name]+=m;counts_by[name]+=1
            for k in GROUPS:g[k][r[k]]+=1
            for k in FIELDS:coverage[k,h[k]]+=1
            known.append(dh)
    reserves={}
    if mode=='stratified':
        # Each reserve is 20% of total budget; unused quota flows to coverage.
        reserves={'seeded_random':budget//5,'possible_empty_control':budget//5,'hard_train':budget//5 if partition=='train' else 0}
        allocate('seeded_random',reserves['seeded_random'],lambda h:True)
        allocate('possible_empty_control',reserves['possible_empty_control'],lambda h:h['empty_control_hint']=='candidate')
        if partition=='train':allocate('hard_train',reserves['hard_train'],difficult)
        allocate('coverage',budget-spent,lambda h:True)
    else:
        # Control uses identical group balancing, near-dup penalty and seed with full budget.
        allocate('seeded_random',budget,lambda h:True)
    return chosen,dict(budget_minutes=budget,estimated_spent_minutes=spent,unspent_minutes=budget-spent,reserved_minutes=reserves,spent_minutes_by_stratum=dict(spent_by),selected_by_stratum=dict(counts_by),reserved_unspent_minutes={k:max(0,v-spent_by[k]) for k,v in reserves.items()})
def summarize(selected,meta,partition):
    rr=[q for q,_ in selected];out={**meta,'chosen_requests':len(rr),'unique_groups':{k:len({q[0][k] for q in rr}) for k in GROUPS},'hint_counts':{k:dict(Counter(q[1][k] for q in rr)) for k in FIELDS}}
    out['possible_empty_control_candidates']=sum(q[1]['empty_control_hint']=='candidate' for q in rr)
    if partition=='train':
        out.update(hard_hint_requests=sum(difficult(q[1]) for q in rr),zero_prediction_hint_requests=sum(q[1]['zero_prediction']=='yes' for q in rr),miss_suspicion_hint_requests=sum(q[1]['miss_suspicion']=='high' for q in rr))
    return out
def plan(doc,hints,root,budgets,seed,include_comparison=False):
    require(type(seed) is int and 0<=seed<2**64,'seed must be unsigned 64-bit integer')
    require(isinstance(budgets,dict) and set(budgets)==set(SPLITS) and all(type(v) is int and 0<=v<=100000 for v in budgets.values()),'invalid person-minute budgets')
    policy,eligible,excluded=normalize(doc,hints,root)
    summary={};jobs={};compare={}
    for p in SPLITS:
        rows=[q for q in eligible if q[0]['partition']==p];chosen,stats=select(rows,budgets[p],p,seed)
        jobs[p]=[{'source_id':q[0]['id'],'source_sha256':q[0]['sha256'],'request':'independent_full_frame_body_review'} for q,_ in chosen]
        summary[p]=summarize(chosen,stats,p);summary[p]['eligible_with_cost']=len(rows)
        if include_comparison:
            control,ss=select(rows,budgets[p],p,seed,'group_random');compare[p]=summarize(control,ss,p)
    out=dict(version='tft-body-budget-triage-plan/2.0',split_policy=policy,seed=seed,review_queue=jobs,private_steward_summary=summary,excluded=excluded,labels_created=0,training_admitted=0,no_automatic_negative=True)
    if include_comparison:out['private_control_summary']=compare
    return out
def cli():
    a=argparse.ArgumentParser()
    for k in ('intake','source_root','hints','output'):a.add_argument(k,type=Path)
    for k in SPLITS:a.add_argument('--'+k.replace('_','-')+'-minutes',dest=k,type=int,required=True)
    a.add_argument('--seed',type=int,required=True);a.add_argument('--include-comparison',action='store_true');a.add_argument('--allow-private-output',action='store_true')
    q=a.parse_args()
    if not q.allow_private_output:a.error('review queue is private')
    result=plan(json.loads(q.intake.read_text()),json.loads(q.hints.read_text()),q.source_root,{k:getattr(q,k) for k in SPLITS},q.seed,q.include_comparison)
    with q.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({'selected_per_partition':{k:len(v) for k,v in result['review_queue'].items()},'estimated_spent_minutes':{k:v['estimated_spent_minutes'] for k,v in result['private_steward_summary'].items()},'training_admitted':0}))
if __name__=='__main__':cli()
