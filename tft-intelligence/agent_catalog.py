#!/usr/bin/env python3
"""Search source-grounded ontology, item references and corpus locators, returning JSONL.
Build once, use locally with any coding/analysis agent. Catalog rows are not match labels.
"""
import argparse,collections,hashlib,json,pathlib,re,sqlite3,tempfile,os
from contextlib import closing
ROOT=pathlib.Path(__file__).resolve().parent
DEFAULT=ROOT/"catalog.sqlite"
def _unique_pairs(pairs):
 result={}
 for key,value in pairs:
  if key in result:raise ValueError("duplicate JSON key")
  result[key]=value
 return result
def _parse(raw):
 return json.loads(raw,object_pairs_hook=_unique_pairs)
def _jsonl(path):
 # Split physical lines incrementally, retaining the old splitlines semantics
 # for uncommon separator characters and filtering blank records.
 with path.open() as stream:
  for physical in stream:
   for line in physical.splitlines():
    if line.strip():
     yield _parse(line)

class CatalogInputMissing(FileNotFoundError):
 pass

def records(source_root=ROOT):
 def jlines(path):
  try:yield from _jsonl(source_root/path)
  except FileNotFoundError as exc:raise CatalogInputMissing(path) from exc
 def jarray(path,*keys):
  try:x=_parse((source_root/path).read_text())
  except FileNotFoundError as exc:raise CatalogInputMissing(path) from exc
  for k in keys:x=x[k]
  return x
 yield from (( "field",r["field_id"],"ontology_field", "workstreams/ontology/fields.json",r) for r in jarray("workstreams/ontology/fields.json"))
 yield from (("item_event",r["id"],"ontology_event","workstreams/items/item_event_ontology.json",r) for r in jarray("workstreams/items/item_event_ontology.json","event_types"))
 for file,group,key,scope in [
  ("riot_items.jsonl","riot_item","ref","static_provider_definition"),
  ("community_item_definitions.jsonl","community_item","ref","external_static_candidate"),
  ("item_recipes.jsonl","recipe","output_ref","external_static_candidate"),
  ("mutator_index.jsonl","mutator","mutator","provider_listing_metadata"),
  ("patch_19_2_item_changes.jsonl","balance_change","reference_ref","published_selected_change")]:
  rel="workstreams/items/"+file
  for i,r in enumerate(jlines(rel)):
   yield group, str(r[key]) if group not in ("recipe","mutator","balance_change") else str(r[key])+":"+str(i),scope,rel,r
 for r in jlines("reference/riot_static/entities.jsonl"):
  yield "static_entity",r["reference_id"],"static_provider_definition","reference/riot_static/entities.jsonl",r
 for file,group,key in [("omni_tft_video_index.jsonl","external_video","external_video_id"),("omni_tft_evidence_locators.jsonl","external_question","question_ref")]:
  rel="workstreams/acquisition/reference/"+file
  for r in jlines(rel):yield group,r[key],"external_eval_locator_not_media",rel,r
def build(path,source_root=ROOT):
 fd,temp=tempfile.mkstemp(dir=path.parent,suffix=".sqlite");os.close(fd)
 try:
  with closing(sqlite3.connect(temp)) as db:
   db.executescript("""CREATE TABLE records(id INTEGER PRIMARY KEY, corpus TEXT NOT NULL, key TEXT NOT NULL, scope TEXT NOT NULL, path TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(corpus,key));CREATE INDEX record_corpus_idx ON records(corpus);CREATE VIRTUAL TABLE fulltext USING fts5(corpus,key,text,content='');""")
   for corpus,key,scope,rel,r in records(source_root):
    payload=json.dumps(r,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    rowid=db.execute("INSERT INTO records(corpus,key,scope,path,payload) VALUES(?,?,?,?,?)",(corpus,key,scope,rel,payload)).lastrowid
    db.execute("INSERT INTO fulltext(rowid,corpus,key,text) VALUES(?,?,?,?)",(rowid,corpus,key,payload))
   db.commit()
   if db.execute("pragma integrity_check").fetchone()!=("ok",):raise sqlite3.DatabaseError("catalog failed integrity check")
   counts=dict(db.execute("select corpus,count(*) from records group by corpus"))
  os.replace(temp,path);return counts
 finally:
  if os.path.exists(temp):os.unlink(temp)
def main():
 p=argparse.ArgumentParser();p.add_argument("--db",type=pathlib.Path,default=DEFAULT);p.add_argument("--limit",type=int,default=20);s=p.add_subparsers(dest="cmd",required=True)
 build_parser=s.add_parser("build");build_parser.add_argument("--source-root",type=pathlib.Path,default=ROOT,help="complete authorized local reference source tree");s.add_parser("stats")
 q=s.add_parser("search");q.add_argument("query");q.add_argument("--corpus")
 g=s.add_parser("get");g.add_argument("corpus");g.add_argument("key")
 a=p.parse_args();limit=max(1,min(500,a.limit))
 if a.cmd=="build":
  try:counts=build(a.db,a.source_root)
  except CatalogInputMissing as exc:build_parser.error(f"Missing catalog input {exc}. Public source checkout does not include all catalog inputs; pass --source-root pointing to a complete authorized local reference source tree.")
  except ValueError as exc:build_parser.error(f"Invalid catalog input: {exc}")
  print(json.dumps(counts,indent=2));return
 if not a.db.is_file():p.error(f"Catalog database not found: {a.db}. The public source checkout does not ship this database. Use --db with an authorized complete local release.")
 c=sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro",uri=True);c.row_factory=sqlite3.Row
 if a.cmd=="stats":
  for r in c.execute("select corpus,scope,count(*) rows from records group by corpus,scope"):print(json.dumps(dict(r)))
  return
 if a.cmd=="search":
  terms=re.findall(r"\w+",a.query,flags=re.UNICODE)
  if not terms:raise SystemExit("Enter a search term")
  expr=" AND ".join('"'+t+'"' for t in terms[:16])
  sql="SELECT r.* FROM fulltext JOIN records r ON r.id=fulltext.rowid WHERE fulltext MATCH ?";params=[expr]
  if a.corpus:sql+=" AND r.corpus=?";params.append(a.corpus)
  sql+=" ORDER BY bm25(fulltext),r.id LIMIT ?";params.append(limit)
 else:sql="SELECT * FROM records WHERE corpus=? AND key=?";params=[a.corpus,a.key]
 with closing(c):
  try:
   # Validate the whole bounded response before emitting any rows.
   rows=[json.dumps({"corpus":row["corpus"],"key":row["key"],"scope":row["scope"],"source_path":row["path"],"record":_parse(row["payload"])},ensure_ascii=False,separators=(",",":"),allow_nan=False) for row in c.execute(sql,params)]
  except ValueError:p.error("Catalog contains invalid JSON; rebuild it from validated local inputs.")
  for row in rows:print(row)
if __name__=="__main__":main()
