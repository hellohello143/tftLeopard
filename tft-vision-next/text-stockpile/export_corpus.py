"""Create a self-contained immutable compressed SQLite export for a completed corpus."""
import sqlite3,pathlib,sys,gzip,shutil,json,hashlib,os
P=pathlib.Path(__file__).parent
n=sys.argv[1]
if n not in ('ranked2022','ranked2020','catalogue2024','set65_2022','set4_2021'):raise ValueError('unsupported corpus')
src=P/('historical-extra-v2.sqlite' if n in ('set65_2022','set4_2021') else 'historical-matches.sqlite')
dst=P/('export-'+n+'.sqlite')
if dst.exists() and dst.stat().st_size>0:raise FileExistsError(dst)
c=sqlite3.connect(dst,uri=True)
c.execute('ATTACH DATABASE ? AS source',(f'file:{src}?mode=ro',))
c.execute('BEGIN')
if not c.execute("SELECT 1 FROM source.completed_corpora WHERE corpus=?",(n,)).fetchone():raise ValueError('not a completed corpus')
for tab,sql in c.execute("SELECT name,sql FROM source.sqlite_master WHERE type='table' AND sql IS NOT NULL"):
 c.execute(sql)
 if tab=='historical_catalog':
  if n=='catalogue2024':c.execute(f'INSERT INTO main.{tab} SELECT * FROM source.{tab}')
 else:c.execute(f'INSERT INTO main.{tab} SELECT * FROM source.{tab} WHERE corpus=?',(n,))
for sql, in c.execute("SELECT sql FROM source.sqlite_master WHERE type IN ('index','view') AND sql IS NOT NULL"):c.execute(sql)
c.commit()
c.execute('DETACH DATABASE source')
print(n,'integrity',c.execute('PRAGMA integrity_check').fetchone(),flush=True)
print(n,'counts',c.execute('SELECT count(*),count(DISTINCT group_no) FROM match_rows').fetchone(),flush=True)
c.close()
gz=dst.with_suffix('.sqlite.gz')
with dst.open('rb') as f,gzip.open(gz,'wb',compresslevel=6) as g:shutil.copyfileobj(f,g,1024*1024)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
h=hashlib.sha256()
with gzip.open(gz,'rb') as f:
 for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
assert h.hexdigest()==sha(dst)
meta={'corpus':n,'sqlite_bytes':dst.stat().st_size,'sqlite_sha256':h.hexdigest(),'compressed_bytes':gz.stat().st_size,'compressed_sha256':sha(gz)}
(gz.with_suffix('.manifest.json')).write_text(json.dumps(meta,indent=2))
print(meta,flush=True)
# Preserve uncompressed original combined database; export's temporary redundant uncompressed copy can be removed later manually.
