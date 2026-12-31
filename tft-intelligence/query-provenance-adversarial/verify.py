"""Opt-in exact response replay against separately trusted immutable input anchors."""
from __future__ import annotations
import hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCHEMA=HERE.parent/'workstreams/schema'
COMPOSITE=HERE.parent/'composite-observed-reference-query'
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def strict(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def guard_file(path,expected,sqlite=False):
 p=Path(path).resolve();require(p.is_file() and type(expected) is str and len(expected)==64,'trusted exact file anchor required')
 if sqlite:require(not any(Path(str(p)+x).exists() for x in ('-wal','-shm','-journal')),'standalone read-only sqlite required')
 require(digest(p)==expected,'trusted file digest mismatch')
 return p
def modules():
 for p,w in [(COMPOSITE/'planner.py','0ef31718b5be80468264380418746d804051b0a1407ae6b851bc8a9ad3baa8d1'),(COMPOSITE/'PUBLIC-FILES.json','6ea3fd702cfe9a20691d3c90131e1dd06833795c67ef5b299467cb194d5b44e3'),(SCHEMA/'checks.py','7eb4ea5468a84ee86e1959f1462280ee118eaa2b114b2b725e66aa753d2816e7'),(SCHEMA/'contract.py','03f35d844ce441014ee0be4a590326e754bffb2e045f9c367ceb90938c1b5b62'),(SCHEMA/'tftdb.py','1967dfd6e0e1b4063289a15c1548864a0b1cc421a0849ce6d61a5c1868d41770'),(SCHEMA/'agent_query.py','78657136544827f7c0917a13eeb54a559c820099bd59bdfcd9e1c397ee0dae98')]:
  require(digest(p)==w,'dependency pin mismatch '+p.name)
 sys.path[:0]=[str(COMPOSITE),str(SCHEMA)]
 import planner,agent_query,tftdb
 return planner,agent_query,tftdb
def temporal_expected(path,expected_sha,request,*,mode,game=None,pov=None,cutoff=None):
 # This host context must be independently trusted, not inferred from the received answer.
 _,agent,td=modules();require(mode in ('decision','research'),'explicit host mode required')
 p=guard_file(path,expected_sha,sqlite=True);db=td.open_db(p)
 try:
  db.execute('BEGIN')
  # The existing verify operation, bound to the SAME read transaction as dispatch.
  meta=dict(db.execute('select key,value from release_meta'));payload=meta.pop('payload_sha256')
  release={**meta,**{t:[td.dec(t,r) for r in db.execute(f'select * from {t} order by rowid')] for t in td.TABLES}}
  require(not db.execute('PRAGMA foreign_key_check').fetchall(),'foreign key integrity')
  require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','SQLite integrity')
  td.validate(release);require(td.digest(td.js(release).encode())==payload,'release payload digest mismatch')
  out=agent.dispatch(db,request,mode,game,pov,cutoff)
  guard_file(p,expected_sha,sqlite=True)
  return out
 finally:db.close()
def verify_temporal(path,expected_sha,request,claimed,*,mode,game=None,pov=None,cutoff=None):
 out=temporal_expected(path,expected_sha,request,mode=mode,game=game,pov=pov,cutoff=cutoff)
 require(strict(out)==strict(claimed),'temporal response does not match exact trusted query')
 return True
def verify_composite(db,db_sha,catalog,catalog_sha,request,claimed,*,private_local=False):
 require(private_local is True,'explicit local privacy scope required')
 planner,_,_=modules();p=guard_file(catalog,catalog_sha,sqlite=True)
 out=planner.batch(request,db,db_sha,p,private_local=True)
 guard_file(p,catalog_sha,sqlite=True)
 require(strict(out)==strict(claimed),'composite response does not match exact trusted query')
 return True
