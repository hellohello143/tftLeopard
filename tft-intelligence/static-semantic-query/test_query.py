import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from query import *
V="16.24.1";LOC="en_US";K="champion";H="a"*64
URL=f"https://ddragon.leagueoflegends.com/cdn/{V}/data/en_US/tft-{K}.json"
def make_row(i,extra):
    r={"reference_id":f"fixture-{i}","kind":K,"cdn_version":V,"locale":LOC,"provider_reported_version":V,
       "scope":"static_reference_not_observation","source_url":URL,"source_sha256":H,"provider_key":f"k{i}",
       "provider_id":"id_ambiguous" if i in (1,2) else f"id_{i}","name":"shared" if i in (1,2) else f"name_{i}"}
    return r|extra
def make_req(**kw):
    return {"scope":"static_provider_reference_only","version":V,"locale":LOC,"kind":K,"filters":{"cost":0},"mode":"coverage","offset":0,"limit":10}|kw
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.rows=[make_row(1,{"cost":0,"tier":0}),make_row(2,{"cost":0,"tier":1}),make_row(3,{"cost":None}),
                   make_row(4,{}),make_row(5,{"cost":False}),make_row(6,{"cost":1})]
        p=self.root/STATIC_PATH;p.parent.mkdir(parents=True);p.write_text("".join(json.dumps(r)+"\n" for r in self.rows));self.rh=sha(p.read_bytes())
        m=self.root/STATIC_MANIFEST;m.write_text(json.dumps({"row_count":len(self.rows),"sources":[{"kind":K,"cdn_version":V,"provider_reported_version":V,"url":URL,"sha256":H,"bytes":1234,"rows":len(self.rows)}]}));self.mh=sha(m.read_bytes())
        self.db=self.root/'catalog.sqlite';c=sqlite3.connect(self.db)
        c.execute("CREATE TABLE records (corpus TEXT,key TEXT,scope TEXT,path TEXT,payload TEXT)")
        c.executemany("INSERT INTO records VALUES(?,?,?,?,?)",[("static_entity",r["reference_id"],"static_provider_definition",STATIC_PATH,json.dumps(r)) for r in self.rows])
        c.execute("INSERT INTO records VALUES(?,?,?,?,?)",("terminal","private", "terminal","private","{\"secret\":\"do not return\"}"))
        c.commit();c.close()
    def tearDown(self):self.tmp.cleanup()
    def run_q(self,q):return run(q,root=self.root,db=self.db,manifest_sha=self.mh,row_sha=self.rh)
    def test_static_zero_null_missing_invalid_and_ambiguous(self):
        r=self.run_q(make_req())
        self.assertEqual((r["matching_definitions"],r["unresolved_definitions"],r["not_matching_definitions"]),(2,3,1))
        self.assertEqual(r["coverage"]["cost"],{"valid":3,"missing":1,"null":1,"invalid":1})
        self.assertEqual(r["ambiguous_provider_id_groups"],1)
        self.assertEqual(r["query_resolution"],"ambiguous_multiple")
        self.assertNotIn("local_definition_rows",r);self.assertNotIn("fixture-",json.dumps(r))
    def test_exact_row_filter_and_page(self):
        r=self.run_q(make_req(mode="rows_local",offset=1,limit=1))
        self.assertEqual(len(r["local_definition_rows"]),1)
        self.assertEqual(r["local_definition_rows"][0]["catalog_ref"],"fixture-2")
        self.assertEqual(r["local_definition_rows"][0]["fields"]["cost"],{"status":"valid","value":0})
        self.assertEqual(r["matching_definitions"],2)
    def test_exact_scope_and_no_fallback(self):
        self.assertEqual(self.run_q(make_req(version="16.24.2"))["status"],"exact_snapshot_unavailable")
        for q in (make_req(scope="terminal"),make_req(version="19.2"),make_req(locale="fr_FR"),make_req(filters={"cost":False}),make_req(filters={"not_defined":3})):
            with self.assertRaises(ValueError):self.run_q(q)
    def test_unknown_is_not_no_match(self):
        r=self.run_q(make_req(filters={"cost":8}))
        self.assertEqual(r["matching_definitions"],0);self.assertEqual(r["unresolved_definitions"],3)
        self.assertEqual(r["query_resolution"],"unknown_possible_additional")
        r=self.run_q(make_req(filters={"provider_key":"k6","cost":1}))
        self.assertEqual(r["query_resolution"],"one_definition")
    def test_catalog_canonical_exact_type_parity(self):
        c=sqlite3.connect(self.db)
        r=self.rows[4].copy();r["cost"]=0
        c.execute("update records set payload=? where key=?",(json.dumps(r),r["reference_id"]));c.commit();c.close()
        with self.assertRaisesRegex(ValueError,"differs"):self.run_q(make_req())
    def test_catalog_missing_and_pin_mismatch(self):
        c=sqlite3.connect(self.db);c.execute("delete from records where key='fixture-2'");c.commit();c.close()
        with self.assertRaisesRegex(ValueError,"incomplete"):self.run_q(make_req())
        with self.assertRaisesRegex(ValueError,"checksum"):run(make_req(),root=self.root,db=self.db,manifest_sha=self.mh,row_sha="f"*64)
    def test_item_exact_source_and_no_hint_semantics(self):
        r={"ref":"item-reference","source_id":"dd:"+V,"provider_item_id":"item-a","source_key":"source-a","display_name":"Label","class_hints":["heuristic"]}
        p=self.root/ITEM_PATH;p.parent.mkdir(parents=True);raw=(json.dumps(r)+"\n").encode();p.write_bytes(raw)
        m=self.root/ITEM_MANIFEST;m.write_text(json.dumps({"tables":[{"file":"riot_items.jsonl","rows":1,"bytes":len(raw),"sha256":sha(raw)}],"sources":[{"source_id":"dd:"+V,"locale":LOC,"version_path":V,"source_version_field":V,"url":f"https://ddragon.leagueoflegends.com/cdn/{V}/data/en_US/tft-item.json","bytes":123,"raw_sha256":H}]}))
        c=sqlite3.connect(self.db);c.execute("insert into records values(?,?,?,?,?)",("riot_item",r["ref"],"static_provider_definition",ITEM_PATH,json.dumps(r)));c.commit();c.close()
        out=run(make_req(kind="item",filters={"provider_id":"item-a"},mode="rows_local"),root=self.root,db=self.db,manifest_sha=sha(m.read_bytes()),row_sha=sha(raw))
        self.assertEqual(out["matching_definitions"],1);self.assertNotIn("heuristic",json.dumps(out))
        with self.assertRaises(ValueError):run(make_req(kind="item",filters={"class_hints":"heuristic"}),root=self.root,db=self.db,manifest_sha=sha(m.read_bytes()),row_sha=sha(raw))

if __name__=="__main__":unittest.main()
