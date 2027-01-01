#!/usr/bin/env python3
"""Offline TFT ontology utilities. No dependencies, network, credentials or hidden state."""
import argparse, json, math, re, sys
from datetime import datetime
from pathlib import Path
from collections import Counter
from collections.abc import Mapping

HERE = Path(__file__).resolve().parent
CATALOG = [*json.loads((HERE/'fields.json').read_text())]
FIELDS = {x['field_id']: x for x in CATALOG}
CONTRACT = json.loads((HERE/'contract.json').read_text())
REQUIRED = {'id','field','subject','segment','pov','at_ms','evidence_until_ms','available_ms','method','status','value','evidence','synthetic'}
def _unique_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj: raise ValueError('duplicate JSON object key')
        obj[key]=value
    return obj

def _nonfinite_constant(_):
    raise ValueError('nonfinite JSON number')

def _finite_float(token):
    value=float(token)
    if not math.isfinite(value): raise ValueError('nonfinite JSON number')
    return value

def load(path):
    rows=[]
    with Path(path).open(encoding='utf8') as f:
        for line_no,line in enumerate(f,1):
            if not line.strip(): continue
            try:
                rows.append(json.loads(line,object_pairs_hook=_unique_object,
                                       parse_constant=_nonfinite_constant,parse_float=_finite_float))
            except (ValueError,RecursionError) as exc:
                raise ValueError(f'invalid observation JSONL on line {line_no}: {exc}') from exc
    return rows
def ok(s):
    return isinstance(s,str) and bool(s.strip())
def integer(x):
    return type(x) is int
def number(x):
    if type(x) not in (int,float): return False
    try: return math.isfinite(x)
    except OverflowError: return False
def nonnegint(x):
    return integer(x) and x>=0
def coords(x,n):
    return isinstance(x,list) and len(x)==n and all(number(v) and 0<=v<=1 for v in x)
def utc(x):
    if not isinstance(x,str):
        return False
    try:
        t=datetime.fromisoformat(x.replace("Z","+00:00"))
        return t.tzinfo is not None and 'T' in x and t.utcoffset() is not None
    except ValueError:
        return False
def value_ok(t,x):
    if t in {'id','str','enum','uri'}: return ok(x)
    if t=='sha': return ok(x) and bool(re.fullmatch('[a-f0-9]{64}',x))
    if t=='bool': return type(x) is bool
    if t=='int': return integer(x)
    if t=='num': return number(x)
    if t=='ms': return nonnegint(x)
    if t=='s': return number(x) and x>=0
    if t=='frac': return number(x) and 0<=x<=1
    if t=='array': return isinstance(x,list)
    if t=='ids': return isinstance(x,list) and all(ok(v) for v in x)
    if t=='utc': return utc(x)
    if t=='map': return isinstance(x,dict)
    if t=='interval': return isinstance(x,list) and len(x)==2 and all(nonnegint(v) for v in x) and x[0]<=x[1]
    if t=='box': return coords(x,4) and x[0]<x[2] and x[1]<x[3]
    if t=='point': return coords(x,2)
    raise ValueError(f'unknown catalog type {t}')
