"""Read-only paired scalar audit on a frozen, conservatively connected cohort."""
import argparse
import hashlib
import json
import math
import random
import re
from collections import defaultdict
from pathlib import Path

PLAN='tftleopard-paired-component-plan/1'
GOLD='tftleopard-paired-scalar-gold/1'
TRACE='tftleopard-paired-scalar-trace/1'
LINKS=('asset_sha256','source_family','creator_group','capture_session','match_group','duplicate_family')
MAX_FRAMES=10000
MAX_COMPONENTS=512
FIELD_NAMES=('phase.round_raw','lobby.level','economy.gold')
MAX_FIELDS=len(FIELD_NAMES)
MAX_BYTES=64*1024*1024
SAMPLES=2000
MIN_COMPONENTS=10
SEED=20261231
STATUSES=('readable','hidden','unknown')
COUNTS=('readable','hidden','unknown','correct','wrong','abstain_readable','hidden_emitted','hidden_withheld','unknown_emitted','unknown_withheld')
METRICS={
    'exact_accuracy_readable':('correct','readable'),
    'coverage_readable':(('correct','wrong'),'readable'),
    'wrong_claim_rate_readable':('wrong','readable'),
    'selective_risk_readable':('wrong',('correct','wrong')),
    'hidden_claim_rate':('hidden_emitted','hidden'),
    'unknown_claim_rate_not_error':('unknown_emitted','unknown'),
}


def req(c,m):
    if not c:raise ValueError(m)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def sha(v):
    return type(v) is str and re.fullmatch('[a-f0-9]{64}',v) is not None


def token(v):
    return type(v) is str and re.fullmatch('[A-Za-z0-9_.:/+-]{1,180}',v) is not None and v.lower() not in (
        'unknown','unk','n/a','na','none','null','not_applicable','unverified','missing','unspecified','placeholder','?')


def literal(v):
    return type(v) is str and 0<len(v)<=1024 and bool(v.strip()) and not any(ord(c)<32 for c in v)


def shape(o,fields):
    req(type(o) is dict and set(o)==set(fields.split()),'unexpected record fields')


def local(path,expected):
    with Path(path).open('rb') as f:raw=f.read(MAX_BYTES+1)
    req(0<len(raw)<=MAX_BYTES and sha(expected) and digest(raw)==expected,'file digest or size mismatch')
    def pairs(p):
        out={}
        for k,v in p:req(k not in out,'duplicate JSON key');out[k]=v
        return out
    def invalid(x):raise ValueError('nonfinite JSON')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)


def validate_plan(p):
    shape(p,'schema scope origin ancestry_review_sha256 gold_sha256 baseline_model_manifest_sha256 candidate_model_manifest_sha256 fields frames extra_component_links')
    req(p['schema']==PLAN and p['scope']=='retrospective_paired_diagnostic_only' and p['origin'] in ('synthetic_fixture','adjudicated_local_diagnostic'),'unsupported cohort scope')
    req(all(sha(p[x]) for x in ('ancestry_review_sha256','gold_sha256','baseline_model_manifest_sha256','candidate_model_manifest_sha256')),'missing artifact commitments')
    req(p['baseline_model_manifest_sha256']!=p['candidate_model_manifest_sha256'],'arms must have distinct frozen model manifests')
    fs=p['fields'];rs=p['frames']
    req(type(fs) is list and 0<len(fs)<=MAX_FIELDS and all(type(x) is str and x in FIELD_NAMES for x in fs) and len(set(fs))==len(fs),'invalid fields')
    req(type(rs) is list and 0<len(rs)<=MAX_FRAMES,'invalid cohort size')
    rows={};rgb=set()
    for r in rs:
        shape(r,'source_sha256 decoded_rgb_sha256 asset_sha256 source_family creator_group capture_session match_group duplicate_family')
        h=r['source_sha256'];d=r['decoded_rgb_sha256']
        req(all(sha(r[k]) for k in ('source_sha256','decoded_rgb_sha256','asset_sha256')),'unbound source/asset/raster')
        req(h not in rows and d not in rgb,'duplicate exact source or decoded pixels; predeclare unique stills')
        req(all(token(r[x]) for x in LINKS[1:]),'missing/unknown dependency ancestry')
        rows[h]=r;rgb.add(d)
    extras=p['extra_component_links'];req(type(extras) is list and len(extras)<=5*len(rows),'invalid extra linkage count')
    for pair in extras:
        req(type(pair) is list and len(pair)==2 and all(sha(x) and x in rows for x in pair) and pair[0]!=pair[1],'invalid reviewed cross-component edge')
    return rows


