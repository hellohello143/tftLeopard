#!/usr/bin/env python3
"""Import only anonymous terminal trait/placement summaries from pinned CC0 repository.
No match IDs, player identifiers, names, or inferred round history are exported.
Input DB is verified byte-for-byte and opened read-only. 
"""
import argparse,collections,hashlib,json,pathlib,sqlite3
REV="cd6479ce45a78c7540af6be9ae8d2105c6786c82"
SHA256="373dc7ec2b54254d0bc58d952a353052c9be474c08582382f5126eede156ac23"
SOURCE=f"https://github.com/WanleiZhang/TFT/tree/{REV}"
def main():
 a=argparse.ArgumentParser();a.add_argument("db",type=pathlib.Path);a.add_argument("out",type=pathlib.Path);args=a.parse_args()
 assert hashlib.sha256(args.db.read_bytes()).hexdigest()==SHA256
 db=sqlite3.connect(args.db.resolve().as_uri()+"?mode=ro",uri=True)
 assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
 args.out.mkdir(parents=True,exist_ok=True)
 groups=db.execute("SELECT match_id,max(data_version),count(*) FROM Match GROUP BY match_id ORDER BY min(id)").fetchall()
 group_rows=[]; participant_rows=[]; trait_rows=[]; completeness=collections.Counter(); counts=collections.Counter()
 for n,(mid,version,source_rows) in enumerate(groups,1):
  gid=f"legacy-cc0-{n:04d}"
  # Sort by source rowid, not player identifier. Never SELECT identifiers of individuals.
  fields=",".join(["placement","data_version"]+[f"trait{i},trait{i}_n" for i in range(1,11)])
  records=db.execute(f"SELECT {fields} FROM Participant WHERE match_id=? ORDER BY rowid",(mid,)).fetchall()
  placements=[r[0] for r in records]
  complete=len(records)==8 and sorted(placements)==list(range(1,9))
  status="complete_8_distinct_valid_placements" if complete else "partial_or_invalid_placements"
  completeness[status]+=1
  group_rows.append({"match_group":gid,"source_match_rows":source_rows,"observed_participants":len(records),"source_api_data_version":version,"patch":None,"set":None,"source_status":status,"scope":"terminal_only"})
  for i,r in enumerate(records,1):
   pid=f"{gid}-p{i:02d}"; placement=r[0]; valid=isinstance(placement,int) and 1<=placement<=8
   participant_rows.append({"participant_id":pid,"match_group":gid,"placement":placement if valid else None,"source_placement":placement,"placement_quality":"valid_range" if valid else "invalid_source","source_participant_data_version":r[1],"scope":"terminal_only","set":None,"patch":None})
   counts["valid_placement" if valid else "invalid_placement"]+=1
   for j in range(10):
    name,orig_n=r[2+j*2:4+j*2]
    if name is None or str(name).strip() in ("","None","NULL"):continue
    if isinstance(orig_n,int):parsed_n=orig_n
    elif isinstance(orig_n,str) and orig_n.strip().isdigit():parsed_n=int(orig_n)
    else:parsed_n=None
    trait_rows.append({"participant_id":pid,"match_group":gid,"source_slot":j+1,"source_trait_name":name,"source_trait_n_raw":orig_n,"source_trait_n_integer":parsed_n,"trait_semantics":"as_reported_by_source","scope":"terminal_only"})
 for name,rows in [("match_groups",group_rows),("participant_outcomes",participant_rows),("trait_values",trait_rows)]:
  with (args.out/(name+".jsonl")).open("w") as f:
   for row in rows:f.write(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n")
 stats={"source":SOURCE,"source_db_sha256":SHA256,"repository_license":"CC0-1.0","unique_match_groups":len(group_rows),"source_match_table_rows":sum(g["source_match_rows"] for g in group_rows),"participant_outcomes":len(participant_rows),"trait_values":len(trait_rows),"distinct_source_trait_names":len(set(t["source_trait_name"] for t in trait_rows)),"match_coverage":dict(completeness),"placement_quality":dict(counts),"patch_known":False,"source_video_matches":0,"public_redistribution_upstream_policy_review_needed":True}
 (args.out/"stats.json").write_text(json.dumps(stats,indent=2)+"\n");print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
