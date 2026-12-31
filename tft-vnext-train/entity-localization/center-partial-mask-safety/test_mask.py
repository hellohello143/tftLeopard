import copy,unittest
from gradients import gradient,run,REVIEW,FIRST,H,W,FH,FW
from masked_targets import generated_mask_targets,torch
class Tests(unittest.TestCase):
    def test_unknown_gradient(self):
        q=run()['cases'];p=q['explicit_partial_review_mask']
        self.assertTrue(p['all_invalid_center_gradients_zero']);self.assertTrue(p['all_nonpositive_offset_gradients_zero']);self.assertTrue(p['all_nonpositive_size_gradients_zero'])
        self.assertEqual(p['cells']['omitted_body']['center_gradient'],0)
        self.assertEqual(p['cells']['ignored_background']['center_gradient'],0)
        self.assertEqual(p['cells']['padding_only']['center_gradient'],0)
        self.assertGreater(p['cells']['verified_background']['center_gradient'],0)
        self.assertLess(p['cells']['visible_positive']['center_gradient'],0)
    def test_boundary_conservative_positive(self):
        r={**REVIEW,'reviewed_regions':[[0,0,6,6]],'ignore_regions':[]}
        q=generated_mask_targets([[1,1,6,6]],H,W,FH,FW,review=r)
        self.assertEqual(int(q['valid'].sum()),1);self.assertTrue(q['heatmap'][0,0]);self.assertTrue(q['valid'][0,0])
        neg=generated_mask_targets([],H,W,FH,FW,review=r);self.assertFalse(neg['valid'].any())
    def test_positive_only(self):
        r={**REVIEW,'coverage':'positive_only'};q=generated_mask_targets([FIRST],H,W,FH,FW,review=r)
        self.assertEqual(int(q['valid'].sum()),1);self.assertEqual(int(q['heatmap'].sum()),1)
    def test_ignore_overlap_and_unreviewed_body(self):
        for b in ([17,1,23,7],[26,10,34,18]):
            with self.assertRaisesRegex(ValueError,'not independently visible'):generated_mask_targets([b],H,W,FH,FW,review=REVIEW)
    def test_collision_still_rejected(self):
        with self.assertRaisesRegex(ValueError,'multiple reviewed bodies'):generated_mask_targets([[0,0,6,6],[2,2,8,8]],H,W,FH,FW,review=REVIEW)
    def test_attestation(self):
        for changes in ({'scope':'real'},{'reviewers':['A',' a ']},{'coverage':'unknown'},{'reviewed_regions':[[0,0,100,100]]}):
            with self.assertRaises(ValueError):generated_mask_targets([],H,W,FH,FW,review={**REVIEW,**changes})
    def test_union_and_native_boundary(self):
        r={**REVIEW,'reviewed_regions':[[0,0,4,8],[4,0,8,8],[40,32,41,33]],'ignore_regions':[]}
        q=generated_mask_targets([],H,W,FH,FW,review=r)
        self.assertTrue(q['valid'][0,0]);self.assertTrue(q['valid'][4,5]);self.assertFalse(q['valid'][5,5]);self.assertEqual(int(q['valid'].sum()),2)
if __name__=='__main__':unittest.main()
