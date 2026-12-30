import json,sqlite3,hashlib,pathlib
P=pathlib.Path(__file__).parent
def check(db):
 c=sqlite3.connect(f'file:{db}?immutable=1',uri=True)
 c.execute('PRAGMA temp_store=MEMORY')
 assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 return c
static=check(P/'riot-static.sqlite')
assert static.execute("SELECT count(*) FROM entities e LEFT JOIN sources s ON e.source_url=s.url WHERE s.url IS NULL OR s.status<>'ok'").fetchone()[0]==0
assert static.execute("SELECT sum(n_rows) FROM sources WHERE status='ok'").fetchone()[0]==static.execute('SELECT count(*) FROM entities').fetchone()[0]
assert static.execute("SELECT count(*) FROM entities WHERE NOT json_valid(payload)").fetchone()[0]==0
# Existing release's exact same endpoints are not duplicated.
assert static.execute("SELECT count(*) FROM sources WHERE (version='14.24.1' AND kind IN ('champion','trait','augments','item')) OR (version='16.24.1' AND kind IN ('champion','trait','augments','item','encounters','queues','unlockable','stage-round-data'))").fetchone()[0]==0
def history(p):
 c=check(p)
 assert c.execute("SELECT count(*) FROM match_rows WHERE NOT json_valid(payload)").fetchone()[0]==0
 assert c.execute("SELECT count(*) FROM origins o LEFT JOIN match_rows r USING(corpus,group_no,placement_raw,payload_sha) WHERE r.corpus IS NULL").fetchone()[0]==0
 assert c.execute("SELECT count(*) FROM match_rows WHERE json_type(payload,'$.puuid') IS NOT NULL OR json_type(payload,'$.match_id') IS NOT NULL OR json_type(payload,'$.gameId') IS NOT NULL").fetchone()[0]==0
 records=[]
 for corpus,n,ng in c.execute('SELECT corpus,count(*),count(distinct group_no) FROM match_rows GROUP BY corpus'):
  assert c.execute('SELECT 1 FROM completed_corpora WHERE corpus=?',(corpus,)).fetchone()
  rows,accepted,rejects,files=c.execute('SELECT sum(rows_read),sum(rows_accepted),sum(rows_rejected),count(*) FROM source_files WHERE corpus=?',(corpus,)).fetchone()
  origin=c.execute('SELECT count(*) FROM origins WHERE corpus=?',(corpus,)).fetchone()[0]
  assert rows==accepted+rejects and origin==accepted
  assert c.execute('SELECT count(*) FROM match_rows WHERE corpus=?',(corpus,)).fetchone()[0]<=origin
  conf,complete=c.execute('SELECT sum(has_conflict),sum(n_placements=8 AND min_placement=1 AND max_placement=8 AND has_conflict=0) FROM groups WHERE corpus=?',(corpus,)).fetchone()
  records.append({'corpus':corpus,'source_rows':rows,'source_files':files,'rejected':rejects,'exact_unique_terminal_payload_variants':n,'provisional_group_count':ng,'conflicting_groups':conf,'complete_conflict_free_groups':complete})
 return records
result={'static_reference':json.loads((P/'riot-static-final.manifest.json').read_text()),'historical_terminal_reference':history(P/'historical-matches.sqlite'),'historical_catalog_rows':check(P/'historical-matches.sqlite').execute('SELECT count(*) FROM historical_catalog').fetchone()[0],"companion_2020_records":sum(1 for _ in (P/'companion-2020.jsonl').open()),'scope':'local historical reference only; no footage or live/causal data; no cross-corpus group dedup asserted'}
extra=P/'historical-extra-v2.sqlite'
if extra.exists():
 try:result['historical_terminal_reference']+=history(extra)
 except (AssertionError,sqlite3.Error):result['extra_status']='not yet verified; excluded from totals'
print(json.dumps(result,indent=2))
