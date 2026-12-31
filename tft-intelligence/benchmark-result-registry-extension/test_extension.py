import copy,json,tempfile,unittest
from pathlib import Path
import extension as e
class TestIndex(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.pins=e.prior.parse((e.HERE/'PINNED-AGGREGATES.json').read_bytes());cls.rows=e.make(e.ROOT,cls.pins)
 def test_saved_index_reproducible_and_prior_preserved(self):
  self.assertEqual(e.output(self.rows,self.rows),json.loads((e.HERE/'REGISTRY.json').read_text()))
  old=e.original(e.ROOT,self.pins)
  self.assertEqual([{k:v for k,v in r.items() if k!='query_scope'} for r in self.rows[:len(old)]],old)
 def test_missing_manifest_fails(self):
  with tempfile.TemporaryDirectory() as tmp:
   with self.assertRaises(ValueError):e.pinset(Path(tmp),self.pins)
 def test_mismatched_manifest_and_allowlist_fail(self):
  for key in ('manifest_sha256','aggregate_sha256'):
   p=copy.deepcopy(self.pins);p['sources']['rail_initial'][key]='0'*64
   with self.assertRaises(ValueError):e.pinset(e.ROOT,p)
 def test_filters_distinct_no_qualification(self):
  ids=lambda a:{r['id'] for r in a}
  s=ids(e.select(self.rows,'synthetic'));r=ids(e.select(self.rows,'real_rendered_dev'));h=ids(e.select(self.rows,'historical'))
  self.assertFalse(s&r or h&s or h&r);self.assertEqual(len(s),7);self.assertEqual(len(r),7);self.assertEqual(len(h),2)
  self.assertFalse(e.select(self.rows,qualification=True));self.assertFalse(e.select(self.rows,'current_live'))
 def test_source_relation_and_negative_transfer(self):
  v=e.select(self.rows,id='rendered_shop_rail_transfer_rejected')[0]
  self.assertEqual(v['arms']['frozen_rail_gate']['indexed_box_denominator'],8);self.assertEqual(v['arms']['frozen_rail_gate']['matched_iou_ge_0_5'],0)
  self.assertEqual(v['arms']['original_native_router']['unsupported_frames'],3)
  self.assertEqual(v['raster_dimensions'],[768,403]);self.assertFalse(v['qualified'])
 def test_assisted_not_end_to_end(self):
  a=e.select(self.rows,id='editorial_shop_names_prices')[0]['arms']
  self.assertEqual(a['reviewed_card_single_art_and_price']['role'],'reviewed_card_geometry_assisted')
  self.assertEqual(a['reviewed_card_single_art_and_price']['counts']['name_exact'],6)
  self.assertEqual(a['resized_fused']['counts']['name_exact'],0)
  self.assertEqual(a['native_default']['layout'],{'unsupported_native_size':4})
 def test_date_claims_are_not_live(self):
  d=e.select(self.rows,id='december_phase_hud_static')[0];self.assertEqual(d['evidence_class'],'live_listing_capture_unverified')
  s=d['arms']['frozen_native720_viewport_exact']['date_claim_strata']
  self.assertEqual(s['exact_publication_date_claim']['correct_fields'],2)
  self.assertEqual(s['relative_listing_claim_only']['abstained_visible_fields'],1)
