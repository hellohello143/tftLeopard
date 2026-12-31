"""Tests operate solely on the project's deliberately generated Atlas example and mutations."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

import availability as a

EXAMPLE=Path(__file__).resolve().parent.parent/"example"/"synthetic.sqlite"
def request():
    with contextlib.closing(sqlite3.connect(EXAMPLE.as_uri()+"?mode=ro",uri=True)) as c:
        digest=c.execute("SELECT value FROM release_meta WHERE key='payload_sha256'").fetchone()[0]
        run=c.execute("SELECT config_sha256 FROM runs WHERE id='run-v1'").fetchone()[0]
    return dict(release_payload_sha256=digest,patch_id="demo",set_id="synthetic-set",game_version="fixture.1",
                queue="fixture",locale="en_US",run_id="run-v1",run_config_sha256=run,dataset_class="synthetic",split="unsplit",
                fields=["economy.gold","item.transfer_observed","outcome.placement","shop.slot.champion","absent.field"])

class Availability(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"example.sqlite";shutil.copyfile(EXAMPLE,self.db)
        self.q=request()
    def result(self,**kw):return a.summary(self.db,self.q|kw)
    def mutate(self,sql):
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            for name, in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
                c.execute('DROP TRIGGER "'+name+'"')
            c.executescript(sql);c.commit()
    def test_observed_candidate_api_occluded_and_no_assertion(self):
        z=self.result();by={x["field"]:x for x in z["fields"]}
        self.assertEqual(z["games_in_patch_class_split"],1)
        self.assertEqual(by["economy.gold"]["assertion_count"],3)
        self.assertEqual(by["economy.gold"]["disposition_counts"]["known_observed"],2)
        self.assertEqual(by["item.transfer_observed"]["disposition_counts"]["known_derived_not_observed"],1)
        self.assertEqual(by["absent.field"]["disposition_counts"]["explicit_unknown"],0)
        self.assertEqual({r["mode"]:r["assertions"] for r in by["economy.gold"]["mode_status_access_counts"]},{"observed":2,"annotated":1})
        self.assertEqual(by["item.transfer_observed"]["mode_status_access_counts"][0]["mode"],"derived")
        self.assertEqual(by["item.transfer_observed"]["evidence_link_counts"]["lineage_edge_only"],1)
        self.assertEqual(by["outcome.placement"]["mode_status_access_counts"][0]["access"],"retrospective")
        self.assertEqual(by["shop.slot.champion"]["mode_status_access_counts"][0]["status"],"not_visible")
        self.assertEqual(by["absent.field"]["availability"],"no_assertion_recorded")
    def test_scopes_never_relax(self):
        for change in ({"patch_id":"Demo"},{"game_version":"fixture.2"},{"run_id":"other"},{"run_config_sha256":"a"*64},
                       {"release_payload_sha256":"b"*64},{"locale":"EN_US"}):
            with self.assertRaises(ValueError):self.result(**change)
        for change in ({"dataset_class":"real"},{"split":"train"},{"fields":["Economy.gold"]}):
            z=self.result(**change)
            self.assertTrue(all(x["assertion_count"]==0 for x in z["fields"]))
    def test_separate_withheld_unknown_missing_from_known(self):
        self.mutate("""UPDATE facts SET value=NULL,status='redacted' WHERE field='shop.slot.champion';
                        UPDATE facts SET value=NULL,status='unknown' WHERE field='item.transfer_observed';""")
        rows={r["field"]:r["mode_status_access_counts"] for r in self.result()["fields"]}
        self.assertEqual(rows["shop.slot.champion"][0]["status"],"redacted")
        self.assertEqual(rows["item.transfer_observed"][0]["status"],"unknown")
        self.assertEqual(rows["absent.field"],[])
        summary={x["field"]:x["disposition_counts"] for x in self.result()["fields"]}
        self.assertEqual(summary["shop.slot.champion"]["withheld_redacted"],1)
        self.assertEqual(summary["item.transfer_observed"]["explicit_unknown"],1)
    def test_no_private_values_or_paths_even_if_mutated(self):
        self.mutate("""UPDATE sources SET locator='PRIVATE_LOCATOR',rights_note='PRIVATE_RIGHTS_NOTE';
          UPDATE facts SET value='"SECRET_VALUE"' WHERE status='known'; UPDATE facts SET note='PRIVATE_NOTE';
          UPDATE evidence SET pointer='PRIVATE_POINTER';""")
        out=json.dumps(self.result())
        for token in ("PRIVATE","SECRET","example.sqlite","run-v1"):
            self.assertNotIn(token,out)
        with contextlib.closing(sqlite3.connect(self.db)) as c:
            c.set_authorizer(a.authorizer)
            for sql in ("SELECT value FROM facts","SELECT locator FROM sources","SELECT rights_note FROM sources","SELECT pointer FROM evidence",
                        "SELECT confidence FROM facts","SELECT canonical_key FROM games","DELETE FROM facts"):
                with self.assertRaises(sqlite3.DatabaseError):c.execute(sql)
    def test_cross_class_or_dangling_evidence_rejects(self):
        self.mutate("UPDATE sources SET dataset_class='real'")
        with self.assertRaises(ValueError):self.result()
        shutil.copyfile(EXAMPLE,self.db)
        self.mutate("UPDATE fact_evidence SET evidence_id='missing-source'")
        with self.assertRaises(ValueError):self.result()
    def test_shared_evidence_counts_distinct_claims(self):
        # Two different evidence spans from the same source kind+rights should count once per claim.
        self.mutate("""INSERT INTO evidence SELECT 'new-evidence',game_id,source_id,segment_id,src_start_ms,src_end_ms,bbox,pointer
            FROM evidence WHERE id=(SELECT fe.evidence_id FROM fact_evidence fe JOIN facts f ON f.id=fe.fact_id WHERE f.field='economy.gold' ORDER BY fe.id LIMIT 1);
            INSERT INTO fact_evidence SELECT 'new-link',fe.fact_id,'new-evidence' FROM fact_evidence fe JOIN facts f ON f.id=fe.fact_id WHERE f.field='economy.gold' ORDER BY fe.id LIMIT 1;""")
        out=self.result(fields=["economy.gold"])["fields"][0]
        self.assertEqual(out["assertion_count"],3)
        self.assertEqual(out["direct_source_counts"][0]["assertions_with_source"],3)
    def test_input_and_incompatible_database(self):
        for delta in ({"fields":["economy.gold","economy.gold"]},{"fields":["x;drop"]},{"fields":[]},{"field":"invalid"},
                      {"dataset_class":"both"},{"split":"all"}):
            with self.assertRaises(ValueError):self.result(**delta)
        with self.assertRaises(ValueError):a.read_request(io.BytesIO(b'{"x":1,"x":2}'))
        self.mutate("ALTER TABLE sources RENAME TO old_sources; CREATE VIEW sources AS SELECT * FROM old_sources;")
        with self.assertRaises(ValueError):self.result()

if __name__=="__main__": unittest.main()
