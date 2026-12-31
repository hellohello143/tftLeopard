"""Test local inference plumbing on generated flat canvases only, never gameplay."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image
from diagnostic import HERE, DEPENDENCIES, FIELDS, freeze, prepare, read, sha_file, write
from test_diagnostic import fake, manifest


class PredictorContract(unittest.TestCase):
    def test_runtime_and_manifest_pins_match_actual_source(self):
        release = read(HERE/'PUBLIC-FILES.json')['existing_workspace_dependencies']
        for source, digest in DEPENDENCIES.items():
            published = next(v for k,v in release.items() if source.as_posix().endswith('/'+k))
            self.assertEqual(digest, published)
            self.assertEqual(sha_file(source), digest)

    def test_generated_pixels_through_real_diagnose_subprocess(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td); rows=fake(b)
            for i,r in enumerate(rows):
                p=b/r['file']; Image.new('RGB',(640,360),(20+i,40,60)).save(p)
                r.update(sha256=sha_file(p),player_viewport_xyxy=[0,0,640,360])
            m=b/'manifest.json'; write(m,manifest(rows))
            directory=b/'samples'; sample_sha=prepare(m,b,directory)['sample_sha256']
            review=read(directory/'review-template.json'); review['reviewer']='generated-smoke-not-evidence'
            for row in review['frames']:
                row['fields']={f:dict(status='not_applicable',value=None,roi_xyxy=None,
                                      reason='Generated flat canvas has no HUD.') for f in FIELDS}
            labels=b/'review.json'; write(labels,review)
            truth=b/'frozen.json'; truth_sha=freeze(directory,sample_sha,labels,truth)['truth_sha256']
            out=b/'out'
            args=[sys.executable,'-B',str(HERE/'diagnostic.py'),'diagnose','--directory',str(directory),
                  '--sample-sha',sample_sha,'--truth',str(truth),'--truth-sha',truth_sha,'--out',str(out)]
            run=subprocess.run(args,capture_output=True,text=True,timeout=95)
            self.assertEqual(run.returncode,0,run.stderr[-2000:])
            a=json.loads(run.stdout)
            self.assertEqual(a['occurrences'],2); self.assertEqual(a['readable'],0)
            self.assertIsNone(a['readable_accuracy']); self.assertFalse(a['qualification'])
            self.assertEqual(a['prediction_sha256'],sha_file(out/'private-predictions.json'))
