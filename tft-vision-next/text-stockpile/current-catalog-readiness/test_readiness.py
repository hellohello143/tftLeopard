"""Generated manifest/version metadata fixtures; no source payloads accessed."""
import contextlib
import copy
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import readiness as r

SCOPE={"marketing_patch":"19.2","set_id":"19","channel":"live_global","platform":"pc","region":"NA","locale":"en_US","queue":"ranked","cdn_version":"16.24.1","client_build":None}
class Readiness(unittest.TestCase):
    def setup_fixture(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.db=self.root/"version.sqlite"
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.executescript("""CREATE TABLE version_catalog(version TEXT PRIMARY KEY,ordinal INT,list_sha256 TEXT);
                CREATE TABLE entities(payload TEXT);INSERT INTO entities VALUES('SECRET');""")
            for i,v in enumerate(("16.24.1","16.23.1")):c.execute("INSERT INTO version_catalog VALUES(?,?,?)",(v,i,"a"*64))
            c.commit()
        self.ref=self.root/"tft-intelligence/reference/riot_static/manifest.json"
        self.item=self.root/"tft-intelligence/workstreams/items/items_manifest.json"
        self.ref.parent.mkdir(parents=True);self.item.parent.mkdir(parents=True)
        self.refdoc={"sources":[{"url":f"https://ddragon.leagueoflegends.com/cdn/16.24.1/data/en_US/tft-{k}.json",
               "kind":k,"cdn_version":"16.24.1","provider_reported_version":"16.24.1","sha256":"b"*64,"bytes":50,"rows":2}
              for k in r.CORE if k!="item"]}
        self.itemdoc={"sources":[{"url":"https://ddragon.leagueoflegends.com/cdn/16.24.1/data/en_US/tft-item.json",
                      "source_id":"dd:16.24.1","locale":"en_US","version_path":"16.24.1","source_version_field":"16.24.1","raw_sha256":"c"*64,"bytes":40}]}
        self.write()
        self.obs=self.root/"observations.json"
        d=json.loads(r.OBS_PATH.read_text())
        v=next(x for x in d["records"] if x["url"]==r.URLS[3]);v["facts"]["count"]=2;v["canonical_observed_json_sha256"]=r.canonical_sha(["16.24.1","16.23.1"])
        self.obs.write_text(json.dumps(d))
    def setUp(self):self.setup_fixture()
    def write(self):
        self.ref.write_text(json.dumps(self.refdoc));self.item.write_text(json.dumps(self.itemdoc))
    def result(self,**kw):return r.audit(self.root,self.db,SCOPE|kw,self.obs)
    def test_split_core_metadata_complete_not_exact_build(self):
        z=self.result()
        self.assertEqual(z["exact_response_metadata_count"],8)
        self.assertEqual(z["version_catalog"]["status"],"canonical_observation_matches_local_list")
        self.assertIsNone(z["verified_game_build"])
        self.assertFalse(z["global_pc_build_verified"])
        self.assertFalse(z["post_hotfix_mapping_verified"])
        self.assertFalse(z["set_queue_membership_verified"])
        self.assertEqual(z["entity_payload_rows_read"],0)
    def test_exact_label_alias_rejects_no_fallback(self):
        z=self.result(marketing_patch="16.24.1",cdn_version="19.2.0")
        self.assertIn("requested_marketing_scope_not_exact_observed_scope",z["unresolved_reasons"])
        self.assertIn("requested_cdn_is_not_observed_generic_first_version",z["unresolved_reasons"])
        self.assertEqual(z["exact_response_metadata_count"],0)
    def test_cn_mobile_pbe_global_and_removed_locale_not_equivalent(self):
        for kw in ({"channel":"PBE"},{"platform":"mobile"},{"region":"CN"}):
            self.assertIn("requested_channel_platform_region_not_supported",self.result(**kw)["unresolved_reasons"])
        z=self.result(region="global");self.assertIn("no_global_regional_client_mapping",z["unresolved_reasons"])
        z=self.result(locale="el_GR");self.assertIn("locale_removed_in_tft_unreal_exports",z["unresolved_reasons"])
        self.assertEqual(z["exact_response_metadata_count"],0)
    def test_no_queue_or_declared_build_promoted(self):
        z=self.result(queue="placeholder",client_build="19.2.0")
        self.assertIn("queue_scope_not_explicit",z["unresolved_reasons"])
        self.assertIsNone(z["verified_game_build"])
        self.assertFalse(z["set_queue_membership_verified"])
    def test_missing_or_duplicate_item_metadata(self):
        self.itemdoc["sources"]*=2;self.write()
        z=self.result();self.assertEqual(z["exact_response_metadata_count"],7)
        self.assertIn("exact_core_response_metadata_incomplete",z["unresolved_reasons"])
    def test_reordered_local_list_and_no_entity_permission(self):
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.execute("UPDATE version_catalog SET ordinal=1-ordinal");c.commit()
            c.set_authorizer(r.authorizer)
            with self.assertRaises(sqlite3.DatabaseError):c.execute("SELECT payload FROM entities")
        z=self.result()
        self.assertEqual(z["version_catalog"]["status"],"local_and_observed_list_differ")
        self.assertNotIn("SECRET",json.dumps(z))
    def test_official_fact_pin_change_refuses(self):
        d=json.loads(self.obs.read_text());d["records"][0]["facts"]["unreal_migration_start_marketing_patch"]="20.0";self.obs.write_text(json.dumps(d))
        with self.assertRaises(ValueError):self.result()

if __name__=="__main__":unittest.main()
