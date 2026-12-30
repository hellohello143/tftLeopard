"""Read-only bounded agent query helper. This is terminal/reference data, never a timeline."""
import argparse,json,sqlite3,pathlib
P=pathlib.Path(__file__).parent
def connect(name):
 path=pathlib.Path(name);path=path if path.is_absolute() else P/path
 # Exports are checkpointed immutable artifacts. For the actively maintained local source, read WAL normally.
 mode='mode=ro' if path.with_name(path.name+'-wal').exists() else 'immutable=1'
 c=sqlite3.connect(f'file:{path}?{mode}',uri=True);c.row_factory=sqlite3.Row;c.execute('PRAGMA temp_store=MEMORY');return c
def out(q):print(json.dumps([dict(r) for r in q],ensure_ascii=False,indent=2))
def main():
 p=argparse.ArgumentParser();p.add_argument('--db',help='standalone decompressed SQLite path for find/history/game/ranked');sp=p.add_subparsers(required=True,dest='action')
 sp.add_parser('summary')
 q=sp.add_parser('find');q.add_argument('version');q.add_argument('kind');q.add_argument('search');q.add_argument('--limit',type=int,default=20)
 q=sp.add_parser('history');q.add_argument('kind');q.add_argument('id');q.add_argument('--limit',type=int,default=100)
 q=sp.add_parser('game');q.add_argument('corpus');q.add_argument('group',type=int);q.add_argument('--limit',type=int,default=30)
 q=sp.add_parser('ranked');q.add_argument('corpus');q.add_argument('--placement',type=int,default=1);q.add_argument('--limit',type=int,default=10)
 a=p.parse_args()
 if a.action=='summary':
  with connect('riot-static.sqlite') as c:static=[dict(r) for r in c.execute('SELECT kind,count(*) AS patch_rows,count(DISTINCT id) AS provider_ids,count(DISTINCT version) AS versions FROM entities GROUP BY kind')]
  with connect('historical-matches.sqlite') as c:historical=[dict(r) for r in c.execute('SELECT corpus,count(*) AS row_variants,count(DISTINCT group_no) AS provisional_match_groups FROM match_rows GROUP BY corpus')]
  print(json.dumps({'static_reference':static,'terminal_reference':historical},indent=2))
 elif a.action=='find':
  with connect(a.db or 'riot-static.sqlite') as c:out(c.execute('SELECT kind,id,name,payload,source_url FROM entities WHERE version=? AND kind=? AND (name LIKE ? OR id LIKE ?) ORDER BY name,id LIMIT ?',(a.version,a.kind,'%'+a.search+'%','%'+a.search+'%',max(1,min(a.limit,200)))))
 elif a.action=='history':
  with connect(a.db or 'riot-static.sqlite') as c:out(c.execute('SELECT version,name,payload,source_url FROM entities WHERE kind=? AND id=? ORDER BY version LIMIT ?',(a.kind,a.id,max(1,min(a.limit,200)))))
 elif a.action=='game':
  with connect(a.db or 'historical-matches.sqlite') as c:out(c.execute('SELECT * FROM match_rows WHERE corpus=? AND group_no=? ORDER BY placement_raw,payload_sha LIMIT ?',(a.corpus,a.group,max(1,min(a.limit,200)))))
 elif a.action=='ranked':
  with connect(a.db or 'historical-matches.sqlite') as c:out(c.execute('SELECT r.* FROM match_rows r JOIN groups g USING(corpus,group_no) WHERE r.corpus=? AND r.placement_raw=? AND r.placement_raw BETWEEN 1 AND 8 AND g.has_conflict=0 LIMIT ?',(a.corpus,a.placement,max(1,min(a.limit,200)))))
if __name__=='__main__':main()
