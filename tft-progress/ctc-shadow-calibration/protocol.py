"""Future source-disjoint CTC-mass shadow calibration, not a readiness gate."""
from __future__ import annotations
import argparse,collections,hashlib,json,math,os,re
from pathlib import Path
SCHEMA='leopard-ctc-mass-shadow/1'
ROLES=('calibration','locked_evaluation')
LINKS=('source_sha256','decoded_rgb_sha256','asset_sha256','match_id','creator_player_group','capture_session')
SHA_FIELDS=set(LINKS[:3])
UNRESOLVED={'unknown','unresolved','unverified','none','null','n/a','na','mixed','unspecified','?'}
KNOWN=('readable','hidden','unknown')
MODELS=('model_lock_sha256','code_manifest_sha256','model_manifest_sha256','trace_adapter_sha256','ctc_marginal_code_sha256')
FIELDS=('phase.round_raw','lobby.level','economy.gold')
def require(ok,msg):
    if not ok:raise ValueError(msg)
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def digest(obj):return hash_bytes(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())
def valid_sha(x):return isinstance(x,str) and bool(re.fullmatch('[0-9a-f]{64}',x))
def finite01(x):return type(x) in (float,int) and math.isfinite(x) and 0<=x<=1
def strict_json(data):
    def pair(v):
        d={}
        for k,x in v:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=x
        return d
    def invalid(x):raise ValueError('nonfinite JSON value')
    return json.loads(data,object_pairs_hook=pair,parse_constant=invalid)
def read_pinned(path,sha):
    require(valid_sha(sha),'missing byte digest')
    data=Path(path).read_bytes();require(hash_bytes(data)==sha,'frozen byte digest mismatch')
    return strict_json(data)
def increasing(xs):
    return isinstance(xs,list) and xs and all(finite01(x) for x in xs) and all(a<b for a,b in zip(xs,xs[1:]))
def posint(x):return type(x) is int and x>=1
def plan_validate(p):
    require(isinstance(p,dict) and p.get('schema')==SCHEMA,'bad plan schema')
    require(p.get('field') in FIELDS and p.get('reference_metric')=='exact_canonical_field_value','one explicit canonical-field metric required')
    require(p.get('source_scope') in ('authorized_local_reviewed_shadow','generated_fixture_only'),'unauthorized data scope')
    for k in (*MODELS,'inventory_sha256','inventory_review_sha256','calibration_rows_sha256','locked_evaluation_rows_sha256'):
        require(valid_sha(p.get(k)),f'missing plan pin {k}')
    require(p['calibration_rows_sha256']!=p['locked_evaluation_rows_sha256'],'same calibration and evaluation trace data')
    pol=p.get('policy',{})
    require(increasing(pol.get('threshold_grid')),'predeclared ordered threshold grid required')
    bins=pol.get('probability_bin_edges');require(increasing(bins) and len(bins)>=2 and bins[0]==0 and bins[-1]==1,'predeclared probability bins required')
    require(finite01(pol.get('max_observed_risk')),'invalid max risk')
    require(posint(pol.get('min_accepts')) and posint(pol.get('min_accepting_creator_groups')) and pol['min_accepting_creator_groups']>=2,'minimum independent group policy required')
    require(finite01(pol.get('max_accept_creator_fraction')) and 0<pol['max_accept_creator_fraction']<1,'source concentration limit required')
    require(pol.get('hidden_false_limit')==0 and type(pol['hidden_false_limit']) is int,'no hidden acceptance allowed for calibration threshold')
    require(p.get('frozen_before_fit') is True and p.get('shadow_only') is True,'shadow-only locked plan required')
