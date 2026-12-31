"""Read-only, corpus-explicit terminal text stockpile queries. No network or joins to timelines.

Returns local bounded identifier-stripped payloads and archive/member digests,
never upstream locators/record numbers. Catalogs checks all four standalone
terminal exports. Provider revisions are not gameplay patch versions.
"""
from __future__ import annotations
import argparse,json,sqlite3,re,contextlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CORPORA={
 'ranked2020':{'file':'export-ranked2020.sqlite','region_mode':'unavailable','build_field':None,'patch_field':None,'fields':('traits_raw','units_raw','gameDuration','level','lastRound','ingameDuration'),'entity_mode':'exact_dictionary_key'},
 'ranked2022':{'file':'export-ranked2022.sqlite','region_mode':'source_filename_raw','build_field':'client_build_from_source_file','patch_field':None,'fields':('traits_raw','unit_values_raw','unit_item_fields_raw','augment_fields_raw','zero_fields','unmapped_nonempty_count','region_from_source_file','client_build_from_source_file'),'entity_mode':'exact_dictionary_key_and_explicit_zero_namespace'},
 'set4_2021':{'file':'export-set4_2021.sqlite','region_mode':'publisher_declared_euw_scope_only','build_field':None,'patch_field':'patch_version','fields':('level','units_raw','traits_raw','gold_left','last_round','time_in_game','total_dmg_to_players','players_eliminated','patch_version','chosen_unit','chosen_trait'),'entity_mode':'unavailable_no_array_alias_guess'},
 'set65_2022':{'file':'export-set65_2022.sqlite','region_mode':'unavailable','build_field':None,'patch_field':None,'fields':('level','units_raw','traits_raw','augments_raw'),'entity_mode':'unavailable_no_array_alias_guess'},
}
HASH=re.compile(r'^[0-9a-f]{64}$')
SCHEMA={'corpora':{'corpus','version','sha256','metadata_sha256','license_declared'},'completed_corpora':{'corpus'},'match_rows':{'corpus','group_no','placement_raw','payload_sha','payload'},'origins':{'corpus','group_no','placement_raw','payload_sha','file','record_no'},'source_files':{'corpus','file','member_sha256','rows_read','rows_accepted','rows_rejected'}}

def digest(x):return isinstance(x,str)and HASH.fullmatch(x)is not None
def tok(x):return isinstance(x,str)and 0<len(x)<=150 and not any(ord(c)<32 for c in x)
def bounded(x,lo,hi,label):
 if type(x)is not int or not lo<=x<=hi:raise ValueError(label+' outside allowed range')
 return x

def connect(path):
 p=Path(path).resolve()
 if not p.is_file():raise FileNotFoundError('local standalone export missing')
 mode='mode=ro' if p.with_name(p.name+'-wal').exists() else 'mode=ro&immutable=1'
 c=sqlite3.connect(p.as_uri()+'?'+mode,uri=True);c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON')
 for table,required in SCHEMA.items():
  names={r['name']for r in c.execute(f'PRAGMA table_info({table})')}
  if not required<=names:c.close();raise ValueError('not a compatible terminal export: '+table)
 return c

def catalog(c,corpus):
 if corpus not in CORPORA:raise ValueError('explicit supported terminal corpus required')
 r=c.execute('SELECT corpus,version,sha256,metadata_sha256,license_declared FROM corpora WHERE corpus=?',(corpus,)).fetchone()
 if r is None:return {'corpus':corpus,'status':'corpus_not_in_export','capabilities':CORPORA[corpus]|{'file':None}}
 if type(r['version'])is not int or r['version']<=0 or not digest(r['sha256'])or not digest(r['metadata_sha256']):raise ValueError('invalid corpus metadata digests/revision')
 done=bool(c.execute('SELECT 1 FROM completed_corpora WHERE corpus=?',(corpus,)).fetchone());s=c.execute('SELECT count(*) members,coalesce(sum(rows_read),0) source_rows_read,coalesce(sum(rows_accepted),0) source_rows_accepted,coalesce(sum(rows_rejected),0) source_rows_rejected FROM source_files WHERE corpus=?',(corpus,)).fetchone()
 cap={k:v for k,v in CORPORA[corpus].items()if k!='file'}
 return {'corpus':corpus,'status':'completed'if done else 'not_completed','publisher_dataset_revision':r['version'],'archive_sha256':r['sha256'],'publisher_metadata_sha256':r['metadata_sha256'],'publisher_declared_license':r['license_declared'],'source_member_summary':dict(s),'capabilities':cap,'scope':'Historical terminal snapshots only; raw regional/build/patch labels where available, no verified gameplay frame time or cross-corpus alias.'}

