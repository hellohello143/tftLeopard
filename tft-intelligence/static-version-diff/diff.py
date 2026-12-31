"""Exact provider-ID aggregate change census; no nearest patch or gameplay joins."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,sqlite3
ROOT=Path(__file__).resolve().parents[2]
PATHS={
'tft-vision-next/text-stockpile/riot-static.sqlite':'d829164b99c1c73fdfbc5ae63f990a1ae93864e535fc88248803de518ed60264',
'tft-intelligence/reference/riot_static/manifest.json':'d7a6a7a590c86613e45de0fe960a4eb5a104f4f2a5d4264f16df906fff843fd3',
'tft-intelligence/reference/riot_static/entities.jsonl':'a4d0f817ebdc3da9fb8c99cb037a4c7b95c5a6e508c0392613d30a6a9e03e3cf',
'tft-intelligence/workstreams/items/items_manifest.json':'9c539091b8b5995c1737abe31a24e06ceca290ea58886e95459f002f4c7d31be',
'tft-intelligence/workstreams/items/riot_items.jsonl':'2063bbab6295af231cbdfb09392d4c41401a094e250bf7ddfef9060398046110'}
VERSIONS=tuple(f'16.{i}.1' for i in range(1,25)); CURRENT=VERSIONS[-1]
KINDS=('champion','item','trait')
FIELDS={k:{'provider_key':str,'name':str,**({'cost':int,'tier':int} if k=='champion' else {})} for k in KINDS}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(2**20),b''):h.update(b)
    return h.hexdigest()
def url(v,k):return f'https://ddragon.leagueoflegends.com/cdn/{v}/data/en_US/tft-{k}.json'
def pairs(items):
    a={}
    for k,v in items:
        require(k not in a,'duplicate JSON key');a[k]=v
    return a
def parse(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def field(row,k,typ):
    if k not in row:return 'missing',None
    v=row[k]
    if v is None:return 'null',None
    if type(v) is not typ:return 'invalid_type',None
    if typ is str and not v.strip():return 'invalid_value',None
    return 'present',v
def indices(rows):
    by=defaultdict(list);invalid=0
    for row in rows:
        s,v=field(row,'provider_id',str)
        if s!='present':invalid+=1
        else:by[v].append(row)
    return by,invalid
def diff(a,b,kind):
    if a is None or b is None:return {'status':'exact_snapshot_unavailable','left_rows':None if a is None else len(a),'right_rows':None if b is None else len(b),'counts':None}
    left,li=indices(a);right,ri=indices(b);dup={k for k in left if len(left[k])!=1}|{k for k in right if len(right[k])!=1}
    both=set(left)&set(right); strict=both-dup
    old_only=set(left)-set(right);new_only=set(right)-set(left)
    fc={f:Counter() for f in FIELDS[kind]};anychange=0;fully_known_equal=0
    for i in strict:
        x,y=left[i][0],right[i][0];change=False;unknown=False
        for f,typ in FIELDS[kind].items():
            sa,va=field(x,f,typ);sb,vb=field(y,f,typ)
            st=('equal' if va==vb else 'different') if sa==sb=='present' else 'unknown_'+sa+'__'+sb
            fc[f][st]+=1;change|=st=='different';unknown|=st.startswith('unknown')
        anychange+=change;fully_known_equal+=not change and not unknown
    # Incomplete ID namespace can hide actual matches; suppress definitive absence counts.
    trusted_absence=(li==ri==0)
    return {'status':'static_provider_reference_only','left_rows':len(a),'right_rows':len(b),
       'counts':{'exact_id_pairs_unambiguous':len(strict),'ambiguous_id_keys':len(dup),'invalid_left_id_rows':li,'invalid_right_id_rows':ri,
        'left_only_provider_ids':len(old_only-dup) if trusted_absence else None,
        'right_only_provider_ids':len(new_only-dup) if trusted_absence else None,
        'pairs_with_any_observed_field_difference':anychange,'fully_known_equal_pairs':fully_known_equal,
        'pairs_with_no_observed_difference_but_unknown_field':len(strict)-anychange-fully_known_equal,
        'field_comparisons':{f:dict(c) for f,c in fc.items()}}}
def load(root=ROOT):
    for p,h in PATHS.items():
        f=root/p;require(f.is_file() and not f.is_symlink() and sha(f)==h,'input changed: '+p)
    hist=root/next(iter(PATHS));wal=Path(str(hist)+'-wal');require(not wal.exists() or wal.stat().st_size==0,'historical WAL is not empty')
    snapshots={};source_counts={}
    con=sqlite3.connect(hist.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    con.execute('pragma temp_store=memory'); con.execute('pragma query_only=on')
    versions={r[0] for r in con.execute('select version from version_catalog')};require(set(VERSIONS)<=versions,'missing required version-list metadata')
    for v in VERSIONS[:-1]:
      for k in KINDS:
        st=con.execute('select url,sha256,provider_version,status,n_rows from sources where version=? and kind=?',(v,k)).fetchall()
        if len(st)!=1 or st[0][3]!='ok':snapshots[v,k]=None;source_counts[v,k]='exact_snapshot_unavailable';continue
        u,d,pv,_,n=st[0];require(u==url(v,k) and pv==v and len(d)==64,'source provenance mismatch')
        rows=[]
        for key,i,name,raw,h,su in con.execute('select source_key,id,name,payload,payload_sha,source_url from entities where version=? and kind=?',(v,k)):
            require(hashlib.sha256(raw.encode()).hexdigest()==h and su==u,'row payload/source mismatch')
            row=parse(raw);require(row.get('id')==i and row.get('name')==name,'derived columns mismatch')
            rows.append(row|{'provider_id':i,'provider_key':key})
        require(len(rows)==n,'historical source row count mismatch');snapshots[v,k]=rows;source_counts[v,k]='historical_provider_rows'
    require(con.execute('select count(*) from sources where version=? and kind in (?,?,?)',(CURRENT,*KINDS)).fetchone()[0]==0,'current historical source ownership changed')
    con.close()
    ref=root/'tft-intelligence/reference/riot_static';m=parse((ref/'manifest.json').read_bytes());allrows=[parse(l) for l in (ref/'entities.jsonl').read_bytes().splitlines()]
    require(len(allrows)==m['row_count'],'derived reference count mismatch')
    for k in ('champion','trait'):
        ss=[s for s in m['sources'] if s['cdn_version']==CURRENT and s['kind']==k];require(len(ss)==1,'ambiguous current reference')
        s=ss[0];require(s['provider_reported_version']==CURRENT and s['url']==url(CURRENT,k),'current source version mismatch')
        rows=[r for r in allrows if r.get('cdn_version')==CURRENT and r.get('kind')==k]
        require(len(rows)==s['rows'] and all(r.get('provider_reported_version')==CURRENT and r['locale']=='en_US' and r['source_url']==s['url'] and r['source_sha256']==s['sha256'] for r in rows),'current derived provenance mismatch')
        snapshots[CURRENT,k]=rows;source_counts[CURRENT,k]='current_reference_derived_rows'
    items=root/'tft-intelligence/workstreams/items';im=parse((items/'items_manifest.json').read_bytes())
    ss=[s for s in im['sources'] if s.get('source_id')=='dd:'+CURRENT];require(len(ss)==1,'ambiguous current publisher item source')
    s=ss[0];require(s['locale']=='en_US' and s['version_path']==s['source_version_field']==CURRENT and s['url']==url(CURRENT,'item'),'current item source scope mismatch')
    mt=[t for t in im['tables'] if t['file']=='riot_items.jsonl'];require(len(mt)==1,'item table metadata absent')
    p=items/'riot_items.jsonl';require(mt[0]['sha256']==sha(p) and mt[0]['bytes']==p.stat().st_size,'derived item table pin mismatch')
    allitems=[parse(l) for l in p.read_bytes().splitlines()];require(len(allitems)==mt[0]['rows'],'derived item row count mismatch')
    rows=[]
    for r in allitems:
        if r.get('source_id')!='dd:'+CURRENT:continue
        row={}
        for a,b in [('provider_item_id','provider_id'),('source_key','provider_key'),('display_name','name')]:
            if a in r:row[b]=r[a]
        rows.append(row)
    require(rows,'current item table empty');snapshots[CURRENT,'item']=rows;source_counts[CURRENT,'item']='current_publisher_item_derived_rows'
    return snapshots,source_counts
def run():
    s,types=load(); transitions=[]
    for a,b in zip(VERSIONS,VERSIONS[1:]):
        transitions.append({'left':a,'right':b,'kinds':{k:diff(s[a,k],s[b,k],k) for k in KINDS}})
    return {'scope':'archived Data Dragon en_US exact provider IDs only; not live patch changes','locale':'en_US',
            'versions':list(VERSIONS),'snapshots':[{'version':v,'kind':k,'rows':None if s[v,k] is None else len(s[v,k]),'source':types[v,k]} for v in VERSIONS for k in KINDS],
            'adjacent_version_transitions':transitions,'live_patch_verified':False,
            'membership_change_semantics':'presence in archived endpoint, not game roster or mechanic change; no cross-locale mapping',
            'uncompared_fields':['images (historical raw vs current derived URL shape), item descriptions/stats, traits mechanics, other provider fields'],
            'snapshot_rights_cleared':False}
if __name__=='__main__':print(json.dumps(run(),indent=2))
