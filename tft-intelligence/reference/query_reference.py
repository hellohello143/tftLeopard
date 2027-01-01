#!/usr/bin/env python3
"""Read-only JSONL interface for agents. No game-time decisions are provided."""
import argparse,json,pathlib,sqlite3
def main():
 p=argparse.ArgumentParser();p.add_argument("--db",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parent/"reference.sqlite")
 p.add_argument("--limit",type=int,default=30);s=p.add_subparsers(dest="cmd",required=True)
 s.add_parser("stats");d=s.add_parser("detections");d.add_argument("--class-name",required=True);d.add_argument("--split",choices=["train","valid","test"])
 t=s.add_parser("terminal-traits");t.add_argument("--name")
 i=s.add_parser("image");i.add_argument("image_id")
 a=p.parse_args();limit=max(1,min(500,a.limit))
 if not a.db.is_file():p.error(f"Historical reference database not found: {a.db}. The public source checkout does not ship this database. Use --db with an authorized complete local release.")
 c=sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro",uri=True);c.row_factory=sqlite3.Row
 c.execute("pragma query_only=on")
 if a.cmd=="stats":
  for row in c.execute("select * from corpus_metadata"):print(json.dumps({"corpus":row["corpus_name"],**json.loads(row["metadata_json"])},ensure_ascii=False))
  return
 if a.cmd=="detections":
  sql="select d.*,i.image_url,i.image_sha256_from_lfs from detection_reference d join image_reference i using(image_id) where lower(class_name)=lower(?)";params=[a.class_name]
  if a.split:sql+=" and d.source_split=?";params.append(a.split)
  sql+=" order by d.label_id limit ?";params.append(limit)
 elif a.cmd=="terminal-traits":
  sql="select * from complete_terminal_trait_summary";params=[]
  if a.name:sql+=" where lower(source_trait_name)=lower(?)";params.append(a.name)
  sql+=" order by observed_participants desc limit ?";params.append(limit)
 else:
  sql="select * from image_reference where image_id=?";params=[a.image_id]
 for row in c.execute(sql,params): print(json.dumps(dict(row),ensure_ascii=False,separators=(",",":")))
if __name__=="__main__":main()
