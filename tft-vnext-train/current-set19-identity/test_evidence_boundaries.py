"""Adversarial and incomplete evidence for the public offline ranker."""
import json
import unittest

from candidate_evidence import Catalog, ROOT


class EvidenceBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def setUp(self):
        self.example = json.loads((ROOT / "example-akali.json").read_text(encoding="utf-8"))
        self.team = {
            "visible": True,
            "count_basis_verified": "unique_units",
            "other_units_complete_verified": True,
            "no_trait_modifiers_verified": True,
            "team_context_evidence_id": "synthetic:team",
            "observations": [{
                "trait_key": "kda", "exact_count": 1, "verified": True,
                "source_evidence_id": "synthetic:count",
            }],
        }

    def test_readme_example(self):
        result = self.catalog.rank(self.example)
        self.assertIsNone(result["canonical_id"])
        self.assertEqual(result["identity_status"], "observed_name_variant_ambiguous")
        self.assertEqual(result["candidate_pool_size"], 2)
        self.assertFalse(result["trusted_visual_identity"])

    def test_all_locales_and_defensive_copy(self):
        for cid, translations in self.catalog.aliases.items():
            for text in translations.values():
                self.assertIn(cid, self.catalog.lookup_name(text))
        self.catalog.lookup_name("Ahri").clear()
        self.assertEqual(self.catalog.lookup_name("  ＡＨＲＩ "), {"DA_19_Ahri"})

    def test_missing_roster_is_not_an_empty_board(self):
        del self.example["unit_panel"]
        self.example["team_trait_counts"] = self.team
        self.assertFalse(self.catalog.rank(self.example)["candidate_shortlist"])
        for roster in (None, False, 0, {}, "", [[]], ["invalid"]):
            with self.subTest(roster=roster):
                self.team["other_verified_canonical_ids"] = roster
                self.assertFalse(self.catalog.rank(self.example)["candidate_shortlist"])
        self.team["other_verified_canonical_ids"] = []
        result = self.catalog.rank(self.example)
        self.assertTrue(result["candidate_shortlist"])
        self.assertIsNone(result["canonical_id"])

    def test_unresolved_verified_trace_blocks_direct_name(self):
        self.example["unit_panel"]["printed_name"] = "Ahri"
        trace = {
            "printed_name_verified": True, "event_continuity_verified": True,
            "body_association_verified": True, "trace_evidence_id": "synthetic:trace",
        }
        self.example["shop_bench_trace"] = trace
        for name in (None, "", "Unknown name", "Sett"):
            with self.subTest(name=name):
                trace["printed_name"] = name
                self.assertIsNone(self.catalog.rank(self.example)["canonical_id"])
        trace["printed_name"] = "아리"
        self.assertEqual(self.catalog.rank(self.example)["canonical_id"], "DA_19_Ahri")

    def test_malformed_optional_inputs_cannot_promote(self):
        self.example["unit_panel"].update(
            printed_name=123, observed_traits=[{"trait_key": [], "verified": True}]
        )
        self.example["visual_candidates"] = [
            {"canonical_id": "DA_19_Ahri", "similarity": score}
            for score in (True, float("nan"), float("inf"), "1")
        ]
        result = self.catalog.rank(self.example)
        self.assertEqual(result["raw_visual_candidates"], [])
        self.assertEqual(result["observed_names"], [])
        self.assertIsNone(result["canonical_id"])


if __name__ == "__main__":
    unittest.main()
