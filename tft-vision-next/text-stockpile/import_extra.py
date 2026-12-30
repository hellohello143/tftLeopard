"""Import Set4 and Set6.5 publisher-CC0 corpora into a separate anonymized SQLite."""
import ast,csv,gzip,hashlib,io,json,math,re,sqlite3,sys,zipfile
from inspect_kaggle import fetch,P
from import_matches import metadata,canonical,numeric,ident
S=[
 ('cmsc320tftproject/cmsc320-tft-challenger-dataset-set-65',3,'set65_2022','data/TFTdataset.csv'),
 ('mariuszmackowski/teamfight-tactics-fates-challenger-euw-rank-games',2,'set4_2021','TFT_set4_euw_challanger_games.csv')]
ALLOWED={'character_id','characterId','itemNames','item_names','items','name','rarity','tier','star','stars','num_units','numUnits','style','tier_current','tierCurrent','tier_total','tierTotal','id','unit','trait','apiName','augments','chosen','chosen_trait'}
def parse(s):
 try:return json.loads(s.replace(chr(39),chr(34)))
 except json.JSONDecodeError:
  try:return ast.literal_eval(s)
  except (ValueError,SyntaxError):raise ValueError('invalid structure')
def clean(x):
 if x is None or isinstance(x,bool):return x
 if isinstance(x,(int,float)):return numeric(x)
 if isinstance(x,str):
  if x=='' or ident(x):return x
  raise ValueError('unexpected string')
 if isinstance(x,list):return [clean(i) for i in x]
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items() if k in ALLOWED}
 raise ValueError('unexpected type')
def main():
 db=sqlite3.connect(P/'historical-extra-v2.sqlite')
 db.executescript('''PRAGMA journal_mode=WAL;PRAGMA synchronous=NORMAL;
 CREATE TABLE IF NOT EXISTS corpora(corpus TEXT PRIMARY KEY,slug TEXT,version INT,url TEXT,sha256 TEXT,compressed_bytes INTEGER,metadata_sha256 TEXT,metadata_url TEXT,license_declared TEXT,title TEXT);
 CREATE TABLE IF NOT EXISTS completed_corpora(corpus TEXT PRIMARY KEY);
 CREATE TABLE IF NOT EXISTS source_files(corpus TEXT,file TEXT,member_sha256 TEXT,uncompressed_bytes INTEGER,rows_read INTEGER,rows_accepted INTEGER,rows_rejected INTEGER,PRIMARY KEY(corpus,file));
 CREATE TABLE IF NOT EXISTS match_rows(corpus TEXT,group_no INT,placement_raw INTEGER,payload_sha TEXT,payload TEXT,PRIMARY KEY(corpus,group_no,placement_raw,payload_sha));
 CREATE TABLE IF NOT EXISTS origins(corpus TEXT,group_no INT,placement_raw INTEGER,payload_sha TEXT,file TEXT,record_no INTEGER,PRIMARY KEY(corpus,file,record_no));
 CREATE INDEX IF NOT EXISTS row_group ON origins(corpus,group_no,placement_raw,payload_sha);
 CREATE VIEW IF NOT EXISTS groups AS SELECT corpus,group_no,count(*) n_variants,count(DISTINCT placement_raw) n_placements,min(placement_raw) min_placement,max(placement_raw) max_placement,(count(*)>count(DISTINCT placement_raw)) has_conflict FROM match_rows GROUP BY corpus,group_no;
 ''')
 for slug,v,corpus,member in S:
  if db.execute('SELECT 1 FROM completed_corpora WHERE corpus=?',(corpus,)).fetchone():continue
  try:
   mh,title,lic,mu=metadata(slug,v);raw,url=fetch(slug,v);h=hashlib.sha256(raw).hexdigest()
   z=zipfile.ZipFile(io.BytesIO(raw));info=z.getinfo(member)
   if info.file_size>500_000_000:raise ValueError('oversize')
   # Keep raw CSV only in memory; source PUUIDs and match IDs are never persisted.
   b=z.read(member);mh2=hashlib.sha256(b).hexdigest()
   db.execute('INSERT OR IGNORE INTO corpora VALUES(?,?,?,?,?,?,?,?,?,?)',(corpus,slug,v,url,h,len(raw),mh,mu,lic,title));db.commit()
   if db.execute('SELECT sha256 FROM corpora WHERE corpus=?',(corpus,)).fetchone()[0]!=h:raise ValueError('source changed')
   groups={};nr=ok=bad=0;errors={}
   for i,r in enumerate(csv.DictReader(io.TextIOWrapper(io.BytesIO(b),encoding='utf-8-sig')),1):
    nr+=1
    try:
     native=r['Match ID' if corpus=='set65_2022' else 'match_id']
     if not native:raise ValueError('no match ID')
     place=int(r['placement'])
     units=parse(r['units']);traits=parse(r['traits'])
     if corpus=='set4_2021':
      if not isinstance(units,dict) or not isinstance(traits,dict):raise ValueError('incorrect Set4 format')
      units=[{'character_id':k,**v} for k,v in units.items() if ident(k) and isinstance(v,dict)]
      traits=[{'name':k,'num_units':v} for k,v in traits.items() if ident(k)]
     p={'level':numeric(r['level']),'units_raw':clean(units),'traits_raw':clean(traits)}
     if corpus=='set65_2022':p['augments_raw']=clean(parse(r['augments']))
     else:
      p.update({k:numeric(r[k]) for k in ['gold_left','last_round','time_in_game','total_dmg_to_players','players_eliminated']})
      p.update({k:(r[k] if ident(r[k]) else None) for k in ['patch_version','chosen_unit','chosen_trait']})
     # Reject silent lossy structure: expected lists of unit/trait dicts (some empty legitimate).
     if not isinstance(p['units_raw'],list) or not isinstance(p['traits_raw'],list):raise ValueError('unexpected structure')
     if any(not isinstance(q,dict) or not q for q in p['units_raw']+p['traits_raw']):raise ValueError('unrecognized nested keys')
     g=groups.setdefault(native,len(groups)+1);j=canonical(p);d=hashlib.sha256(j.encode()).hexdigest()
     db.execute('INSERT OR IGNORE INTO match_rows VALUES(?,?,?,?,?)',(corpus,g,place,d,j))
     db.execute('INSERT OR IGNORE INTO origins VALUES(?,?,?,?,?,?)',(corpus,g,place,d,member,i));ok+=1
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError) as e:
     bad+=1;key=type(e).__name__;errors[key]=errors.get(key,0)+1
    if i%10000==0:db.commit();print(corpus,'checkpoint',i,ok,bad,flush=True)
   db.execute('INSERT OR REPLACE INTO source_files VALUES(?,?,?,?,?,?,?)',(corpus,member,mh2,len(b),nr,ok,bad))
   db.execute('INSERT INTO completed_corpora VALUES(?)',(corpus,));db.commit();print(corpus,'done',nr,ok,bad,errors,flush=True)
   del raw,b,z,groups
  except Exception as e:print(corpus,'failed',type(e).__name__,str(e),flush=True)
 print('integrity',db.execute('PRAGMA integrity_check').fetchone(),flush=True)
 print('counts',db.execute('SELECT corpus,count(*),count(DISTINCT group_no) FROM match_rows GROUP BY corpus').fetchall(),flush=True)
 db.execute('PRAGMA wal_checkpoint(TRUNCATE)');db.close()
if __name__=='__main__':main()