def inventory_validate(p,d):
    plan_validate(p);require(d.get('schema')==SCHEMA and d.get('source_scope')==p['source_scope'],'inventory scope mismatch')
    require(d.get('inventory_review_sha256')==p['inventory_review_sha256'],'upstream identity and permission review binding mismatch')
    require(d.get('independent_inventory_reviewed') is True,'independent inventory review needed')
    rows=d.get('sources');require(isinstance(rows,list) and rows,'empty inventory')
    roles={k:set() for k in ROLES};ids={};rgb=set();parents={};tags={k:{f:set() for f in LINKS} for k in ROLES}
    for r in rows:
        role=r.get('split');require(role in ROLES,'unknown split')
        require(r.get('local_shadow_use_permitted') is True and r.get('ancestry_reviewed') is True,'local score use or ancestry not reviewed')
        require(valid_sha(r.get('permission_receipt_sha256')) and valid_sha(r.get('ancestry_receipt_sha256')),'missing source receipts')
        for f in LINKS:
            v=r.get(f);require(valid_sha(v) if f in SHA_FIELDS else isinstance(v,str) and bool(v.strip()) and v==v.strip() and v.casefold() not in UNRESOLVED,f'missing/invalid grouping field {f}')
            tags[role][f].add(v)
        h=r['source_sha256'];require(h not in ids and r['decoded_rgb_sha256'] not in rgb,'duplicate source/RGB')
        key=r['asset_sha256'];a=(r['creator_player_group'],r['capture_session'],r['permission_receipt_sha256'],r['ancestry_receipt_sha256'])
        require(key not in parents or parents[key]==a,'inconsistent per-asset grouping/receipts')
        parents[key]=a;ids[h]=r;rgb.add(r['decoded_rgb_sha256']);roles[role].add(h)
    for f in LINKS:require(not tags[ROLES[0]][f]&tags[ROLES[1]][f],f'cross-split leakage in {f}')
    for role in ROLES:require(roles[role] and len(tags[role]['creator_player_group'])>=2,'each split requires multiple explicit creator groups')
    return ids,roles
def review_validate(p,inventory,review):
    # This verifies a structured receipt's exact linkage; the independent
    # upstream reviewer (not this program) establishes rights and identity.
    require(review.get('schema')==SCHEMA and review.get('source_scope')==p['source_scope'],'review scope mismatch')
    require(review.get('source_records_sha256')==digest(inventory['sources']),'review does not bind exact roster')
    require(review.get('local_shadow_scope_authorized') is True and review.get('identity_ancestry_independently_reviewed') is True and review.get('split_leakage_and_prior_exposure_reviewed') is True,'reviewed local use/identity/exposure required')
    for k in MODELS:require(review.get(k)==p[k],f'reviewer model pin mismatch {k}')
    require(valid_sha(review.get('upstream_review_evidence_sha256')) and isinstance(review.get('reviewer_id'),str) and bool(review['reviewer_id'].strip()),'review receipt lacks provenance')

def rows_validate(p,inventory,doc,role):
    ids,roles=inventory_validate(p,inventory)
    require(doc.get('schema')==SCHEMA and doc.get('source_scope')==p['source_scope'] and doc.get('split')==role and doc.get('field')==p['field'],'trace scope mismatch')
    for k in MODELS:require(doc.get(k)==p[k],f'trace model pin mismatch {k}')
    require(doc.get('independent_reference_reviewed') is True and valid_sha(doc.get('reference_review_sha256')),'independent frozen reference review missing')
    require(doc.get('source_inventory_sha256')==p['inventory_sha256'],'trace inventory pin mismatch')
    require(isinstance(doc.get('rows'),list),'missing rows')
    out=[];seen=set()
    for r in doc['rows']:
        h=r.get('source_sha256');require(h in roles[role] and h not in seen,'wrong split, unknown or duplicate source reference')
        seen.add(h);require(valid_sha(r.get('frozen_baseline_record_sha256')),'missing frozen baseline trace record binding');ref=r.get('reference_visibility');truth=r.get('reference_value');require(ref in KNOWN,'invalid visibility')
        require(isinstance(truth,str) and bool(truth) if ref=='readable' else truth is None,'invalid value for reference visibility')
        a=r.get('baseline_admitted');require(type(a) is bool,'explicit baseline admission required')
        val=r.get('candidate_value');m=r.get('ctc_exact_string_mass');em=r.get('emitted_token_ids_sha256');target=r.get('marginal_target_token_ids_sha256')
        if a:
            require(isinstance(val,str) and bool(val) and finite01(m),'admitted baseline requires existing value and model mass')
            require(r.get('decoder_route')=='greedy_unconstrained' and r.get('mass_kind')=='exact_ctc_transcript_marginal','unsupported/forced decoder or score kind')
            require(valid_sha(em) and em==target,'mass must score exact emitted transcript token IDs')
        else:
            require(val is None and m is None and em is None and target is None,'baseline abstention cannot create candidate or score')
            require(r.get('decoder_route') is None and r.get('mass_kind') is None,'abstention decoder/score must be null')
        out.append((r,ids[h]['creator_player_group']))
    require(seen==roles[role],'incomplete frozen row coverage')
    return out
def outcome(r,accept):
    v=r['reference_visibility']
    if v=='readable':
        if not accept:return 'readable_withheld'
        return 'readable_correct' if r['candidate_value']==r['reference_value'] else 'readable_incorrect'
    return v+'_accepted' if accept else v+'_withheld'