def catalogs(root,*,corpus=None,revision=None,requires=None):
 root=Path(root);names=[corpus]if corpus is not None else list(CORPORA);out=[]
 if revision is not None:bounded(revision,1,100_000,'publisher revision')
 for k in names:
  cap=CORPORA[k]
  if requires=='region'and cap['region_mode']=='unavailable' or requires=='build'and cap['build_field']is None or requires=='patch'and cap['patch_field']is None or requires=='entity'and cap['entity_mode'].startswith('unavailable'):continue
  p=root/cap['file']
  if not p.is_file():out.append({'corpus':k,'status':'local_export_unavailable','capabilities':{a:b for a,b in cap.items()if a!='file'}});continue
  with contextlib.closing(connect(p))as c:z=catalog(c,k)
  if revision is not None and z.get('publisher_dataset_revision')!=revision:continue
  out.append(z)
 return {'catalogs':out,'scope':'All four supported terminal standalone export descriptors; metadata-only source member totals, not independent match counts. No raw source paths or payload rows.'}

def source_scope(c,corpus,revision,region,build,patch):
 meta=catalog(c,corpus)
 if meta['status']!='completed':raise ValueError('explicit corpus must exist and be completed in selected export')
 if revision is not None and bounded(revision,1,100_000,'publisher revision')!=meta['publisher_dataset_revision']:raise ValueError('requested publisher dataset revision differs')
 cap=CORPORA[corpus];sql=[];params=[];scope={'publisher_dataset_revision':meta['publisher_dataset_revision'],'region':region,'build':build,'patch':patch}
 if region is not None:
  if not tok(region):raise ValueError('invalid region token')
  if cap['region_mode']=='unavailable':raise ValueError('region unavailable for this corpus; do not infer it')
  if cap['region_mode']=='publisher_declared_euw_scope_only':
   if region.casefold()!='euw':raise ValueError('corpus declares EUW source scope only; no per-row region proof')
   scope['region_scope']='publisher_declared_corpus_scope_not_verified_match_region'
  else:sql.append("json_extract(r.payload,'$.region_from_source_file')=?");params.append(region);scope['region_scope']='source_filename_raw_only'
 if build is not None:
  if not tok(build)or cap['build_field']is None:raise ValueError('source client build unavailable/unsupported for this corpus')
  sql.append("json_extract(r.payload,'$.client_build_from_source_file')=?");params.append(build);scope['build_scope']='source_filename_raw_only'
 if patch is not None:
  if not tok(patch)or cap['patch_field']is None:raise ValueError('raw patch field unavailable/unsupported for this corpus')
  sql.append("json_extract(r.payload,'$.patch_version')=?");params.append(patch);scope['patch_scope']='source_reported_raw_not_verified_build'
 return meta,scope,sql,params

def group_pred(complete_only,clean):
 if complete_only:
  return ["EXISTS (SELECT 1 FROM match_rows g WHERE g.corpus=r.corpus AND g.group_no=r.group_no GROUP BY g.corpus,g.group_no HAVING count(*)=8 AND count(DISTINCT placement_raw)=8 AND min(placement_raw)=1 AND max(placement_raw)=8 AND sum(CASE WHEN typeof(placement_raw)='integer' AND placement_raw BETWEEN 1 AND 8 THEN 1 ELSE 0 END)=8)"]
 if clean:return ["EXISTS (SELECT 1 FROM match_rows g WHERE g.corpus=r.corpus AND g.group_no=r.group_no GROUP BY g.corpus,g.group_no HAVING count(*)=count(DISTINCT placement_raw))"]
 return []

def entity_filter(corpus,kind,entity):
 if kind is None and entity is None:return [],[]
 if kind not in ('unit','trait')or not tok(entity):raise ValueError('exact namespace kind and ID required together')
 if corpus=='ranked2020':ns='units_raw'if kind=='unit'else 'traits_raw';return [f"EXISTS (SELECT 1 FROM json_each(r.payload,'$.{ns}') j WHERE j.key=?)"],[entity]
 if corpus=='ranked2022':
  if not re.fullmatch(r'TFT[0-9]+_[A-Za-z0-9_]+' if kind=='unit'else r'Set[0-9]+_[A-Za-z0-9_]+',entity):raise ValueError('ID does not match exact corpus namespace')
  ns='unit_values_raw'if kind=='unit'else 'traits_raw';return [f"(EXISTS (SELECT 1 FROM json_each(r.payload,'$.{ns}') j WHERE j.key=?) OR EXISTS (SELECT 1 FROM json_each(r.payload,'$.zero_fields') z WHERE z.value=?))"],[entity,entity]
 raise ValueError('exact nested entity adapter unavailable for this corpus; no alias guess')

