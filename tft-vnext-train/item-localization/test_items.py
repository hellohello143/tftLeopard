import unittest,json
from pathlib import Path
import numpy as np
from item_synthetic import draw_scene
from item_localize import predict_many,features,iou
from weights import load
P=Path(__file__).resolve().parent
class TestItemSlots(unittest.TestCase):
 def test_synthetic_reproducible(self):
    a,h=draw_scene(1200001);b,k=draw_scene(1200001);self.assertTrue(np.array_equal(a,b));self.assertEqual(h,k)
 def test_iou(self):self.assertEqual(iou([0,0,4,4],[0,0,4,4]),1.0);self.assertEqual(iou([0,0,4,4],[5,5,8,8]),0.)
 def test_invalid_hint_fails_closed(self):
    model,cut=load(P/'items_weights.npz');img=np.zeros((20,20,3),np.uint8)
    r=predict_many(img,[dict(hint_id='x',hint_xyxy=[0,0,1,1])],model,cut)[0]
    self.assertEqual(r['proposed_state'],'unknown');self.assertEqual(r['slot_state'],'unknown')
 def test_ownership_and_no_canonical_fields(self):
    img,hs=draw_scene(1200001);model,cut=load(P/'items_weights.npz')
    r=predict_many(img,hs,model,cut)
    self.assertTrue(r)
    for hint,x in zip(hs,r):
     self.assertIsNone(x['catalog_id']);self.assertIsNone(x['holder_unit_id']);self.assertEqual(x['slot_state'],'unknown');self.assertFalse(x['occupancy_complete'])
     if len(hint['owner_candidate_ids'])!=1:self.assertIsNone(x['owner_candidate_id'])
 def test_unverified_geometry_no_occupancy(self):
    img=np.full((40,40,3),255,np.uint8);model,cut=load(P/'items_weights.npz')
    q=dict(hint_id='unknown',hint_xyxy=[5,5,20,20],geometry_verified=False,owner_candidate_ids=['a','b'],owner_relation_evidenced=False,slot_kind='unknown')
    r=predict_many(img,[q],model,cut)[0]
    self.assertEqual(r['slot_state'],'unknown');self.assertIsNone(r['owner_candidate_id'])
 def test_discovery_hints_stay_unverified(self):
    from slot_discovery import discover
    img,_=draw_scene(1400000,'challenge')
    rows=discover(img,[10,10,180,80],12)
    self.assertTrue(all(not r['geometry_verified'] and not r['owner_candidate_ids'] for r in rows))
 def test_no_real_training(self):
    r=json.loads((P/'training.json').read_text());self.assertEqual(r['real_source_pixels_used_for_training'],0);self.assertLess(r['train_seed_start']+r['training_frames'],r['calibration_seed_start'])
if __name__=='__main__':unittest.main()
