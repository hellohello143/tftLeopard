"""Shared immutable contracts; prediction code never imports reference labels."""
import hashlib,json,math,re
from pathlib import Path
FIELDS=('phase.round_raw','lobby.level','economy.gold')
HASH=re.compile(r'[0-9a-f]{64}')
SCHEMA='historical-roi-static-diagnostic/1'
def read(p):return json.loads(Path(p).read_text(),parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
def dump(p,data):
 p=Path(p); tmp=p.with_name(p.name+'.tmp'); tmp.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n');tmp.replace(p)
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def artifact_hashes(paths):
 paths=[Path(p) for p in paths];names=[p.name for p in paths];keys=[p.name if names.count(p.name)==1 else p.parent.name+'/'+p.name for p in paths]
 if len(set(keys))!=len(keys):raise ValueError('artifact key collision')
 return {k:digest(p) for k,p in zip(keys,paths)}
def pixel_digest(im):
 return hashlib.sha256(f'RGB:{im.width}x{im.height}:'.encode()+im.tobytes()).hexdigest()
def require(ok,message):
 if not ok:raise ValueError(message)
def valid_hash(v):return isinstance(v,str) and HASH.fullmatch(v) is not None
def rid(source,field,box,roi):
 return hashlib.sha256(json.dumps([source,field,box,roi],separators=(',',':')).encode()).hexdigest()
def validate_value(field,v):
 if field not in FIELDS:raise ValueError('unknown field')
 if v is None:return
 if field=='phase.round_raw':
  if type(v)!=str or not re.fullmatch(r'[1-9]-[1-9]',v):raise ValueError(f'invalid stage {v!r}')
 elif type(v)!=int or not ((1<=v<=10) if field=='lobby.level' else (0<=v<=999)):raise ValueError(f'invalid value for {field}: {v!r}')
def validate_score(v):
 if v is not None and (type(v) not in (int,float) or not math.isfinite(v)):raise ValueError('invalid raw score')
def validate_manifest(m):
 if set(m)!=set(['schema','purpose','rows']) or m['schema']!=SCHEMA or m['purpose']!='private development diagnostic; no train/release':raise ValueError('manifest/schema')
 rows=m['rows']; keys=set(); pairs=set(); sources=set()
 if not isinstance(rows,list) or len(rows)!=36:raise ValueError('36 rows required')
 for r in rows:
  if set(r)!=set(['row_id','source_sha256','local_name','field','roi_xyxy','roi_rgb_sha256','cohort']):raise ValueError('unexpected manifest keys (no truth/time/context permitted)')
  if r['field'] not in FIELDS or r['cohort'] not in ('original_dev','formerly_unused'):raise ValueError('field/cohort')
  if not re.fullmatch(r'(frame|unused)0[0-5]\.jpg',r['local_name']):raise ValueError('source name')
  if not ((r['cohort']=='original_dev')==(r['local_name'].startswith('frame'))):raise ValueError('cohort path')
  b=r['roi_xyxy']
  if not isinstance(b,list) or len(b)!=4 or any(type(x)!=int for x in b) or not (0<=b[0]<b[2]<=640 and 0<=b[1]<b[3]<=640):raise ValueError('invalid bbox')
  if not all(valid_hash(r[k]) for k in ['row_id','source_sha256','roi_rgb_sha256']):raise ValueError('invalid hash')
  if r['row_id']!=rid(r['source_sha256'],r['field'],b,r['roi_rgb_sha256']):raise ValueError('row hash mismatch')
  pair=(r['source_sha256'],r['field'])
  if r['row_id'] in keys or pair in pairs:raise ValueError('duplicate row/field')
  keys.add(r['row_id']);pairs.add(pair);sources.add(r['source_sha256'])
 if len(sources)!=12:raise ValueError('source count')
 return {r['row_id']:r for r in rows}
def validate_predictions(pred,m,manifest_sha):
 rows=validate_manifest(m)
 required={'schema','manifest_sha256','name','artifacts','policy','records'}
 if set(pred)!=required or pred['schema']!=SCHEMA or pred['manifest_sha256']!=manifest_sha:raise ValueError('prediction manifest mismatch/unexpected keys')
 if not isinstance(pred['name'],str) or not pred['name']:raise ValueError('missing name')
 if pred['policy'] not in ('blind_roi_only','legacy_manual_visibility_gate','consensus_blind','exploratory_dev_anchored'):raise ValueError('unknown policy')
 if not pred['artifacts'] or not isinstance(pred['artifacts'],dict) or any(not valid_hash(v) for v in pred['artifacts'].values()):raise ValueError('missing artifact digest')
 seen={}
 for r in pred['records']:
  required={'row_id','field','source_sha256','roi_rgb_sha256','value','score','reason','elapsed_ms'}
  if set(r) not in (required,required|{'trace'}):raise ValueError('unexpected prediction fields (e.g. truth/time context)')
  tr=r.get('trace',{})
  if not isinstance(tr,dict) or not set(tr)<={'score_type','synthetic_threshold','roi_sha256_pixels_rgb','tight_roi_sha256_pixels_rgb','tight_roi_relative_xyxy'}:raise ValueError('invalid trace protocol')
  if 'score_type' in tr and (not isinstance(tr['score_type'],str) or len(tr['score_type'])>256):raise ValueError('score type')
  if 'synthetic_threshold' in tr:validate_score(tr['synthetic_threshold'])
  for key in ('roi_sha256_pixels_rgb','tight_roi_sha256_pixels_rgb'):
   if key in tr and not valid_hash(tr[key]):raise ValueError('invalid trace hash')
  if 'tight_roi_relative_xyxy' in tr:
   b=tr['tight_roi_relative_xyxy']
   if not isinstance(b,list) or len(b)!=4 or any(type(x)!=int for x in b) or not (0<=b[0]<b[2] and 0<=b[1]<b[3]):raise ValueError('trace geometry')
  k=r['row_id']
  if k in seen or k not in rows:raise ValueError('duplicate or unknown row')
  if 'tight_roi_relative_xyxy' in tr:
   outer=rows[k]['roi_xyxy'];b=tr['tight_roi_relative_xyxy']
   if b[2]>outer[2]-outer[0] or b[3]>outer[3]-outer[1] or 'tight_roi_sha256_pixels_rgb' not in tr:raise ValueError('trace outside source box')
  for field in ('field','source_sha256','roi_rgb_sha256'):
   if r[field]!=rows[k][field]:raise ValueError(f'{field} tamper')
  validate_value(r['field'],r['value']);validate_score(r['score'])
  t=r['elapsed_ms'];validate_score(t)
  if t is not None and t<0:raise ValueError('negative latency')
  if r['reason'] is not None and (not isinstance(r['reason'],str) or len(r['reason'])>256):raise ValueError('reason type/length')
  if r['value'] is None and not r['reason']:raise ValueError('abstention requires reason')
  seen[k]=r
 if set(seen)!=set(rows):raise ValueError('missing prediction rows')
 return seen