def query_rows(c,corpus,*,action,group=None,placement=1,limit=20,offset=0,revision=None,region=None,build=None,patch=None,complete_only=False,entity_kind=None,entity_id=None):
 meta,scope,where,params=source_scope(c,corpus,revision,region,build,patch);where.insert(0,'r.corpus=?');params.insert(0,corpus)
 if action=='game':where.append('r.group_no=?');params.append(bounded(group,0,2_147_483_647,'provisional group'))
 elif action=='ranked':where.append('r.placement_raw=?');params.append(bounded(placement,1,8,'placement'))
 elif action=='coverage':where.append("typeof(r.placement_raw)='integer' AND r.placement_raw BETWEEN 1 AND 8")
 else:raise ValueError('unknown terminal query action')
 where.extend(group_pred(complete_only,action!='game'));ws,ps=entity_filter(corpus,entity_kind,entity_id);where.extend(ws);params.extend(ps)
 max_limit=50_000 if action=='coverage'else 200;bounded(limit,1,max_limit,'limit');bounded(offset,0,50_000,'offset')
 sql='SELECT r.corpus,r.group_no,r.placement_raw,r.payload_sha,r.payload FROM match_rows r WHERE '+' AND '.join(where)+' ORDER BY r.group_no,r.placement_raw,r.payload_sha LIMIT ? OFFSET ?'
 return meta,scope,c.execute(sql,(*params,limit,offset))

def row_provenance(c,r,meta):
 p=c.execute('SELECT count(*) n_origins FROM origins WHERE corpus=? AND group_no=? AND placement_raw=? AND payload_sha=?',(r['corpus'],r['group_no'],r['placement_raw'],r['payload_sha'])).fetchone()['n_origins']
 z=c.execute('SELECT s.member_sha256,count(*) origin_count FROM origins o LEFT JOIN source_files s ON s.corpus=o.corpus AND s.file=o.file WHERE o.corpus=? AND o.group_no=? AND o.placement_raw=? AND o.payload_sha=? GROUP BY s.member_sha256 ORDER BY s.member_sha256',(r['corpus'],r['group_no'],r['placement_raw'],r['payload_sha']));members=[];unbound=0
 for x in z:
  if digest(x['member_sha256']):members.append(dict(x))
  else:unbound+=x['origin_count']
 return {'archive_sha256':meta['archive_sha256'],'publisher_metadata_sha256':meta['publisher_metadata_sha256'],'member_digests':members,'origin_count':p,'unbound_origin_count':unbound,'status':'source_member_bound'if p>0 and unbound==0 else 'source_origin_unknown_or_partial','scope':'Archive/member digest provenance; no raw locator or row number; upstream bytes not re-fetched or independently revalidated.'}

def group_status(c,r):
 z=c.execute("SELECT count(*) n_variants,count(DISTINCT placement_raw) n_placements,min(placement_raw) min_placement,max(placement_raw) max_placement,sum(CASE WHEN typeof(placement_raw)='integer' AND placement_raw BETWEEN 1 AND 8 THEN 1 ELSE 0 END) legal_integer_placements FROM match_rows WHERE corpus=? AND group_no=?",(r['corpus'],r['group_no'])).fetchone();d=dict(z);d['has_conflict']=d['n_variants']>d['n_placements'];d['complete_legal_1_to_8']=d['n_variants']==8 and d['n_placements']==8 and d['min_placement']==1 and d['max_placement']==8 and d['legal_integer_placements']==8 and not d['has_conflict'];return d

def load_payload(r):
 if not digest(r['payload_sha'])or not isinstance(r['payload'],str):raise ValueError('invalid terminal payload digest/shape')
 # Ingestion canonical payload byte digest is retained with each variant.
 import hashlib
 if hashlib.sha256(r['payload'].encode()).hexdigest()!=r['payload_sha']:raise ValueError('terminal payload hash mismatch')
 def pairs(rows):
  out={}
  for k,v in rows:
   if k in out:raise ValueError('duplicate payload key')
   out[k]=v
  return out
 def constant(_):raise ValueError('nonfinite terminal value')
 p=json.loads(r['payload'],object_pairs_hook=pairs,parse_constant=constant)
 if not isinstance(p,dict)or not set(p)<=set(CORPORA[r['corpus']]['fields']):raise ValueError('terminal payload has unexpected/unmapped top-level keys')
 return p

