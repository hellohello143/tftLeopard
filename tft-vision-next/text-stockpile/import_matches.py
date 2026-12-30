"""Import public, publisher-CC0 text tables; raw archive memory-only, raw source match IDs never persisted."""
from inspect_kaggle import fetch,S,P
import ast,csv,hashlib,io,json,re,sqlite3,zipfile,math,time,sys,urllib.request
MISS={'','None','nan','NaN','null'}
def ident(x):return isinstance(x,str) and bool(re.fullmatch(r'[A-Za-z0-9_ .:/+\-]{1,150}',x))
def numeric(s):
  n=float(s)
  if not math.isfinite(n):raise ValueError('nonfinite')
  return int(n) if n.is_integer() else n
def old(r):
  def parse(v):
    try:return json.loads(v.replace(chr(39),chr(34)))
    except json.JSONDecodeError:return ast.literal_eval(v)
  tr=parse(r['combination']);units=parse(r['champion'])
  if not isinstance(tr,dict) or not isinstance(units,dict):raise ValueError('schema')
  traits={k:numeric(v) for k,v in tr.items() if ident(k)}
  us={}
  for name,v in units.items():
    if not ident(name) or not isinstance(v,dict):raise ValueError('unit')
    us[name]={'star_raw':numeric(v['star']),'items_raw':[numeric(i) if isinstance(i,(float,int)) else i for i in v['items'] if isinstance(i,(float,int)) or ident(i)]}
  return int(r['Ranked']),{'traits_raw':traits,'units_raw':us,**{k:numeric(r[k]) for k in ('gameDuration','level','lastRound','ingameDuration')}}
def new(r):
  traits={};units={};items={};augs={};zeros=[];other_count=0
  for k,v in r.items():
    if not k or v is None or v in MISS or k in ('match_id','placement'):continue
    if re.fullmatch(r'augment\d+',k) and ident(v):augs[k]=v
    elif re.fullmatch(r'Set\d+_[A-Za-z0-9_]+',k):
      n=numeric(v)
      if n:traits[k]=n
      else:zeros.append(k)
    elif re.fullmatch(r'TFT\d+_[A-Za-z0-9_]+_item\d+',k):
      if ident(v):items[k]=v
      else:other_count+=1
    elif re.fullmatch(r'TFT\d+_[A-Za-z0-9_]+',k):
      n=numeric(v)
      if n:units[k]=n
      else:zeros.append(k)
    else:other_count+=1
  return int(r['placement']),{'traits_raw':traits,'unit_values_raw':units,'unit_item_fields_raw':items,'augment_fields_raw':augs,'zero_fields':sorted(zeros),'unmapped_nonempty_count':other_count}
