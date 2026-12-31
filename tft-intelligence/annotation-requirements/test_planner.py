"""Generated metadata receipts only, no actual source/annotation data."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import planner as p

SCOPE={"set_id":"fixture","game_version":"fixture.1","queue":"fixture","locale":"en_US","hud_layout":"fixture640","dataset_class":"synthetic"}
REQ={"scope":SCOPE,"purpose":"offline_annotation_planning","packs":[],"fields":["economy.gold","summary.gold_left","unit.track_id","shop.slot_occupied","unobservable.prng_seed"],"receipts":[]}
class Planner(unittest.TestCase):
    def setUp(self):self.o,self.c,self.h=p.load()
    def receipt(self,field,kind="still",stage="reviewed_metadata",scope=None,known=1,unavailable=0,conditions=None,auth=True,hashchar="a"):
        return dict(field_id=field,source_kind=kind,scope=scope or copy.deepcopy(SCOPE),source_sha256=hashchar*64,stage=stage,
                    local_analysis_authorized_declared=auth,
                    conditions=conditions if conditions is not None else self.c[field]["required_conditions"],
                    review=None if stage=="source_only" else dict(annotation_receipt_sha256="b"*64,
                    independent_human_review_declared=True,visible_known=known,explicit_unavailable=unavailable,independent_groups=1))
    def rows(self,receipts=(),**kw):
        return {r["field_id"]:r for r in p.plan(REQ|kw|{"receipts":list(receipts)},self.o,self.c,self.h)["fields"]}
    def test_full_pack_dictionary_and_forbidden(self):
        self.assertEqual(len(self.c),56)
        self.assertEqual(len({r["pack"] for r in self.c.values()}),9)
        z=self.rows(fields=["unobservable.prng_seed","capture.source_id","not.real.field"])
        self.assertEqual(z["unobservable.prng_seed"]["readiness"],"intentionally_unobservable")
        self.assertEqual(z["capture.source_id"]["readiness"],"not_curated_no_collection_recipe")
        self.assertEqual(z["not.real.field"]["readiness"],"unknown_field_id")
    def test_terminal_never_satisfies_visual_or_timeline(self):
        terminal=SCOPE|{"locale":"not_applicable","hud_layout":"not_applicable"}
        r=[self.receipt("economy.gold","terminal_api",scope=terminal),self.receipt("summary.gold_left","terminal_api",scope=terminal),
           self.receipt("unit.track_id","still")]
        z=self.rows(r)
        self.assertEqual(z["economy.gold"]["receipt_metadata_counts"]["source_kind_incompatible"],1)
        self.assertEqual(z["unit.track_id"]["receipt_metadata_counts"]["source_kind_incompatible"],1)
        self.assertEqual(z["summary.gold_left"]["readiness"],"compatible_positive_review_metadata_attested")
    def test_scope_mismatch_and_authorization(self):
        r=[self.receipt("economy.gold",scope=SCOPE|{"game_version":"fixture.2"}),
           self.receipt("economy.gold",scope=SCOPE|{"dataset_class":"real"},hashchar="c"),
           self.receipt("economy.gold",auth=False,hashchar="d")]
        z=self.rows(r)["economy.gold"]
        self.assertEqual(z["receipt_metadata_counts"]["scope_mismatch"],2)
        self.assertEqual(z["receipt_metadata_counts"]["authorization_not_declared"],1)
        self.assertEqual(z["readiness"],"no_compatible_authorized_source_metadata")
    def test_source_only_missing_conditions_unavailable_and_positive_distinct(self):
        r=[self.receipt("economy.gold",stage="source_only"),
           self.receipt("shop.slot_occupied",conditions=[],known=0,unavailable=2),
           self.receipt("unit.track_id",kind="video",conditions=["own_pov_confirmed"])]
        z=self.rows(r)
        self.assertEqual(z["economy.gold"]["readiness"],"compatible_source_declared_labels_missing")
        self.assertEqual(z["shop.slot_occupied"]["readiness"],"review_metadata_unavailable_only")
        self.assertEqual(z["unit.track_id"]["readiness"],"positive_review_metadata_conditions_missing")
        self.assertIn("contiguous_context_reviewed",z["unit.track_id"]["missing_positive_review_conditions"])
    def test_shape_not_actual_evidence_and_no_hash_echo(self):
        r=self.receipt("economy.gold")
        z=p.plan(REQ|{"receipts":[r]},self.o,self.c,self.h)
        self.assertFalse(z["actual_evidence_validated"])
        self.assertFalse(z["rights_verified"])
        self.assertFalse(z["model_capability_verified"])
        self.assertNotIn("a"*64,json.dumps(z))
        self.assertNotIn("b"*64,json.dumps(z))
    def test_bounds_duplicate_and_unattested_claim_rejected(self):
        r=self.receipt("economy.gold")
        with self.assertRaises(ValueError):self.rows([r,r])
        u=copy.deepcopy(r);u["review"]["independent_human_review_declared"]=False
        with self.assertRaises(ValueError):self.rows([u])
        u=copy.deepcopy(r);u["review"]["visible_known"]=True
        with self.assertRaises(ValueError):self.rows([u])
        with self.assertRaises(ValueError):self.rows(purpose="live_play")
    def test_curated_lint_refuses_changed_ontology(self):
        with tempfile.TemporaryDirectory() as d:
            o=Path(d)/"fields.json";o.write_bytes(p.ONTOLOGY.read_bytes()+b"\n")
            with self.assertRaises(ValueError):p.load(o)

if __name__=="__main__":unittest.main()