def terminal_rows(c,corpus,**kw):
 meta,scope,rows=query_rows(c,corpus,**kw);out=[];groups={}
 for r in rows:
  p=load_payload(r);gid=r['group_no']
  if gid not in groups:groups[gid]=group_status(c,r)
  out.append({'corpus':corpus,'publisher_dataset_revision':meta['publisher_dataset_revision'],'provisional_group_no':gid,'placement_raw':r['placement_raw'],'terminal_payload_sha256':r['payload_sha'],'group':groups[gid],'terminal_payload':p,'provenance':row_provenance(c,r,meta),'decision_time_available':False})
 return {'corpus':corpus,'scope_filter':scope,'complete_only':kw.get('complete_only',False),'rows':out,'scope':'Bounded local terminal snapshot variants only; deterministic corpus/group/placement/payload order, group ordinal is not a match/player identity. No frame or live decision-time alignment.'}

def classify(payload,field):
 if field not in payload:return 'missing'
 v=payload[field]
 if v is None:return 'null'
 if type(v) in (int,float) and v==0:return 'explicit_numeric_zero'
 if type(v)is bool:return 'boolean'
 if type(v)is list and not v:return 'empty_list'
 if type(v)is dict and not v:return 'empty_object'
 if type(v)is str and not v:return 'empty_string'
 return 'other_present'

def coverage(c,corpus,fields,**kw):
 allowed=set(CORPORA[corpus]['fields'])
 if not fields or len(fields)!=len(set(fields))or not set(fields)<=allowed:raise ValueError('explicit distinct supported top-level fields required')
 meta,scope,rows=query_rows(c,corpus,action='coverage',**kw);bins=('missing','null','explicit_numeric_zero','boolean','empty_list','empty_object','empty_string','other_present');counts={f:{z:0 for z in bins}for f in fields};n=0
 for r in rows:
  p=load_payload(r);n+=1
  for f in fields:counts[f][classify(p,f)]+=1
 return {'corpus':corpus,'scope_filter':scope,'complete_only':kw.get('complete_only',False),'deterministic_sample_rows':n,'requested_sample_limit':kw.get('limit',20),'sample_offset':kw.get('offset',0),'field_presence':counts,'archive_sha256':meta['archive_sha256'],'scope':'Bounded ordered payload-variant sample, not full-corpus counts or independent matches; top-level presence only. 2022 per-entity explicit zeros live in zero_fields, not absence of dictionary keys.'}

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--db',type=Path,help='one explicit completed standalone export; not for catalogs');sub=p.add_subparsers(dest='action',required=True)
 t=sub.add_parser('catalogs');t.add_argument('--corpus',choices=tuple(CORPORA));t.add_argument('--revision',type=int);t.add_argument('--requires',choices=('region','build','patch','entity'))
 for action in ('game','ranked','coverage'):
  t=sub.add_parser(action);t.add_argument('corpus',choices=tuple(CORPORA));t.add_argument('--revision',type=int);t.add_argument('--region');t.add_argument('--build');t.add_argument('--patch');t.add_argument('--complete-only',action='store_true');t.add_argument('--entity-kind',choices=('unit','trait'));t.add_argument('--entity-id');t.add_argument('--offset',type=int,default=0)
  if action=='game':t.add_argument('group',type=int)
  if action=='ranked':t.add_argument('--placement',type=int,default=1)
  if action=='coverage':t.add_argument('--field',action='append',required=True);t.add_argument('--limit',type=int,default=1000)
  else:t.add_argument('--limit',type=int,default=20)
 a=p.parse_args()
 try:
  if a.action=='catalogs':
   if a.db is not None:raise ValueError('catalogs reads the four standalone defaults under --root')
   r=catalogs(a.root,corpus=a.corpus,revision=a.revision,requires=a.requires)
  else:
   path=a.db or a.root/CORPORA[a.corpus]['file'];c=connect(path)
   try:
    kw={k:getattr(a,k)for k in ('revision','region','build','patch','complete_only','entity_kind','entity_id','offset','limit')}
    r=coverage(c,a.corpus,a.field,**kw)if a.action=='coverage'else terminal_rows(c,a.corpus,action=a.action,group=getattr(a,'group',None),placement=getattr(a,'placement',1),**kw)
   finally:c.close()
  print(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False))
 except (ValueError,FileNotFoundError,sqlite3.Error)as e:p.error(str(e))
if __name__=='__main__':main()
