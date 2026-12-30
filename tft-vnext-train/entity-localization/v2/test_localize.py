import unittest,json
import numpy as np
from pathlib import Path
from localize import get_candidates,match,iou,clip,FEATURE_NAMES,detect
from synthetic import draw_scene
from weights import load
P=Path(__file__).resolve().parent
class TestLocalizer(unittest.TestCase):
    def test_blank_not_empty_board_inference(self):
        f,b=get_candidates(np.zeros((40,50,3),np.uint8))
        self.assertEqual(f.shape,(0,len(FEATURE_NAMES)))
        self.assertEqual(b,[])
        model,cut=load(P/'weights.npz')
        self.assertEqual(detect(np.zeros((40,50,3),np.uint8),model,cut),[])
    def test_color_proposal(self):
        arr=np.full((100,100,3),26,np.uint8);arr[18:23,40:68]=[50,215,55]
        f,b=get_candidates(arr); self.assertEqual(b,[[40,18,68,23]])
    def test_duplicate_match_no_extra_credit(self):
        a=[0,0,8,8];b=[9,0,16,7]
        self.assertEqual(match([a,a,b],[a,b]),(2,1,0))
        self.assertEqual(iou(a,b),0)
    def test_clipping(self): self.assertEqual(clip([-2,4,100,105],20,30),[0,4,20,30])
    def test_generator_reproducible(self):
        a,ua=draw_scene(400019,'challenge');b,ub=draw_scene(400019,'challenge')
        self.assertTrue(np.array_equal(a,b));self.assertEqual(ua,ub)
    def test_model_emits_no_semantic_claims(self):
        rgb,_=draw_scene(300054,'train');model,threshold=load(P/'weights.npz')
        out=detect(rgb,model,threshold)
        self.assertTrue(out)
        for r in out:
            self.assertEqual(r['entity_kind'],'unknown');self.assertEqual(r['occupancy'],'unknown')
            self.assertEqual(r['zone'],'unknown');self.assertEqual(r['evidence_status'],'unreviewed_candidate')
            for b in (r['marker_xyxy'],r['estimated_body_xyxy']):
                self.assertTrue(0<=b[0]<=b[2]<=640 and 0<=b[1]<=b[3]<=640)
    def test_hybrid_modes_emit_candidate_only(self):
        from predict_frame import run_mode,MODES
        rgb,_=draw_scene(300054,'train');model,threshold=load(P/'weights.npz')
        for mode in MODES:
            out=run_mode(rgb,model,threshold,mode)
            self.assertTrue(out)
            self.assertTrue(all(x['occupancy']=='unknown' and x['entity_kind']=='unknown' and x['evidence_status']=='unreviewed_candidate' for x in out))
    def test_training_and_benchmark_seed_disjoint(self):
        t=json.loads((P/'training.json').read_text())
        self.assertEqual(t['historical_pixels_used_for_training'],0)
        self.assertLess(t['training_seed_start']+t['training_frames'],t['calibration_seed_start'])
        self.assertLess(t['calibration_seed_start']+t['calibration_frames'],300000)
        d=t['domain_seeds'];self.assertLess(d['train_start']+d['train_count'],d['cal_start']);self.assertLess(d['cal_start']+d['cal_count'],700000)
    def test_weight_format_no_object_arrays(self):
        with np.load(P/'weights.npz',allow_pickle=False) as w:
            self.assertTrue(all(not w[k].dtype.hasobject for k in w.files))
if __name__=='__main__':unittest.main()