def metrics(rows,threshold):
    c=collections.Counter();group=collections.defaultdict(collections.Counter)
    for r,g in rows:
        accept=threshold is not None and r['baseline_admitted'] and r['ctc_exact_string_mass']>=threshold
        k=outcome(r,accept);c[k]+=1;group[g][k]+=1
    keys=('readable_correct','readable_incorrect','readable_withheld','hidden_accepted','hidden_withheld','unknown_accepted','unknown_withheld')
    c={k:c[k] for k in keys};correct=c['readable_correct'];bad=c['readable_incorrect']+c['hidden_accepted'];scored=correct+bad
    total_accepted=scored+c['unknown_accepted'];readable=correct+c['readable_incorrect']+c['readable_withheld']
    gc=[a['readable_correct']+a['readable_incorrect']+a['hidden_accepted']+a['unknown_accepted'] for a in group.values()]
    ga=sum(x>0 for x in gc);mx=max(gc,default=0)
    return {'counts':c,'known_accepted':scored,'all_accepted':total_accepted,'readable_total':readable,'readable_correct_fraction':correct/readable if readable else None,'known_precision':correct/scored if scored else None,'known_observed_risk':bad/scored if scored else None,'creator_group_count':len(group),'accepting_creator_group_count':ga,'max_accept_creator_fraction':mx/total_accepted if total_accepted else None,'accepted_count_histogram_anonymous':dict(sorted(collections.Counter(gc).items()))}
def bin_index(x,edges):
    return next(i for i in range(len(edges)-1) if edges[i]<=x and (x<edges[i+1] or i==len(edges)-2 and x<=edges[i+1]))
def reliability_fit(rows,edges):
    c=[collections.Counter() for _ in range(len(edges)-1)]
    for r,_ in rows:
        if not r['baseline_admitted']:continue
        k=outcome(r,True);n=c[bin_index(r['ctc_exact_string_mass'],edges)]
        n['unknown_reference']+=int(k=='unknown_accepted')
        n['known_correct']+=int(k=='readable_correct')
        n['known_incorrect']+=int(k in ('readable_incorrect','hidden_accepted'))
    out=[]
    for i,n in enumerate(c):
        t=n['known_correct']+n['known_incorrect']
        out.append(dict(low=edges[i],high=edges[i+1],known_count=t,correct_count=n['known_correct'],incorrect_count=n['known_incorrect'],unknown_reference_count=n['unknown_reference'],empirical_correct_fraction=n['known_correct']/t if t else None))
    return out
def reliability_eval(rows,edges,bins):
    b=[collections.Counter() for _ in bins];sq=0.;covered=0;unknown_bin=0;unknown_ref=0
    for r,_ in rows:
        if not r['baseline_admitted']:continue
        k=outcome(r,True)
        if k=='unknown_accepted':unknown_ref+=1;continue
        i=bin_index(r['ctc_exact_string_mass'],edges);truth=float(k=='readable_correct')
        b[i]['known_count']+=1;b[i]['correct_count']+=int(truth)
        prob=bins[i]['empirical_correct_fraction']
        if prob is None:unknown_bin+=1;continue
        covered+=1;sq+=(prob-truth)**2
    out=[];ece=0.
    for i,n in enumerate(b):
        count=n['known_count'];actual=n['correct_count']/count if count else None;pred=bins[i]['empirical_correct_fraction']
        if actual is not None and pred is not None:ece+=count*abs(pred-actual)
        out.append(dict(low=edges[i],high=edges[i+1],known_evaluation_count=count,empirical_evaluation_correct_fraction=actual,frozen_calibration_correct_fraction=pred))
    return {'bins':out,'frozen_map_evaluated_known_rows':covered,'known_rows_with_empty_calibration_bin':unknown_bin,'unknown_reference_admitted_baseline_rows':unknown_ref,'frozen_map_brier':sq/covered if covered else None,'frozen_map_ece':ece/covered if covered else None}
