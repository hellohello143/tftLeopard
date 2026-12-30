import copy,json,math,unittest
from pathlib import Path
from evaluate import evaluate,edit,iou
data=json.loads((Path(__file__).parent/'fixtures/synthetic_eval.json').read_text())
class Test(unittest.TestCase):
    def setUp(self): self.r=evaluate(data)['overall']
    def test_fixture_counts(self):
        self.assertEqual((self.r['n_units'],self.r['n_groups']),(16,3))
    def test_ocr(self):
        m=self.r['ocr'];self.assertEqual((m['character_edits'],m['gold_characters']),(3,7));self.assertAlmostEqual(m['cer_including_abstentions'],3/7);self.assertEqual(m['unsupported_claims'],1)
    def test_duplicates_wrongclass_not_tp(self):
        m=self.r['detection'];self.assertEqual((m['tp'],m['fp'],m['fn']),(1,2,1));self.assertAlmostEqual(m['f1'],.4)
    def test_time_and_subject_gates(self):
        m=self.r['event'];self.assertEqual((m['tp'],m['fp'],m['fn']),(1,3,2));self.assertEqual(m['matched_mean_abs_ms'],200)
    def test_nulls(self):
        m=evaluate(data,threshold=1)['overall']['answer'];self.assertIsNone(m['answered_accuracy']);self.assertEqual(m['coverage'],0)
    def test_calibration(self):
        m=self.r['answer'];self.assertAlmostEqual(m['brier_correctness_answered'],(.1**2+.95**2)/2);self.assertEqual(m['end_to_end_accuracy'],1/3);self.assertAlmostEqual(m['ece_10_equal_width_answered'],.425)
    def test_group_leakage(self):
        for key in ('group','source_family','content_cluster'):
            d=copy.deepcopy(data);d['units'][1][key]=d['units'][0][key]
            with self.assertRaisesRegex(ValueError,'split leakage'):evaluate(d)
    def test_invalid_box(self):
        d=copy.deepcopy(data);d['units'][5]['gold'][0]['box']=[0,0,-1,1]
        with self.assertRaises(ValueError):evaluate(d)
    def test_duplicate_id(self):
        d=copy.deepcopy(data);d['units'].append(d['units'][0])
        with self.assertRaises(ValueError):evaluate(d)
    def test_nan_confidence(self):
        d=copy.deepcopy(data);d['units'][0]['confidence']=float('nan')
        with self.assertRaises(ValueError):evaluate(d)
    def test_obscured_no_gold(self):
        d=copy.deepcopy(data);d['units'][3]['gold']='0'
        with self.assertRaises(ValueError):evaluate(d)
    def test_strata(self):
        m=evaluate(data,stratum='pov');self.assertEqual(sum(s['n_units'] for s in m['slices'].values()),16)
    def test_threshold_boundaries(self):
        self.assertEqual(self.r['answer']['answered'],2);self.assertEqual(evaluate(data,threshold=.95)['overall']['answer']['answered'],1)
    def test_character_edit(self):
        self.assertEqual(edit('abc',''),3);self.assertEqual(edit('','abc'),3);self.assertEqual(edit('kat','cat'),1)
    def test_iou(self):
        self.assertEqual(iou([0,0,.5,.5],[.5,.5,1,1]),0)
if __name__=='__main__':unittest.main()