def components(p,rows):
    parent={k:k for k in rows}
    def find(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]];k=parent[k]
        return k
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    prev={}
    for h,r in rows.items():
        for k in LINKS:
            v=(k,r[k])
            if v in prev:union(h,prev[v])
            else:prev[v]=h
    for a,b in p['extra_component_links']:union(a,b)
    return {k:find(k) for k in rows}


def validate_rows(doc,kind,ph,expected_model,keys):
    shape(doc,'schema plan_sha256 scope rows'+(' model_manifest_sha256' if kind==TRACE else ''))
    req(doc['schema']==kind and doc['plan_sha256']==ph and doc['scope']==('frozen_complete_scalar_predictions' if kind==TRACE else 'independent_complete_scalar_adjudication'),'wrong trace/gold scope')
    if kind==TRACE:req(doc['model_manifest_sha256']==expected_model,'wrong frozen arm')
    rs=doc['rows'];req(type(rs) is list and len(rs)==len(keys),'missing/extra paired opportunities')
    out={}
    for r in rs:
        shape(r,'source_sha256 field value'+(' status' if kind==GOLD else ''))
        req(sha(r['source_sha256']) and token(r['field']),'invalid row key')
        k=(r['source_sha256'],r['field']);v=r['value']
        req(k in keys and k not in out,'duplicate or unexpected paired opportunity')
        if kind==GOLD:
            s=r['status'];req(s in STATUSES and (literal(v) if s=='readable' else v is None),'invalid gold visibility/value')
            out[k]=(s,v)
        else:
            req(v is None or literal(v),'prediction must be exact literal or explicit null')
            out[k]=v
    return out


def counts(gold,pred):
    s,v=gold;a=[0]*len(COUNTS);a[COUNTS.index(s)]+=1
    m=('abstain_readable' if pred is None else 'correct' if v==pred else 'wrong') if s=='readable' else (s+'_withheld' if pred is None else s+'_emitted')
    a[COUNTS.index(m)]+=1
    return a


def add(a,b):
    return [x+y for x,y in zip(a,b)]


def total(groups):
    a,b=[0]*len(COUNTS),[0]*len(COUNTS)
    for c,d in groups:a=add(a,c);b=add(b,d)
    return a,b


def n(c,keys):
    if type(keys) is str:return c[COUNTS.index(keys)]
    return sum(c[COUNTS.index(k)] for k in keys)


def fraction(c,m):
    nu,de=METRICS[m];x,y=n(c,nu),n(c,de)
    return x/y if y else None


def diff(a,b):
    return b-a if a is not None and b is not None else None


def interval(values):
    values=sorted(x for x in values if x is not None)
    if not values:return None
    return [values[max(0,math.ceil(.025*len(values))-1)],values[math.ceil(.975*len(values))-1]]


def spread(values):
    ok=[x for x in values if x is not None]
    return {'minimum':min(ok) if ok else None,'maximum':max(ok) if ok else None,'defined':len(ok)}


def summarize(groups):
    a,b=total(groups);result={'baseline_counts':dict(zip(COUNTS,a)),'candidate_counts':dict(zip(COUNTS,b)),'groups':len(groups),'metrics':{}}
    # Same sampled component indices for BOTH arms; never resample individual rows.
    # Paired component equal effect requires both denominators defined for each component.
    support={}
    for m in METRICS:
        pairs=[(fraction(c,m),fraction(d,m)) for c,d in groups]
        valid=[(c,d) for c,d in pairs if c is not None and d is not None]
        dd=[d-c for c,d in valid]
        pa,pb=fraction(a,m),fraction(b,m)
        ma=sum(c for c,d in valid)/len(valid) if valid else None
        mb=sum(d for c,d in valid)/len(valid) if valid else None
        dp=diff(pa,pb);dm=diff(ma,mb)
        # LOO pooled recomputes totals; LOO group-equal only uses supported pairs.
        lp=[];lm=[];sum_dd=sum(dd)
        for i,(c,d) in enumerate(groups):
            ap=[u-v for u,v in zip(a,c)];bp=[u-v for u,v in zip(b,d)]
            lp.append(diff(fraction(ap,m),fraction(bp,m)))
            v=pairs[i];dlt=diff(*v)
            rem=len(dd)-(dlt is not None)
            lm.append((sum_dd-(dlt or 0))/rem if rem else None)
        rec={'pooled':{'baseline':pa,'candidate':pb,'delta_candidate_minus_baseline':dp,'leave_one_component_out_delta':spread(lp)},
             'component_equal_on_common_defined_groups':{'baseline':ma,'candidate':mb,'delta_candidate_minus_baseline':dm,'defined_components':len(valid),
             'leave_one_component_out_delta':spread(lm)},
             'paired_bootstrap':{'interpretation':'descriptive resampling variability; not population confidence or qualification','resamples':0,
             'pooled_delta_percentiles':None,'component_equal_delta_percentiles':None,'pooled_defined_resamples':0,'component_equal_defined_resamples':0}}
        if len(valid)>=MIN_COMPONENTS:
            support[m]=pairs
        result['metrics'][m]=rec
    if support:
        pool={m:[] for m in support};macro={m:[] for m in support};n_groups=len(groups)
        rng=random.Random(SEED)
        for _ in range(SAMPLES):
            ids=[rng.randrange(n_groups) for _ in range(n_groups)]
            aa,bb=total(groups[j] for j in ids)
            for m,pairs in support.items():
                pool[m].append(diff(fraction(aa,m),fraction(bb,m)))
                ds=[diff(*pairs[j]) for j in ids]
                valid=[d for d in ds if d is not None]
                macro[m].append(sum(valid)/len(valid) if valid else None)
        for m in support:
            z=result['metrics'][m]['paired_bootstrap'];z['resamples']=SAMPLES
            for name,arr in [('pooled',pool[m]),('component_equal',macro[m])]:
                nn=sum(x is not None for x in arr);z[name+'_defined_resamples']=nn
                if nn>=.95*SAMPLES:z[name+'_delta_percentiles']=interval(arr)
    return result


