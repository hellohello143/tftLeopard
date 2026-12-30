import json, unittest
from pathlib import Path
from resolver import resolve
P=Path(__file__).resolve().parent
class TestEntityGate(unittest.TestCase):
    def setUp(self):
        # Generic fictional fixtures, not TFT IDs or mappings.
        self.o=dict(game_patch='p',catalog_version='v',set_id='s',queue='q',engine='eng',namespace='test',entity_kind='x',provider_key='k',surface='panel',evidence_id='frame:a',visible=True,match_type='adjudicated_visual')
        self.r=[dict(self.o,review_status='approved',approved_surfaces=['panel'],evidence_refs=['fixture'],reviewer_id='example',canonical_id='test/id')]
    def test_positive(self):self.assertEqual(resolve(self.o,self.r)[0],'test/id')
    def test_missing_patch(self):self.assertIsNone(resolve(dict(self.o,game_patch=None),self.r)[0])
    def test_wrong_engine_or_surface(self):
        for kw in ({'engine':'old'},{'surface':'board_body'},{'queue':'different'}): self.assertIsNone(resolve(dict(self.o,**kw),self.r)[0])
    def test_display_name_only_or_invisible(self):
        for kw in ({'match_type':'same_name'},{'visible':False},{'evidence_id':''}):self.assertIsNone(resolve(dict(self.o,**kw),self.r)[0])
    def test_candidate_and_ambiguity(self):
        self.assertIsNone(resolve(self.o,[dict(self.r[0],review_status='candidate')])[0])
        self.assertIsNone(resolve(self.o,self.r*2)[0])
    def test_rf_never_maps(self):
        rows=[json.loads(l) for l in (P/'rf100_lookup_candidates.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows),118)
        self.assertTrue(all(r['canonical_id'] is None and not r['transfer_eligible'] and r['source_game_patch'] is None for r in rows))
    def test_fields_exist(self):
        tasks=json.loads((P/'detector_tasks.json').read_text()); fields={r['field_id'] for r in json.loads((P.parents[1]/'tft-intelligence/workstreams/ontology/fields.json').read_text())}
        self.assertEqual(len(tasks['tasks']),14)
        for task in tasks['tasks']:self.assertTrue(set(task['ontology_fields'])<=fields)
if __name__=='__main__':unittest.main()
