import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import body_pair as b
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for k in (0,1):Image.new('RGB',(640,360),(10+k,20,30)).save(self.root/f'{k}.png')
        m=dict(scope=b.d.SCOPE,kind='timestamped_screenshots',rights=dict(authorized_local_visual_source=True,private_diagnostic=True,training=False,qualifying_evaluation=False,redistribution=False),game=dict(platform='global_pc',set=19,capture_date='2026-12-28',patch=None,patch_status='unknown'),declared_source_family='fictional',route='as_delivered',frames=[dict(file=f'{k}.png',sha256=b.sha_file(self.root/f'{k}.png'),player_viewport_xyxy=[0,0,640,360],requested_playback_ms=k*1000,observed_playback_ms=k*1000,observed_uncertainty_ms=0,display_confirmed_settled=True) for k in (0,1)])
        self.man=self.root/'m.json';b.write(self.man,m);self.dir=self.root/'samples';self.s=b.d.prepare(self.man,self.root,self.dir)['sample_sha256'];self.r=self.root/'r.json';b.template(self.dir,self.s,self.r);self.review=b.read(self.r)
        self.review['reviewer']='fixture'
        for f in self.review['frames']:
            f['scene_status']='board_verified';f['zones']['board']=dict(coverage='partial',reviewed_roi_xyxy=[0,0,600,250],verified_empty=False,reason='fictional partial review',refs=[dict(roi_xyxy=[50,50,70,80],kind='body',status='visible',identity=None,ownership=None)])
            f['zones']['bench']=dict(coverage='unobserved',reviewed_roi_xyxy=None,verified_empty=False,refs=[],reason='fixture unknown')
    def tearDown(self):self.tmp.cleanup()
    def freeze(self):
        p=self.root/'manual.json';b.write(p,self.review);q=self.root/'truth.json';sha=b.freeze(self.dir,self.s,p,q)['body_truth_sha256'];return q,sha
    def test_freeze_and_fabricated_score(self):
        t,ts=self.freeze();s,ims,g=b.validated(self.dir,self.s,t,ts);gs='a'*64
        rows=[]
        for r in s['frames']:
            arms={str(c):{a:dict(route='direct_lowres_frozen',boxes=[[50,50,70,80],[100,100,120,130]],elapsed_ms=1.) for a in b.ARMS} for c in b.CAPS}
            rows.append(dict(occurrence_id=r['occurrence_id'],analysis_rgb_sha256=r['analysis_rgb_sha256'],arms=arms))
        pred=self.root/'p.json';b.write(pred,dict(schema='current_body_paired_predictions_v1',sample_sha256=self.s,truth_sha256=ts,gates_sha256=gs,rows=rows,candidate_only=True,identity=None,ownership=None,occupancy='unknown'))
        z=b.score(self.dir,self.s,t,ts,pred,gs);q=z['counts']['all_occurrences']['8']['baseline']['subsets']['visible_all']
        self.assertEqual(q['iou_matches'],2);self.assertEqual(q['iou_unmatched_unknown'],2);self.assertFalse(z['precision_claim']);self.assertFalse(z['independent_source_claim'])
    def test_partial_empty_refused(self):
        self.review['frames'][0]['zones']['board']['verified_empty']=True
        with self.assertRaises(ValueError):self.freeze()
    def test_exhaustive_partial_refused(self):
        v=self.review['frames'][0]['zones']['board'];v['coverage']='exhaustive_visible';v['refs'][0]['status']='partial'
        with self.assertRaises(ValueError):self.freeze()
    def test_duplicate_pixels_label_conflict(self):
        s,ims=b.d.load_samples(self.dir,self.s);s['frames'][1]['analysis_rgb_sha256']=s['frames'][0]['analysis_rgb_sha256'];self.review['frames'][1]['zones']['board']['refs'][0]['roi_xyxy']=[55,55,75,85]
        with self.assertRaisesRegex(ValueError,'identical pixels'):b.validate_labels(s,ims,self.review,self.s,True)
    def test_unsupported_and_mock_geometry(self):
        self.assertEqual(b.geometry(Image.new('RGB',(1024,576)),'board_verified','baseline',8),([],'unsupported_as_delivered'))
        self.assertEqual(b.geometry(Image.new('RGB',(640,360)),'unknown','support_islands',8),([],'scene_abstain'))
        with patch.object(b,'locate_alt',side_effect=lambda im,cap:[{'body_xyxy':[1,2,3,4]}] if im.size==(640,360) else []):
            self.assertEqual(b.geometry(Image.new('RGB',(1280,720)),'board_verified','support_islands',8),([[2,4,6,8]],'fixed_integer_viewport_normalized'))
if __name__=='__main__':unittest.main()
