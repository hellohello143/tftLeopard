import json, subprocess, sys, tempfile, unittest
from pathlib import Path

class TinyBoxIoU(unittest.TestCase):
    def test_finite_metrics_for_subnormal_bbox_area(self):
        for x, expected in ((0, 1.0), (1e-200, 1/3), (3e-200, None)):
            with self.subTest(x=x), tempfile.TemporaryDirectory() as td:
                p=Path(td)/'generated.json'
                p.write_text(json.dumps(dict(format='tft-eval/1',origin='synthetic',units=[dict(
                    id='fixture', group='match', split='test', task='detection', visibility='observable',
                    gold=[dict(label='unit',box=[0,0,2e-200,2e-200])],
                    prediction=[dict(label='unit',box=[x,0,x+2e-200,2e-200],score=1)])])))
                r=subprocess.run([sys.executable,str(Path(__file__).with_name('evaluate.py')),str(p),'--iou','.3'],capture_output=True,text=True)
                self.assertEqual(r.returncode,0,r.stderr)
                row=json.loads(r.stdout)['overall']['detection']
                self.assertEqual(row['tp'],int(expected is not None))
                if expected is None:self.assertIsNone(row['matched_mean_iou'])
                else:self.assertAlmostEqual(row['matched_mean_iou'],expected)