def validate(rows):
    errors=[]; seen=set(); byid={}
    for i,r in enumerate(rows,1):
        def err(reason): errors.append(f'{i}: {reason}')
        if not isinstance(r,dict): err('record not an object'); continue
        missing=REQUIRED-r.keys()
        if missing: err(f'missing {sorted(missing)}'); continue
        id_=r['id']
        if not all(ok(r[k]) for k in ('id','field','subject','segment','pov','method','status')): err('invalid string identifier'); continue
        if id_ in seen: err('duplicate observation id')
        seen.add(id_); byid[id_]=r
        f=FIELDS.get(r['field'])
        if not f: err('unknown catalog field'); continue
        if type(r['synthetic']) is not bool: err('synthetic must be a boolean')
        if any(not nonnegint(r[k]) for k in ('at_ms','evidence_until_ms','available_ms')): err('invalid media time'); continue
        if r['evidence_until_ms']>r['available_ms'] or r['at_ms']>r['available_ms']: err('availability precedes state or required evidence')
        if 'valid_until_ms' in r and (not nonnegint(r['valid_until_ms']) or r['valid_until_ms']<=r['at_ms']): err('invalid exclusive validity end')
        if r['method'] not in CONTRACT['modes']: err('unknown source method')
        if r['status'] not in CONTRACT['status']: err('unknown status')
        if not isinstance(r['evidence'],list) or not all(ok(x) for x in r['evidence']): err('evidence must be locator array')
        unresolved=r['status'] in {'unknown','conflict','out_of_scope'}
        if f['role']=='forbidden' and (not unresolved or r['value'] is not None): err('forbidden fact cannot be asserted')
        if unresolved:
            if r['missing_reason'] not in CONTRACT['null_reasons'] if 'missing_reason' in r else True: err('unknowns need a recognized missing reason')
            if r['value'] is not None: err('unknown/conflict/out_of_scope must have null value')
            if r['status']=='conflict' and (r.get('missing_reason')!='conflicting_evidence' or not r['evidence']): err('conflict must cite evidence and conflict reason')
        else:
            if not value_ok(f['type'],r['value']): err(f'expected {f["type"]}')
            if r.get('missing_reason') is not None: err('known value cannot have missing_reason')
            if not r['evidence']: err('known value requires source locator(s)')
            if r['method']=='unavailable': err('unavailable cannot produce a known value')
            if r['method']=='derived' and (r['status']!='derived' or not ok(r.get('derivation_version')) or not value_ok('ids',r.get('depends_on')) or not r.get('depends_on')): err('derived facts need status, algorithm revision and parent ids')
            if r['method']=='annotation' and (r['status']!='annotated' or not ok(r.get('rubric_version'))): err('annotation needs rubric revision')
            if r['status']=='derived' and r['method']!='derived': err('derived status must use derived method')
            if r['status']=='annotated' and r['method']!='annotation': err('annotated status must use annotation method')
            if f['domain']=='summary' and r['method']!='api': err('summary facts must be authorized postmatch API; use another domain for HUD')
            if r['method']=='api' and not utc(r.get('external_available_utc')): err('API fact requires known response availability timestamp')
        if 'confidence' in r and (not value_ok('frac',r['confidence']) or not ok(r.get('calibration_id'))): err('confidence requires [0,1] and calibration ID')
        if 'depends_on' in r and not value_ok('ids',r['depends_on']): err('depends_on must be an ID array')
    # Restrict dependency graph to one self-contained release bundle for this checker.
    edges={}
    for k,r in byid.items():
        deps=r.get('depends_on',[])
        if not isinstance(deps,list) or not all(ok(x) for x in deps): continue
        edges[k]=deps
        for d in deps:
            if d not in byid: errors.append(f'{k}: missing parent {d}'); continue
            p=byid[d]
            if r.get('method')=='derived' and (p.get('segment')!=r['segment'] or p.get('pov')!=r['pov']): errors.append(f'{k}: cross-view dependency requires an explicitly aligned bridge outside this checker')
            if nonnegint(p.get('available_ms')) and nonnegint(r.get('available_ms')) and p['available_ms']>r['available_ms']: errors.append(f'{k}: parent available later')
            if p.get('synthetic') is not r.get('synthetic'): errors.append(f'{k}: real and synthetic evidence mixed')
    # iterative topological traversal to avoid recursion limits on long streams
    from collections import defaultdict, deque
    dependents=defaultdict(list); indegree={n:0 for n in edges}
    for n,ds in edges.items():
        for d in ds:
            if d in edges:
                dependents[d].append(n); indegree[n]+=1
    q=deque(n for n,v in indegree.items() if v==0); visited=0
    while q:
        n=q.popleft(); visited+=1
        for nxt in dependents[n]:
            indegree[nxt]-=1
            if not indegree[nxt]: q.append(nxt)
    if visited!=len(edges): errors.append('cycle in observation dependencies')
    return errors

def history(rows,segment,pov,cutoff,include_synthetic=False):
    """Return eligible historical observations, NOT a reconstructed current state."""
    problems=validate(rows)
    if problems: raise ValueError('; '.join(problems))
    ordered=sorted(rows,key=lambda x:(x['available_ms'],x['at_ms'],x['id']))
    eligible={r['id'] for r in ordered if r['segment']==segment and r['pov']==pov
              and r['available_ms']<=cutoff and (include_synthetic or not r['synthetic'])
              and r['method'] not in {'api','unavailable'} and FIELDS[r['field']]['role']=='input'
              and r['status'] not in {'unknown','out_of_scope','conflict'}}
    # Taint is transitive: no derived input may borrow target, cross-POV or audit evidence.
    byid={r['id']:r for r in rows}
    from collections import defaultdict, deque
    descendants=defaultdict(list)
    for i in eligible:
        for d in byid[i].get('depends_on',[]): descendants[d].append(i)
    q=deque(i for i in eligible if any(d not in eligible for d in byid[i].get('depends_on',[])))
    while q:
        bad=q.popleft()
        if bad in eligible:
            eligible.remove(bad); q.extend(descendants[bad])
    return [r for r in ordered if r['id'] in eligible]
def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('find'); f.add_argument('query',nargs='?',default=''); f.add_argument('--domain'); f.add_argument('--role')
    v=sub.add_parser('validate'); v.add_argument('input')
    h=sub.add_parser('history');h.add_argument('input');h.add_argument('--segment',required=True);h.add_argument('--pov',required=True);h.add_argument('--cutoff-ms',type=int,required=True);h.add_argument('--include-synthetic',action='store_true')
    sub.add_parser('stats'); a=p.parse_args()
    if a.cmd=='stats':
        print(json.dumps({'fields':len(FIELDS),'domains':dict(Counter(x['domain'] for x in CATALOG)),'roles':dict(Counter(x['role'] for x in CATALOG))},indent=2))
    elif a.cmd=='find':
        for f in CATALOG:
            if all(term in (f['field_id']+' '+f['definition']).lower() for term in a.query.lower().split()) and (not a.domain or f['domain']==a.domain) and (not a.role or f['role']==a.role): print(json.dumps(f,ensure_ascii=False))
    else:
        try: rows=load(a.input)
        except (OSError,ValueError) as e: sys.exit(str(e))
        if a.cmd=='validate':
            errors=validate(rows); print(json.dumps({'records':len(rows),'errors':errors})); return int(bool(errors))
        if a.cutoff_ms<0: sys.exit('cutoff cannot be negative')
        try: answer=history(rows,a.segment,a.pov,a.cutoff_ms,a.include_synthetic)
        except ValueError as e: sys.exit(str(e))
        for r in answer: print(json.dumps(r,ensure_ascii=False))
    return 0
if __name__=='__main__': sys.exit(main())

