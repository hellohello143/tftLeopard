"""Pull only structured static facts from Riot's official public Data Dragon. No assets or prose."""
import argparse,sqlite3,urllib.request,urllib.error,json,time,hashlib,re,concurrent.futures,pathlib
P=pathlib.Path(__file__).parent
BASE='https://ddragon.leagueoflegends.com/'
EXCLUDE={'16.24.1': {'champion','trait','augments','encounters','queues','unlockable','stage-round-data','item'}, '14.24.1':{'champion','trait','augments','item'}}
CORE=['champion','trait','item','augments']
EXTRA=['queues','regalia','unlockable','stage-round-data','encounters','arena','tactician','anomalies','hero-augments','six-cost-drop-rates-data','region-portals']
UA='TFT Atlas factual patch metadata archival research; local-only'
def fetch(url,max_bytes=10_000_000):
  for attempt in range(2):
    try:
      req=urllib.request.Request(url,headers={'User-Agent':UA})
      with urllib.request.urlopen(req,timeout=20) as r:b=r.read(max_bytes+1)
      if len(b)>max_bytes:raise ValueError('response too large')
      return b
    except urllib.error.HTTPError as e:
      if e.code in (403,404,429):raise
      if e.code<500 or attempt:raise
    except (TimeoutError,urllib.error.URLError):
      if attempt:raise
    time.sleep(3)
def strip(x):
  if isinstance(x,dict):
    out={}
    for k,v in x.items():
      # Keep factual titles, IDs, numbers, booleans, mechanics parameters and filenames.
      if re.search(r'description|tooltip|flavor|lore|text|html',k,re.I):continue
      out[k]=strip(v)
    return out
  if isinstance(x,list):return [strip(y) for y in x]
  return x
def expand(kind,data):
  if kind=='stage-round-data':
    for mode,md in data.items():
      for stage,sd in md.get('stages',{}).items():
        for round_,rd in sd.get('rounds',{}).items():yield f'{mode}:{stage}:{round_}',{'mode':mode,'stage':stage,'round':round_,**rd}
    return
  if kind=='regalia':
    for queue,tiers in data.items():
      for tier,td in tiers.items():yield f'{queue}:{tier}',{'queue':queue,'tier':tier,**td}
    return
  for key,x in data.items():
    if isinstance(x,dict):yield key,x
    else:yield key,{'value':x}
def extract(task):
  version,kind=task;url=BASE+f'cdn/{version}/data/en_US/tft-{kind}.json'
  try:
    b=fetch(url);j=json.loads(b);d=j['data']; assert isinstance(d,dict)
    rows=[]
    for key,x in expand(kind,d):
      x=strip(x)
      # Human-readable names are facts useful for canonical lookup; no prose.
      payload=json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
      rows.append((key,str(x.get('id',key)),str(x.get('name',key)),payload,hashlib.sha256(payload.encode()).hexdigest()))
    return version,kind,url,hashlib.sha256(b).hexdigest(),len(b),str(j.get('version','')),rows,'ok'
  except Exception as e:return version,kind,url,None,None,None,[],('http_'+str(e.code) if isinstance(e,urllib.error.HTTPError) else type(e).__name__)
def main():
  ap=argparse.ArgumentParser();ap.add_argument('--batch',choices=['representative','full'],default='representative');a=ap.parse_args()
  db=sqlite3.connect(P/'riot-static.sqlite')
  db.executescript('''PRAGMA journal_mode=WAL;
  CREATE TABLE IF NOT EXISTS sources(version TEXT,kind TEXT,url TEXT PRIMARY KEY,sha256 TEXT,bytes INTEGER,provider_version TEXT,status TEXT,n_rows INTEGER,fetched_epoch INTEGER);
  CREATE TABLE IF NOT EXISTS entities(version TEXT,kind TEXT,source_key TEXT,id TEXT,name TEXT,payload TEXT,payload_sha TEXT,source_url TEXT REFERENCES sources(url),PRIMARY KEY(version,kind,source_key));
  CREATE INDEX IF NOT EXISTS lookup_entity ON entities(kind,id,version);
  CREATE INDEX IF NOT EXISTS name_entity ON entities(kind,name COLLATE NOCASE);
  CREATE VIEW IF NOT EXISTS content_unique AS SELECT kind,id,payload_sha,min(version) AS sample_version,count(*) AS appearances FROM entities GROUP BY kind,id,payload_sha;
  CREATE TABLE IF NOT EXISTS version_catalog(version TEXT PRIMARY KEY,ordinal INTEGER,list_sha256 TEXT);
  ''')
  b=fetch(BASE+'api/versions.json');vs=json.loads(b);digest=hashlib.sha256(b).hexdigest()
  db.executemany("INSERT OR IGNORE INTO version_catalog VALUES (?,?,?)",[(v,i,digest) for i,v in enumerate(vs)]);db.commit()
  # First collect recent patches and one per set-era, then fill sequential releases.
  primary=[v for v in vs if re.fullmatch(r'(1[0-6]|9)\.\d+\.1',v)]
  wanted=[v for v in primary if int(v.split('.')[0])>=12 or v in ['11.24.1','10.24.1','9.24.1']]
  representative=[v for v in wanted if int(v.split('.')[1]) in (1,4,8,12,16,20,24,23) or v.startswith('16.')]
  rep_tasks=[(v,k) for v in representative for k in CORE if k not in EXCLUDE.get(v,set())]+[(v,k) for v in ['16.24.1','16.23.1','16.22.1','15.24.1','14.24.1','13.24.1','12.23.1'] for k in EXTRA if k not in EXCLUDE.get(v,set())]
  full_tasks=[(v,k) for v in wanted for k in CORE if k not in EXCLUDE.get(v,set())]
  tasks=list(dict.fromkeys(rep_tasks+(full_tasks if a.batch=='full' else [])))
  done=set(db.execute("SELECT version,kind FROM sources WHERE status IN ('ok','http_403','http_404')"));tasks=[t for t in tasks if t not in done]
  print('remaining',len(tasks),'version catalog',len(vs),flush=True)
  for pos in range(0,len(tasks),12):
    with concurrent.futures.ThreadPoolExecutor(3) as ex: results=list(ex.map(extract,tasks[pos:pos+12]))
    if any(r[-1]=='http_429' for r in results): print('Server rate limit encountered. Stop pending batches.',flush=True);break
    for v,k,u,h,n,pv,rows,status in results:
      db.execute('INSERT OR REPLACE INTO sources VALUES (?,?,?,?,?,?,?,?,?)',(v,k,u,h,n,pv,status,len(rows),int(time.time())))
      db.executemany('INSERT OR REPLACE INTO entities VALUES (?,?,?,?,?,?,?,?)',[(v,k,*r,u) for r in rows])
    db.commit()
    print('progress',pos+len(results),len(tasks),db.execute('SELECT count(*) FROM entities').fetchone()[0],db.execute('SELECT status,count(*) FROM sources GROUP BY status').fetchall(),flush=True)
    time.sleep(1.5)
  # Complete current db snapshot; no raw source bodies saved.
  print('integrity',db.execute('PRAGMA integrity_check').fetchone(),flush=True)
  db.execute('PRAGMA wal_checkpoint(TRUNCATE)'); db.close()
if __name__=='__main__':main()