def compare(p,gold,prior,after,ph):
    rows=validate_plan(p);group=components(p,rows)
    keys={(h,f) for h in rows for f in p['fields']}
    g=validate_rows(gold,GOLD,ph,None,keys)
    a=validate_rows(prior,TRACE,ph,p['baseline_model_manifest_sha256'],keys)
    z=validate_rows(after,TRACE,ph,p['candidate_model_manifest_sha256'],keys)
    groups=sorted(set(group.values()));sizes=defaultdict(int)
    req(len(groups)<=MAX_COMPONENTS,'too many dependency components for this bounded local audit')
    for h in rows:sizes[group[h]]+=1
    by={(f,c):[[0]*len(COUNTS),[0]*len(COUNTS)] for f in p['fields'] for c in groups}
    for h,f in keys:
        pair=by[f,group[h]];k=h,f
        pair[0]=add(pair[0],counts(g[k],a[k]));pair[1]=add(pair[1],counts(g[k],z[k]))
    overall=[total(by[f,c] for f in p['fields']) for c in groups]
    return {'schema':'tftleopard-paired-component-audit/1','scope':'retrospective_paired_diagnostic_only','origin':p['origin'],
            'qualification_claimed':False,'population_generalization_claimed':False,'caller_attested_complete_ancestry_and_visible_truth':True,
            'frames':len(rows),'field_opportunities':len(keys),'components':len(groups),'largest_component_frames':max(sizes.values()),
            'largest_component_share':max(sizes.values())/len(rows),'bootstrap_seed':SEED,'minimum_common_defined_components_for_resampling':MIN_COMPONENTS,
            'overall':summarize(overall),'fields':{f:summarize([by[f,c] for c in groups]) for f in p['fields']}}


def run(plan,plan_sha,gold,baseline,baseline_sha,candidate,candidate_sha):
    p=local(plan,plan_sha);validate_plan(p)
    g=local(gold,p['gold_sha256']);a=local(baseline,baseline_sha);z=local(candidate,candidate_sha)
    # Gold predates the plan pin. Bind gold via a noncircular cohort commitment:
    # Gold's plan_sha256 is SHA-256 of canonical plan without the gold digest.
    gp=digest(json.dumps({k:v for k,v in p.items() if k!='gold_sha256'},sort_keys=True,separators=(',',':'),allow_nan=False).encode())
    req(type(g) is dict and g.get('plan_sha256')==gp,'gold does not bind predeclared cohort')
    # Internal validated joined representation; never written back to originals.
    g=g|{'plan_sha256':plan_sha}
    report=compare(p,g,a,z,plan_sha)
    return {'plan_sha256':plan_sha,'gold_sha256':p['gold_sha256'],'baseline_trace_sha256':baseline_sha,'candidate_trace_sha256':candidate_sha,**report}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('plan','gold','baseline','candidate'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('plan-sha','baseline-sha','candidate-sha'):p.add_argument('--'+k,required=True)
    print(json.dumps(run(**vars(p.parse_args())),indent=2))