def canonical(p):
 return json.dumps(p,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def metadata(slug,v):
 url='https://www.kaggle.com/api/v1/datasets/view/'+slug
 b=urllib.request.urlopen(url,timeout=30).read();j=json.loads(b)
 if j.get('licenseName')!='CC0: Public Domain' or int(j.get('currentVersionNumber',0))!=v:raise ValueError('license or revision mismatch')
 return hashlib.sha256(b).hexdigest(),j.get('title'),j.get('licenseName'),url
def main():
 db=sqlite3.connect(P/'historical-matches.sqlite')
 db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;
 CREATE TABLE IF NOT EXISTS corpora(corpus TEXT PRIMARY KEY,slug TEXT,version INT,url TEXT,sha256 TEXT,compressed_bytes INTEGER,metadata_sha256 TEXT,metadata_url TEXT,license_declared TEXT,title TEXT);
 CREATE TABLE IF NOT EXISTS completed_corpora(corpus TEXT PRIMARY KEY);
 CREATE TABLE IF NOT EXISTS source_files(corpus TEXT,file TEXT,member_sha256 TEXT,uncompressed_bytes INTEGER,rows_read INTEGER,rows_accepted INTEGER,rows_rejected INTEGER,PRIMARY KEY(corpus,file));
 CREATE TABLE IF NOT EXISTS match_rows(corpus TEXT,group_no INT,placement_raw INTEGER,payload_sha TEXT,payload TEXT,PRIMARY KEY(corpus,group_no,placement_raw,payload_sha));
 CREATE TABLE IF NOT EXISTS origins(corpus TEXT,group_no INT,placement_raw INTEGER,payload_sha TEXT,file TEXT,record_no INTEGER,PRIMARY KEY(corpus,file,record_no));
 CREATE TABLE IF NOT EXISTS historical_catalog(file TEXT,record_no INT,payload TEXT,PRIMARY KEY(file,record_no));
 CREATE INDEX IF NOT EXISTS row_group ON origins(corpus,group_no,placement_raw,payload_sha);
 CREATE VIEW IF NOT EXISTS groups AS SELECT corpus,group_no,count(*) n_variants,count(DISTINCT placement_raw) n_placements,min(placement_raw) min_placement,max(placement_raw) max_placement, (count(*)>count(DISTINCT placement_raw)) has_conflict FROM match_rows GROUP BY corpus,group_no;
 CREATE VIEW IF NOT EXISTS clean_placement_rows AS SELECT r.* FROM match_rows r JOIN groups g USING(corpus,group_no) WHERE g.has_conflict=0 AND r.placement_raw BETWEEN 1 AND 8;
 ''')
 for s,v,n in [S[1],S[0],S[2]]:
  if db.execute('SELECT 1 FROM completed_corpora WHERE corpus=?',(n,)).fetchone():continue
  try:
   mh,title,lic,mu=metadata(s,v)
   raw,url=fetch(s,v);z=zipfile.ZipFile(io.BytesIO(raw));sha=hashlib.sha256(raw).hexdigest()
   groups={}
   total=0
   db.execute('INSERT OR IGNORE INTO corpora VALUES(?,?,?,?,?,?,?,?,?,?)',(n,s,v,url,sha,len(raw),mh,mu,lic,title));db.commit()
   saved=db.execute('SELECT sha256 FROM corpora WHERE corpus=?',(n,)).fetchone()[0]
   if saved!=sha:raise ValueError('upstream source bytes changed')
   with db:
    for m in z.infolist():
     if m.file_size>100_000_000:raise ValueError('member too large')
     if not m.filename.lower().endswith('.csv'):continue
     raw_csv=z.read(m)
     f=io.TextIOWrapper(io.BytesIO(raw_csv),encoding='utf-8-sig',errors='strict',newline='')
     rows=csv.DictReader(f);nr=ok=bad=0
     for i,r in enumerate(rows,1):
      nr+=1
      try:
       if n=='catalogue2024':
        fields={k:v for k,v in r.items() if k and v and not re.search(r'Description|Item Bonus|Buffs',k,re.I)}
        db.execute('INSERT OR IGNORE INTO historical_catalog VALUES(?,?,?)',(m.filename,i,canonical(fields)));ok+=1;continue
       native=r['gameId' if n=='ranked2020' else 'match_id']
       if not native:raise ValueError('no source group')
       place,p=(old(r) if n=='ranked2020' else new(r))
       if n=='ranked2022':
        # Filename encodes API build, region and source cohort; cohort retained in origins, not payload.
        mo=re.match(r'([a-z0-9]+)_[a-z]+_([\d.]+)_',m.filename)
        if not mo:raise ValueError('unrecognized cohort filename')
        p['region_from_source_file']=mo[1];p['client_build_from_source_file']=mo[2]
       gid=groups.setdefault(native,len(groups)+1)
       j=canonical(p);h=hashlib.sha256(j.encode()).hexdigest()
       db.execute('INSERT OR IGNORE INTO match_rows VALUES(?,?,?,?,?)',(n,gid,place,h,j))
       db.execute('INSERT OR IGNORE INTO origins VALUES(?,?,?,?,?,?)',(n,gid,place,h,m.filename,i));ok+=1
      except (ValueError,TypeError,SyntaxError,KeyError,AttributeError,OverflowError):bad+=1
      if i%10000==0:
       db.commit();print(n,m.filename,'checkpoint',i,flush=True)
     db.execute('INSERT OR REPLACE INTO source_files VALUES(?,?,?,?,?,?,?)',(n,m.filename,hashlib.sha256(raw_csv).hexdigest(),len(raw_csv),nr,ok,bad))
     total+=ok
     db.commit()
     print(n,m.filename,'read',nr,'accepted',ok,'rejected',bad,'total',total,flush=True)
    db.execute('INSERT INTO completed_corpora VALUES(?)',(n,))
   del raw,z,groups
  except Exception as e: print('import_failed',n,type(e).__name__,str(e),flush=True)
 print('integrity',db.execute('PRAGMA integrity_check').fetchone(),flush=True)
 print('counts',db.execute('SELECT corpus,count(*),count(DISTINCT group_no) FROM match_rows GROUP BY corpus').fetchall(),flush=True)
 print('conflicts',db.execute('SELECT corpus,sum(has_conflict),sum(n_placements=8 AND min_placement=1 AND max_placement=8 AND has_conflict=0) FROM groups GROUP BY corpus').fetchall(),flush=True)
 db.execute('PRAGMA wal_checkpoint(TRUNCATE)');db.close()
if __name__=='__main__':main()
