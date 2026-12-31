"""Immutable scalar benchmark revision audit, private local receipts, no model execution."""
from pathlib import Path,PurePosixPath
import argparse,collections,hashlib,json,os,re
import evaluator as ev
HERE=Path(__file__).resolve().parent
MAX=32*1024*1024
ROLE=('membership','labels','prediction_universe','predictions')
SCOPES=('generated_contract_fixture','authorized_private_diagnostic')
SPLITS=('generated_fixture','development_diagnostic','heldout_diagnostic','private_diagnostic')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return type(x) is str and bool(re.fullmatch('[0-9a-f]{64}',x))
def key(x):return type(x) is str and bool(re.fullmatch('[A-Za-z0-9_.:-]{1,128}',x)) and x not in ('.','..')
def canonical(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def pairs(items):
    d={}
    for k,v in items:need(k not in d,'duplicate JSON key');d[k]=v
    return d
def parse(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def exact(d,fields):need(type(d) is dict and set(d)==set(fields),'unexpected receipt keys')
def safe(root,path):
    need(type(path) is str and 0<len(path)<=512 and '\\' not in path,'invalid receipt path')
    r=PurePosixPath(path);need(not r.is_absolute() and '..' not in r.parts and len(r.parts)>0,'unsafe receipt path')
    root=Path(root);p=root/path
    need(not any((root.joinpath(*r.parts[:i])).is_symlink() for i in range(1,len(r.parts)+1)),'symlink receipt path')
    need(p.is_file() and 0<p.stat().st_size<=MAX and p.resolve().is_relative_to(root.resolve()),'missing or oversize receipt')
    return p
def read(root,pin):
    exact(pin,('path','sha256'));need(digest(pin['sha256']),'invalid digest')
    p=safe(root,pin['path']);b=p.read_bytes();need(sha(b)==pin['sha256'],'receipt bytes changed')
    return parse(b)
def opportunity_id(source_sha256,occurrence_id,field,value_type):
    return sha(canonical(dict(source_sha256=source_sha256,occurrence_id=occurrence_id,field=field,value_type=value_type)))
def universe(d,scope):
    exact(d,('schema','scope','opportunities'));need(d['schema']=='scalar_benchmark_membership_v1' and d['scope']==scope and scope in SCOPES,'membership scope mismatch')
    need(type(d['opportunities']) is list and 1<=len(d['opportunities'])<=100000,'membership bound')
    out={};source_group={};group_split={}
    for r in d['opportunities']:
        exact(r,('opportunity_id','source_sha256','occurrence_id','field','value_type','group_id','split'))
        need(digest(r['source_sha256']) and key(r['occurrence_id']) and key(r['field']) and r['value_type'] in ev.TYPES and key(r['group_id']) and r['split'] in SPLITS,'invalid typed opportunity')
        need((scope=='generated_contract_fixture')==(r['split']=='generated_fixture'),'generated evidence split mismatch')
        i=opportunity_id(*(r[k] for k in ('source_sha256','occurrence_id','field','value_type')))
        need(i==r['opportunity_id'] and i not in out,'unstable/duplicate opportunity ID')
        need(source_group.setdefault(r['source_sha256'],r['group_id'])==r['group_id'],'same source assigned multiple groups')
        need(group_split.setdefault(r['group_id'],r['split'])==r['split'],'source group crosses splits')
        out[i]=r
    return out
def labels(d,m,sha_m,scope):
    exact(d,('schema','scope','membership_sha256','rows'));need(d['schema']=='scalar_benchmark_labels_v1' and d['scope']==scope and d['membership_sha256']==sha_m,'label membership mismatch')
    need(type(d['rows']) is list and len(d['rows'])==len(m),'incomplete labels')
    out={}
    for r in d['rows']:
        exact(r,('opportunity_id','status','value','evidence_sha256'));i=r['opportunity_id'];need(i in m and i not in out and r['status'] in ev.STATUSES,'invalid label membership/status')
        if r['status']=='readable':need(ev.typed(r['value'],m[i]['value_type']) and digest(r['evidence_sha256']),'readable literal/evidence digest required')
        else:need(r['value'] is None and (r['evidence_sha256'] is None or digest(r['evidence_sha256'])),'nonreadable must have null literal; evidence digest optional')
        out[i]=r
    return out
def predictions(d,u,sha_u,scope):
    exact(d,('schema','scope','prediction_universe_sha256','prediction_run_id','rows'));need(d['schema']=='scalar_benchmark_predictions_v1' and d['scope']==scope and d['prediction_universe_sha256']==sha_u and key(d['prediction_run_id']),'prediction universe mismatch')
    need(type(d['rows']) is list and len(d['rows'])<=len(u),'prediction row bound')
    out={}
    for r in d['rows']:
        exact(r,('opportunity_id','status','value'));i=r['opportunity_id']
        need(i in u and i not in out and r['status'] in ('candidate','abstain','unavailable'),'duplicate/out-of-universe prediction')
        need(ev.typed(r['value'],u[i]['value_type']) if r['status']=='candidate' else r['value'] is None,'invalid prediction literal')
        out[i]=r
    return out
def revision(root,pin):
    d=read(root,pin)
    exact(d,('schema','scope','revision_id','parent_revision_sha256','change_kind','change_reason','evaluator_sha256',*ROLE))
    need(d['schema']=='scalar_benchmark_revision_v1' and d['scope'] in SCOPES and key(d['revision_id']) and type(d['change_reason']) is str and 0<len(d['change_reason'].strip())<=500,'invalid revision metadata')
    need(d['evaluator_sha256']==sha((HERE/'evaluator.py').read_bytes()),'evaluator changed; use a separate audited metric revision')
    need(d['change_kind'] in ('baseline','label_or_membership_revision','prediction_run_revision','combined_revision') and ((d['parent_revision_sha256'] is None and d['change_kind']=='baseline') or (digest(d['parent_revision_sha256']) and d['change_kind']!='baseline')),'invalid revision ancestry')
    s=d['scope'];m=universe(read(root,d['membership']),s);u=universe(read(root,d['prediction_universe']),s)
    l=labels(read(root,d['labels']),m,d['membership']['sha256'],s)
    raw_predictions=read(root,d['predictions']);p=predictions(raw_predictions,u,d['prediction_universe']['sha256'],s)
    for i in set(m)&set(u):need(m[i]==u[i],'membership opportunity provenance changed relative to prediction run')
    # Cross-file source/group/split consistency even for distinct opportunities.
    check_group_consistency([m,u])
    return d,m,l,u,p,raw_predictions['prediction_run_id']
def check_group_consistency(ms):
    sources={};splits={}
    for m in ms:
        for r in m.values():
            need(sources.setdefault(r['source_sha256'],r['group_id'])==r['group_id'],'source reassigned across revisions/universes')
            need(splits.setdefault(r['group_id'],r['split'])==r['split'],'source group migrated across splits')
def score_rows(ids,m,l,u,p):
    return {i:ev.classify(l[i],p.get(i),i in u,m[i]['value_type']) for i in ids}
def transitions(a,b):
    need(set(a)==set(b),'transition membership mismatch')
    c=collections.Counter((a[i],b[i]) for i in a)
    return [{'old':x,'new':y,'count':n} for (x,y),n in sorted(c.items())]
def pinned(d,k):return d[k]['sha256']
def audit(root,old_pin,new_pin):
    od,om,ol,ou,op,orun=revision(root,old_pin);nd,nm,nl,nu,np,nrun=revision(root,new_pin)
    need(nd['parent_revision_sha256']==old_pin['sha256'] and od['revision_id']!=nd['revision_id'] and od['scope']==nd['scope'] and nd['change_kind']!='baseline','not a direct child revision of the supplied baseline')
    same={k:pinned(od,k)==pinned(nd,k) for k in ROLE}
    same_preds=same['predictions'] and same['prediction_universe']
    same_labels=same['labels'] and same['membership']
    need((orun==nrun)==same_preds,'prediction-run ID reused for changed immutable bytes or inconsistent identical snapshot')
    kind=nd['change_kind']
    if kind=='label_or_membership_revision':need(same_preds and not same_labels,'label revision must preserve exact raw predictions and universe, and change labels/membership')
    elif kind=='prediction_run_revision':need(same_labels and not same_preds,'prediction revision must preserve exact reference labels and membership')
    else:need(not same_labels and not same_preds,'combined revision must explicitly change both axes')
    check_group_consistency([om,nm,ou,nu])
    seen={}
    for m in (om,nm,ou,nu):
        for i,r in m.items():
            need(seen.setdefault(i,r)==r,'stable opportunity metadata disagreement')
    common=set(om)&set(nm);both={i for i in common if ol[i]['status']==nl[i]['status']=='readable'}
    added=set(nm)-set(om);removed=set(om)-set(nm)
    # Four cells: fixed opportunity intersection × each label snapshot × each frozen prediction run.
    cells={};matrix_raw={}
    for name,ids in [('common_membership',common),('both_readable_common',both)]:
        matrix={}
        for lk,m,l in [('old_labels',om,ol),('new_labels',nm,nl)]:
            for pk,u,p in [('old_predictions',ou,op),('new_predictions',nu,np)]:
                k=lk+'__'+pk;matrix[k]=score_rows(ids,m,l,u,p)
        cells[name]={k:ev.summarize(v.values()) for k,v in matrix.items()}
        matrix_raw[name]=matrix
    c=matrix_raw['common_membership'];ownold=score_rows(om,om,ol,ou,op);ownnew=score_rows(nm,nm,nl,nu,np)
    status_transition=collections.Counter((ol[i]['status'],nl[i]['status']) for i in common)
    changed_values=sum(ol[i]['value']!=nl[i]['value'] or type(ol[i]['value']) is not type(nl[i]['value']) for i in both)
    return dict(schema='scalar_benchmark_revision_audit_v1',scope=od['scope'],old_revision_sha256=old_pin['sha256'],new_revision_sha256=new_pin['sha256'],
       change_kind=kind,evaluator_sha256=od['evaluator_sha256'],immutable_raw_predictions_reused=same_preds,
       same_artifact_digests=same,old_artifact_sha256={k:pinned(od,k) for k in ROLE},new_artifact_sha256={k:pinned(nd,k) for k in ROLE},
       membership={'old':len(om),'new':len(nm),'common':len(common),'added':len(added),'removed':len(removed),
                   'added_readable':sum(nl[i]['status']=='readable' for i in added),'removed_readable':sum(ol[i]['status']=='readable' for i in removed),'both_readable_common':len(both)},
       label_changes={'status_transitions':[{'old':x,'new':y,'count':n} for (x,y),n in sorted(status_transition.items())],
                      'both_readable_typed_literal_changes':changed_values,'common_evidence_digest_changes':sum(ol[i]['evidence_sha256']!=nl[i]['evidence_sha256'] for i in common)},
       full_own_revision={'old':ev.summarize(ownold.values()),'new':ev.summarize(ownnew.values())},
       paired_scoring_matrix=cells,
       paired_outcome_transitions={'label_change_fixed_old_predictions':transitions(c['old_labels__old_predictions'],c['new_labels__old_predictions']),
          'label_change_fixed_new_predictions':transitions(c['old_labels__new_predictions'],c['new_labels__new_predictions']),
          'prediction_change_fixed_old_labels':transitions(c['old_labels__old_predictions'],c['old_labels__new_predictions']),
          'prediction_change_fixed_new_labels':transitions(c['new_labels__old_predictions'],c['new_labels__new_predictions'])},
       no_raw_predictions_or_label_values_in_report=True,raw_evidence_file_bytes_rechecked=False,
       qualification=False,scope_warning='Nonreadable candidates are not known wrong; missing predictions within run scope remain misses; out-of-run-scope readable forces full-accuracy null. No model improvement from label changes alone.')
def write_exclusive(path,report):
    p=Path(path);need(p.parent.is_dir() and not p.parent.is_symlink() and p.parent.stat().st_mode&0o077==0,'owner-private output parent mode 0700 required')
    b=(json.dumps(report,indent=2,allow_nan=False)+'\n').encode()
    with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'wb') as f:f.write(b)
    return sha(b)
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--root',type=Path,required=True)
    for k in ('old','new'):ap.add_argument('--'+k,required=True);ap.add_argument('--'+k+'-sha',required=True)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--confirm-private-revision-audit',action='store_true',required=True);a=ap.parse_args()
    z=audit(a.root,{'path':a.old,'sha256':a.old_sha},{'path':a.new,'sha256':a.new_sha})
    print(json.dumps({'aggregate_sha256':write_exclusive(a.out,z),'qualification':False},indent=2))