def fit(p,inv,cal,plan_sha,cal_sha):
    require(valid_sha(plan_sha) and cal_sha==p['calibration_rows_sha256'],'fit byte digest bindings mismatch')
    rows=rows_validate(p,inv,cal,'calibration');pol=p['policy'];eligible=[];grid=[]
    for t in pol['threshold_grid']:
        m=metrics(rows,t);c=m['counts']
        valid=(m['known_accepted']>=pol['min_accepts'] and m['known_observed_risk'] is not None and m['known_observed_risk']<=pol['max_observed_risk'] and m['accepting_creator_group_count']>=pol['min_accepting_creator_groups'] and m['max_accept_creator_fraction'] is not None and m['max_accept_creator_fraction']<=pol['max_accept_creator_fraction'] and c['hidden_accepted']==0 and c['unknown_accepted']==0)
        grid.append({'threshold':t,'eligible':valid,'calibration_only_metrics':m})
        if valid:eligible.append((c['readable_correct'],t))
    chosen=max(eligible)[1] if eligible else None
    return {'schema':SCHEMA,'shadow_only':True,'plan_sha256':plan_sha,'inventory_sha256':p['inventory_sha256'],'calibration_rows_sha256':cal_sha,'locked_evaluation_rows_sha256':p['locked_evaluation_rows_sha256'],'field':p['field'],'model_bindings':{k:p[k] for k in MODELS},'selection_status':'calibration_threshold_frozen' if chosen is not None else 'no_eligible_threshold_abstain_all','threshold':chosen,'calibration_grid':grid,'calibration_bin_map':reliability_fit(rows,pol['probability_bin_edges'])}
def score(p,inv,lock,ev,plan_sha):
    require(lock.get('schema')==SCHEMA and lock.get('shadow_only') is True,'not a shadow lock')
    require(lock.get('plan_sha256')==plan_sha and lock.get('inventory_sha256')==p['inventory_sha256'] and lock.get('calibration_rows_sha256')==p['calibration_rows_sha256'] and lock.get('locked_evaluation_rows_sha256')==p['locked_evaluation_rows_sha256'],'lock hash bindings mismatch')
    require(lock.get('field')==p['field'] and lock.get('model_bindings')=={k:p[k] for k in MODELS},'lock model/field mismatch')
    t=lock.get('threshold');pol=p['policy'];require((t is None and lock.get('selection_status')=='no_eligible_threshold_abstain_all') or (finite01(t) and t in pol['threshold_grid'] and lock.get('selection_status')=='calibration_threshold_frozen'),'unknown locked threshold')
    bins=lock.get('calibration_bin_map');edges=pol['probability_bin_edges']
    require(isinstance(bins,list) and len(bins)==len(edges)-1,'invalid frozen bin map')
    for i,b in enumerate(bins):
        require(b.get('low')==edges[i] and b.get('high')==edges[i+1],'bin map edge mismatch')
        q=b.get('empirical_correct_fraction');require(q is None or finite01(q),'invalid frozen bin probability')
    rows=rows_validate(p,inv,ev,'locked_evaluation')
    return {'schema':SCHEMA,'shadow_only':True,'qualification_claim':False,'selection_status':lock['selection_status'],'locked_threshold':t,'evaluation_baseline':metrics(rows,0),'evaluation_shadow':metrics(rows,t),'reliability_only':reliability_eval(rows,edges,bins),'note':'Frozen calibration-bin fractions are empirical descriptive estimates on previously disjoint source groups, not CTC probability or qualification.'}
def write_exclusive(path,obj):
    b=(json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    return hash_bytes(b)
def main():
    a=argparse.ArgumentParser();a.add_argument('action',choices=('fit','score'));a.add_argument('--plan',required=True);a.add_argument('--expected-plan-sha256',required=True);a.add_argument('--inventory',required=True);a.add_argument('--inventory-review',required=True);a.add_argument('--rows',required=True);a.add_argument('--out',required=True);a.add_argument('--lock');a.add_argument('--expected-lock-sha256');x=a.parse_args()
    p=read_pinned(x.plan,x.expected_plan_sha256);plan_validate(p);inv=read_pinned(x.inventory,p['inventory_sha256']);inventory_validate(p,inv)
    review=read_pinned(x.inventory_review,p['inventory_review_sha256']);review_validate(p,inv,review)
    if x.action=='fit':
        require(x.lock is None and x.expected_lock_sha256 is None,'fit must not receive evaluation lock');cal=read_pinned(x.rows,p['calibration_rows_sha256']);out=fit(p,inv,cal,x.expected_plan_sha256,p['calibration_rows_sha256'])
    else:
        require(x.lock and x.expected_lock_sha256,'independently recorded lock hash required')
        lock=read_pinned(x.lock,x.expected_lock_sha256);ev=read_pinned(x.rows,p['locked_evaluation_rows_sha256']);out=score(p,inv,lock,ev,x.expected_plan_sha256)
    print(write_exclusive(x.out,out))
if __name__=='__main__':main()
