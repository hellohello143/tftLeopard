"""Generated metadata fixtures only, no real source/terminal payload reads."""
import contextlib
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

import align as a
from test_query_v2 import make

BASE={"corpus":"ranked2022","publisher_revision":2,"source_version":{"kind":"filename_build","value":"12.23"},
      "set_id":"8","queue":"ranked_fixture","locale":"en_US","catalog_version":"12.23.1","catalog_kind":"champion",
      "source_namespace":"ranked2022_unit_dictionary_key","namespace_prefix":"TFT8_","bridge":None}
class Alignment(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.exports={c:make(self.root,c) for c in a.CORPORA}
        self.static=self.root/"static.sqlite"
        with contextlib.closing(sqlite3.connect(self.static)) as c:
            c.executescript("""CREATE TABLE version_catalog(version TEXT PRIMARY KEY,list_sha256 TEXT);
              CREATE TABLE sources(version TEXT,kind TEXT,url TEXT PRIMARY KEY,sha256 TEXT,bytes INT,provider_version TEXT,status TEXT,n_rows INT);
              CREATE TABLE entities(id TEXT,name TEXT,payload TEXT);INSERT INTO entities VALUES ('SECRET_ID','SECRET_NAME','SECRET_PAYLOAD');""")
            for v in ("12.23.1","13.1.1"):
                c.execute("INSERT INTO version_catalog VALUES(?,?)",(v,"c"*64))
                for k in ("champion","trait"):
                    c.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?,?)",
                        (v,k,f"https://ddragon.leagueoflegends.com/cdn/{v}/data/en_US/tft-{k}.json","d"*64,100,v,"ok",5))
            c.commit()
    def resolve(self,**kw):return a.plan(self.root,self.static,BASE|kw)
    def change(self,sql):
        with contextlib.closing(sqlite3.connect(self.static)) as c:c.executescript(sql);c.commit()
    def bridge(self,q=None):
        q=q or BASE
        return {k:q[k] for k in ("publisher_revision","source_version","set_id","queue","locale","catalog_version","catalog_kind","source_namespace","namespace_prefix")}|{
            "review_receipt_sha256":"e"*64,"independent_review_declared":True,"completed_game_scope_declared":True,
            "source_archive_sha256":"a"*64,"verified_game_build_declared":"12.23.456","snapshot_sha256":"d"*64,
            "catalog_namespace":"exact_provider_id","exact_key_mapping_declared":True,
            "set_queue_membership_review_declared":True,"no_ambiguous_or_placeholder_keys_declared":True}
    def test_snapshot_present_but_build_bridge_missing(self):
        z=self.resolve()
        self.assertEqual(z["reasons"],["independent_build_and_namespace_bridge_required"])
        self.assertFalse(z["game_build_verified"])
        self.assertEqual(z["entity_rows_read"],0);self.assertEqual(z["terminal_rows_read"],0)
    def test_compatible_shape_never_join_or_verified_game_fact(self):
        z=self.resolve(bridge=self.bridge())
        self.assertEqual(z["status"],"bridge_metadata_compatible_for_independent_local_review")
        for k in ("join_executed","game_build_verified","rights_verified","set_queue_membership_verified","temporal_alignment_available"):
            self.assertFalse(z[k])
        self.assertEqual(z["entity_matches_verified"],0)
        self.assertNotIn("e"*64,json.dumps(z))
        self.assertNotIn("12.23.456",json.dumps(z))
    def test_exact_snapshot_no_nearest_or_wrong_locale(self):
        self.change("DELETE FROM sources WHERE version='12.23.1' AND kind='champion'")
        z=self.resolve();self.assertIn("exact_snapshot_endpoint_missing_or_ambiguous",z["reasons"])
        self.assertIsNone(z["static_snapshot_metadata"])
        self.assertIn("archive_locale_not_supported",self.resolve(locale="ja_JP")["reasons"])
    def test_recorded_unavailable_or_provider_mismatch(self):
        self.change("UPDATE sources SET status='http_403' WHERE version='12.23.1' AND kind='champion'")
        self.assertIn("exact_snapshot_recorded_unavailable",self.resolve()["reasons"])
        self.change("UPDATE sources SET status='ok',provider_version='13.1.1' WHERE version='12.23.1' AND kind='champion'")
        self.assertIn("provider_version_mismatch",self.resolve()["reasons"])
    def test_bridge_digest_scope_and_namespace(self):
        for x,reason in (("source_archive_sha256","bridge_source_archive_mismatch"),("snapshot_sha256","bridge_snapshot_digest_mismatch")):
            b=self.bridge();b[x]="f"*64
            self.assertIn(reason,self.resolve(bridge=b)["reasons"])
        b=self.bridge();b["queue"]="other";self.assertIn("bridge_scope_mismatch",self.resolve(bridge=b)["reasons"])
        b=self.bridge();b["namespace_prefix"]="TFT9_";self.assertIn("bridge_scope_mismatch",self.resolve(bridge=b)["reasons"])
        self.assertIn("exact_namespace_adapter_not_curated",self.resolve(source_namespace="numeric_item_id",namespace_prefix=None)["reasons"])
        self.assertIn("publisher_revision_mismatch",self.resolve(publisher_revision=3)["reasons"])
    def test_placeholder_or_ambiguity_and_raw_facet_refuses(self):
        for delta in ({"set_id":"unknown"},{"queue":"any"},{"namespace_prefix":"TFT0_"},{"source_version":{"kind":"source_reported_patch","value":"12.23"}}):
            with self.assertRaises(ValueError):self.resolve(**delta)
        b=self.bridge();b["no_ambiguous_or_placeholder_keys_declared"]=False
        with self.assertRaises(ValueError):self.resolve(bridge=b)
    def test_source_rows_and_private_values_denied(self):
        with contextlib.closing(sqlite3.connect(self.static)) as c:
            c.set_authorizer(a.authorizer)
            for sql in ("SELECT payload FROM entities","SELECT id FROM entities","SELECT name FROM entities","DELETE FROM sources"):
                with self.assertRaises(sqlite3.DatabaseError):c.execute(sql)
        out=json.dumps(self.resolve())
        self.assertNotIn("SECRET",out)
        self.assertNotIn(str(self.root),out)
        self.assertNotIn("https://",out)

if __name__=="__main__":unittest.main()
