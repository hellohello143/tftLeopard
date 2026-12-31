"""Generated source metadata only; no footage or actual rights records."""
import copy
import json
import unittest
import cohort as c

def source(n,role="train",**kw):
    return dict(asset_sha256=f"{n:064x}",role=role,dataset_class="synthetic",platform="windows_desktop",channel="global_live",
                locale="en_US",set_id="19",game_build="19.2.0",scenes=["planning_hud","shop_visible"],
                match_group=f"m{n}",creator_group=f"c{n}",video_group=f"v{n}",duplicate_family=f"d{n}",
                local_analysis_declared=True,training_declared=True,evaluation_declared=True,group_review_declared=True,
                patch_binding_review_declared=True,locale_review_declared=True,scene_review_declared=True)|kw
def doc(rows,targets=None):
    return {"schema_version":1,"purpose":"prospective_cohort_readiness","dataset_class":"synthetic",
            "allowed_platforms":["windows_desktop"],"min_role_components":dict(zip(c.ROLES,[1,1,1,1])),
            "joint_targets":targets or [{"role":"train","locale":"en_US","set_id":"19","game_build":"19.2.0","scene":"shop_visible","min_components":2}],
            "sources":rows}

class Inventory(unittest.TestCase):
    def test_exact_duplicates_and_joint_components_not_files(self):
        x=source(1)
        y=source(2,creator_group=x["creator_group"])
        z=c.report(doc([x,copy.deepcopy(x),y,source(3)]))
        self.assertEqual(z["exact_duplicate_metadata_entries_removed"],1)
        self.assertEqual(z["declared_dependence_components"],2)
        self.assertEqual(z["joint_target_coverage"][0]["eligible_metadata_components"],2)
        self.assertEqual(z["joint_target_coverage"][0]["component_deficit"],0)
    def test_conflicting_digest_rejected(self):
        x=source(1)
        with self.assertRaises(ValueError):c.report(doc([x,x|{"locale":"ja_JP"}]))
    def test_transitive_group_cross_role_rejected_including_excluded(self):
        a=source(1);b=source(2,creator_group=a["creator_group"])
        d=source(3,"sealed_iid",video_group=b["video_group"],local_analysis_declared=False)
        with self.assertRaises(ValueError):c.report(doc([a,b,d]))
    def test_namespace_tokens_do_not_false_merge(self):
        z=c.report(doc([source(1,match_group="same"),source(2,"dev",creator_group="same")]))
        self.assertEqual(z["declared_dependence_components"],2)
    def test_unknown_group_contaminates_whole_component(self):
        a=source(1);b=source(2,creator_group=a["creator_group"],duplicate_family=None)
        z=c.report(doc([a,b]))
        self.assertEqual(z["unknown_grouping_components_excluded"],1)
        self.assertEqual(z["eligible_source_metadata_count"],0)
        self.assertEqual(z["exclusion_reasons_nonexclusive"]["component_grouping_unknown_or_unreviewed"],2)
    def test_unknown_and_excluded_strata_distinct(self):
        rows=[source(1,locale=None),source(2,patch_binding_review_declared=False),source(3,scene_review_declared=False),
              source(4,scenes=[]),source(5,platform="ios"),source(6,channel="cn"),source(7,training_declared=False),
              source(8,dataset_class="real")]
        z=c.report(doc(rows));r=z["exclusion_reasons_nonexclusive"]
        for k in ("locale_unknown_or_unreviewed","patch_unknown_or_unreviewed","scene_unknown_or_unreviewed",
                  "reviewed_no_curated_scene","platform_unknown_or_excluded","channel_unknown_or_excluded","required_use_not_declared","dataset_class_excluded"):
            self.assertEqual(r[k],1)
        self.assertEqual(z["excluded_distinct_source_count"],8)
    def test_forward_build_overlap_even_scene_unknown_rejected(self):
        with self.assertRaises(ValueError):c.report(doc([source(1),source(2,"sealed_forward",scene_review_declared=False)]))
        z=c.report(doc([source(1),source(2,"sealed_forward",game_build="19.3.0")]))
        self.assertFalse(z["known_forward_build_overlap"])
    def test_joint_coverage_locale_patch_scene_exact_and_no_output_ids(self):
        t=[{"role":"train","locale":"ja_JP","set_id":"19","game_build":"19.2.0","scene":"combat","min_components":2}]
        rows=[source(1,locale="ja_JP",scenes=["combat"]),source(2,locale="ja_JP",scenes=["board_visible"]),
              source(3,locale="en_US",scenes=["combat"]),source(4,locale="ja_JP",game_build="19.1.0",scenes=["combat"])]
        z=c.report(doc(rows,t))
        self.assertEqual(z["joint_target_coverage"][0]["eligible_metadata_components"],1)
        self.assertEqual(z["joint_target_coverage"][0]["component_deficit"],1)
        raw=json.dumps(z)
        for s in rows:
            self.assertNotIn(s["asset_sha256"],raw)
        self.assertFalse(z["independent_groups_actually_verified"])
        self.assertFalse(z["rights_verified"])
        self.assertFalse(z["benchmark_qualification_established"])
    def test_roles_reserved_no_scheduling(self):
        rows=[source(1),source(2,"dev"),source(3,"sealed_iid"),source(4,"sealed_forward",game_build="19.3.0"),source(5)]
        z=c.report(doc(rows))
        self.assertTrue(z["all_declared_role_and_joint_minima_met"])
        self.assertFalse(z["benchmark_run_authorized"])
        self.assertEqual(z["source_rows_or_media_read"],0)
    def test_invalid_unknown_tokens_and_targets(self):
        with self.assertRaises(ValueError):c.report(doc([source(1,creator_group="unknown")]))
        d=doc([source(1)]);d["joint_targets"]*=2
        with self.assertRaises(ValueError):c.report(d)

if __name__=="__main__":unittest.main()
