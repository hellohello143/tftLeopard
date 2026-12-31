#!/usr/bin/env python3
import copy, json, os, subprocess, tempfile, unittest
from pathlib import Path
from PIL import Image
import vision
from tracklets import track
from replay_demo import prepare_inputs
class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        tmp = tempfile.TemporaryDirectory()
        c.addClassCleanup(tmp.cleanup)
        c.fixture = prepare_inputs(Path(tmp.name))
        c.truth=json.loads((c.fixture/'ground_truth.json').read_text())
        c.r=list(vision.decode(c.fixture/'fixture.mkv',c.fixture/'calibration.json',.04))
    def test_source_pts_exact(self):
        self.assertEqual([r['elapsed_us'] for r in self.r],[r['elapsed_us'] for r in self.truth])
        self.assertEqual(len({b['elapsed_us']-a['elapsed_us'] for a,b in zip(self.r,self.r[1:])}),5)
        for r in self.r:self.assertEqual(r['source_time_us'],round(r['pts']*vision.Fraction(r['time_base'])*1000000))
    def test_downsample_not_constant_fps(self):
        dd=list(vision.decode(self.fixture/'fixture.mkv',None,.30))
        self.assertEqual([r['elapsed_us'] for r in dd],[0,400000,760000,1160000])
    def test_ocr_template_abstention(self):
        for r,t in zip(self.r,self.truth):
            self.assertEqual(r['view'],t['view'])
            obs={x['field']:x for x in r['observations']}
            if t['view']=='unknown':self.assertFalse(obs);continue
            self.assertEqual(obs['fixture.counter_text']['value'],t['counter_text'])
            self.assertEqual(obs['fixture.shape_id']['value'],t['shape_id'])
            self.assertEqual(obs['fixture.board']['reason'],'detector_not_installed')
            self.assertIsNone(obs['fixture.shape_id']['probability'])
        self.assertEqual(self.r[4]['observations'][0]['reason'],'declared_occlusion')
    def test_camera_cut_not_game_boundary(self):self.assertEqual([x['elapsed_us'] for x in self.r if x['scene_cut_candidate']],[400000,760000])
    def test_evidence_boxes_in_source_space(self):
        for r in self.r:
            for o in r['observations']:
                self.assertEqual(len(o['roi_rgb_sha256']),64)
                self.assertEqual(o['bbox_xyxy_px'],{'fixture.board':[210,170,400,250],'fixture.shape_id':[448,74,512,138],'fixture.counter_text':[64,74,192,138]}[o['field']])
    def test_no_calibration_no_game_label(self):self.assertTrue(all(not x['observations'] and x['view']=='unknown' for x in vision.decode(self.fixture/'fixture.mkv',None,1)))
    def test_source_identity_guard(self):
        with self.assertRaisesRegex(ValueError,'digest'):vision.read_profile(self.fixture/'calibration.json','0'*64)
    def test_invalid_region(self):
        for r in [[2,0,3,1],[.5,.2,.1,.8],[0,0,1,float('nan')]]:
            with self.assertRaises(ValueError):vision.validate_rect(r)
    def test_board_projection(self):
        cs=[[.1,.2],[.9,.2],[.9,.8],[.1,.8]]
        x,y=vision.board_point(cs,0,0,4,7,.5)
        self.assertAlmostEqual(x,.1+.8*.5/7.5);self.assertAlmostEqual(y,.2+.6*.5/4)
        self.assertGreater(vision.board_point(cs,1,0,4,7,.5)[0],x)
        with self.assertRaises(ValueError):vision.board_point(cs,4,0,4,7,.5)
    def test_negative_time_and_nonlocal(self):
        with self.assertRaises(ValueError):list(vision.samples(self.fixture/'fixture.mkv',float('nan')))
        with self.assertRaises(ValueError):list(vision.samples(Path('https://example.test/a.mkv'),1))
    def test_tracklets_do_not_bridge_hidden_frames(self):
        ts=track(self.r);self.assertEqual(len(ts),5)
        self.assertEqual(sum(x['sample_count'] for x in ts),9)
        self.assertTrue(all(x['segment_id'] in ['panel-A','panel-B-covered','panel-B-clear'] for x in ts))
        with self.assertRaises(ValueError):track(self.r[::-1])
    def test_tracking_stops_at_region_or_type_change(self):
        frames = copy.deepcopy(self.r[:2])
        first, second = [frame["observations"][0] for frame in frames]
        second["bbox_xyxy_px"][0] += 1
        self.assertIn("region_changed", {r["end_reason"] for r in track(frames)})
        second["bbox_xyxy_px"] = first["bbox_xyxy_px"]
        first["value"], second["value"] = 0, False
        self.assertIn("candidate_value_changed", {r["end_reason"] for r in track(frames)})
        frames[0]["observations"].append(first)
        with self.assertRaisesRegex(ValueError, "Repeated field"):
            track(frames)

    def test_reproducible(self):
        ref = list(vision.decode(self.fixture / 'fixture.mkv', self.fixture / 'calibration.json', .04))
        self.assertEqual(len(ref), len(self.r))
        normalized=[json.loads(vision.jsonout(r)) for r in self.r]
        for r,s in zip(normalized,ref):
            self.assertEqual([(o['value'],o['roi_rgb_sha256']) for o in r['observations']],[(o['value'],o['roi_rgb_sha256']) for o in s['observations']])
if __name__=='__main__':unittest.main(verbosity=2)
