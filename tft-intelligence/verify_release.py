#!/usr/bin/env python3
"""Offline release checks. Tests never fetch external footage or use tokens."""
import argparse,collections,json,pathlib,re,sqlite3,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parent
SUITES={"ontology":["test_ontology"],"items":["test_items"],"acquisition":["test_acquisition"],"schema":["test_tftdb","test_agent"],"vision":["test_vision","test_integration","test_grant_pipeline"],"quality":["test_quality"]}
def main():
 p=argparse.ArgumentParser();p.add_argument("--ui",action="store_true");p.add_argument("--report",type=pathlib.Path);a=p.parse_args()
 result={}
 for folder,mods in SUITES.items():
  if folder=="quality" and a.ui:mods=mods+["test_reviewer"]
  r=subprocess.run([sys.executable,"-B","-m","unittest","-v",*mods],cwd=ROOT/"workstreams"/folder,capture_output=True,text=True,timeout=180)
  combined=r.stdout+r.stderr; ran=re.search(r"Ran (\d+) tests?",combined)
  result[folder]={"passed":r.returncode==0,"tests":int(ran.group(1)) if ran else None,"log":combined}
  print(folder,"PASS" if r.returncode==0 else "FAIL",result[folder]["tests"],flush=True)
  if r.returncode:print(combined,file=sys.stderr)
 metadata={}
 for file,tables in [(ROOT/"reference/reference.sqlite",{"image_reference":1581,"detection_reference":3038,"legacy_match_group":617,"legacy_participant":4858,"legacy_trait":40751}),(ROOT/"catalog.sqlite",{"records":5647})]:
  c=sqlite3.connect(file.resolve().as_uri()+"?mode=ro",uri=True)
  assert c.execute("pragma integrity_check").fetchone()==("ok",)
  assert c.execute("pragma foreign_key_check").fetchall()==[]
  value={t:c.execute("select count(*) from "+t).fetchone()[0] for t in tables}
  if file.name=="catalog.sqlite":
   counts=dict(c.execute("select corpus,count(*) from records group by corpus"))
   assert counts=={"balance_change":10,"community_item":2548,"external_question":500,"external_video":51,"field":359,"item_event":32,"mutator":57,"recipe":337,"riot_item":510,"static_entity":1243}
   assert value["records"]==sum(counts.values()); value["by_corpus"]=counts
  else:assert value==tables
  metadata[file.name]=value;c.close()
 count=sum(x["tests"] or 0 for x in result.values())
 report={"all_passed":all(x["passed"] for x in result.values()),"regression_test_count":count,"scope":"software regression checks; not real-game extraction accuracy","suites":result,"reference_db":metadata}
 if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
 print("TOTAL",count,"PASS" if report["all_passed"] else "FAIL")
 if not report["all_passed"]:raise SystemExit(1)
if __name__=="__main__":main()
