"""Exact local provider trait-locale parity, no network or live build inference."""
from collections import Counter
from pathlib import Path
import argparse, hashlib, json, sys
VERSION='16.24.1'
LOCALES=('en_US','ko_KR')
PINS={
 'en_US':'0f8886fd2209eb1219e67df793f7fcb8fa585b41e8d85433fe2ba6d3ccf3e439',
 'ko_KR':'3471810607a699273a1c7b6abc7b0572ab207a7b84075ffb064f2c6dfd5b355a'}
FILES={'en_US':'official-traits-16.24.1.json','ko_KR':'official-traits-ko_KR-16.24.1.json'}
ROOT=Path(__file__).resolve().parents[2]/'tft-vnext-train/current-set19-identity/private'
def require(ok,msg):
    if not ok: raise ValueError(msg)
def pairs(rows):
    out={}
    for k,v in rows:
        require(k not in out,'duplicate JSON key')
        out[k]=v
    return out
def parse(raw):
    x=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite JSON')))
    require(isinstance(x,dict) and x.get('type')=='tft-trait' and x.get('version')==VERSION and isinstance(x.get('data'),dict),'wrong provider endpoint/version')
    return x['data']
def load(root=ROOT):
    out={}
    for loc in LOCALES:
        p=root/FILES[loc]
        require(p.is_file() and not p.is_symlink() and p.stat().st_size<=2_000_000,'invalid file')
        b=p.read_bytes(); require(hashlib.sha256(b).hexdigest()==PINS[loc],'snapshot pin mismatch')
        out[loc]=parse(b)
    return out
def status(row,f):
    if not isinstance(row,dict):return 'invalid_row',None
    if f not in row:return 'missing',None
    x=row[f]
    if x is None:return 'null',None
    if f=='image':
        if type(x) is not dict:return 'invalid_type',None
        if set(x)!={'full','group'}:return 'invalid_value',None
        if any(type(v) is not str for v in x.values()):return 'invalid_type',None
        if not all(v.strip() for v in x.values()):return 'invalid_value',None
    elif type(x) is not str:return 'invalid_type',None
    elif not x.strip():return 'invalid_value',None
    return 'present',x
def audit(t):
    a,b=(t[l] for l in LOCALES)
    union=set(a)|set(b); shared=set(a)&set(b)
    attrs={f:Counter() for f in ('id','name','image')}
    per={l:{f:Counter() for f in attrs} for l in LOCALES}
    ids={}
    names={}
    for l,rows in t.items():
        for f in attrs:
            for r in rows.values():per[l][f][status(r,f)[0]]+=1
        ids[l]=Counter(status(r,'id')[1] for r in rows.values() if status(r,'id')[0]=='present')
        names[l]=Counter(status(r,'name')[1] for r in rows.values() if status(r,'name')[0]=='present')
    verified=set()
    for k in shared:
        for f in attrs:
            sa,va=status(a[k],f); sb,vb=status(b[k],f)
            attrs[f]['equal' if va==vb else 'different']+=1 if sa==sb=='present' else 0
            if sa!='present' or sb!='present':attrs[f]['unknown_due_to_'+sa+'__'+sb]+=1
        ok=all(status(a[k],f)[0]==status(b[k],f)[0]=='present' for f in attrs)
        if ok and a[k]['id']==b[k]['id']==k and ids[LOCALES[0]][k]==ids[LOCALES[1]][k]==1 and a[k]['image']==b[k]['image']:
            verified.add(k)
    return {
      'scope':'local static provider trait reference only; not live client/build/region/set membership',
      'version':VERSION,'locales':list(LOCALES),
      'snapshot_counts':{l:len(t[l]) for l in LOCALES},
      'provider_key_union':len(union),'shared_exact_keys':len(shared),
      'missing_keys':{l:len(union-set(t[l])) for l in LOCALES},
      'by_locale_field_status':{l:{f:dict(c) for f,c in fs.items()} for l,fs in per.items()},
      'cross_locale_field_status':{f:{k:v for k,v in c.items() if v} for f,c in attrs.items()},
      'duplicate_provider_ids':{l:sum(v>1 for v in ids[l].values()) for l in LOCALES},
      'duplicate_exact_names':{l:sum(v>1 for v in names[l].values()) for l in LOCALES},
      'bridge_verified_pairs':len(verified),'unverified_union_keys':len(union-verified),
      'live_build_verified':False,'rights_clearance_claimed':False},verified
def resolve(t,version,locale,kind,key_type,value):
    base={'version':version,'locale':locale,'kind':kind,'status':'unknown','provider_id':None,'target_name':None}
    if version!=VERSION or locale not in LOCALES or kind!='trait':return base|{'reason':'exact_snapshot_unavailable'}
    require(key_type in ('provider_id','provider_key','exact_local_name') and type(value) is str and value.strip(),'invalid typed query')
    target=LOCALES[1-LOCALES.index(locale)]; rows=t[locale]; _,verified=audit(t)
    if key_type=='provider_key':matches=[value] if value in rows else []
    else:
        f='id' if key_type=='provider_id' else 'name'
        matches=[k for k,r in rows.items() if status(r,f)==('present',value)]
        # A missing/invalid value elsewhere could hide another match; do not certify uniqueness.
        if any(status(r,f)[0]!='present' for r in rows.values()):return base|{'reason':'incomplete_namespace'}
    if not matches:return base|{'reason':'exact_key_not_present_in_archived_scope'}
    if len(matches)>1:return base|{'reason':'ambiguous_exact_match'}
    k=matches[0]
    if k not in verified:return base|{'reason':'cross_locale_pair_unverified'}
    # An explicitly requested exact local label must be unique; target label may not be.
    name=t[target][k]['name']
    collision=sum(status(r,'name')==('present',name) for r in t[target].values())!=1 or any(status(r,'name')[0]!='present' for r in t[target].values())
    return base|{'status':'verified_static_pair', 'provider_id':k,'target_locale':target,
                 'target_name':None if collision else name,'target_name_status':'ambiguous_or_incomplete' if collision else 'unique_exact_static_label',
                 'reason':None,'live_build_verified':False}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--query',action='store_true')
    args=ap.parse_args(); t=load()
    if args.query: print(json.dumps(resolve(t,**json.load(sys.stdin)),ensure_ascii=False,indent=2))
    else:print(json.dumps(audit(t)[0],indent=2))
