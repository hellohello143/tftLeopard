import copy,json,tempfile,unittest
from pathlib import Path
from smoke import create
from prepare import prepare,load_split,dump,sha
from metrics import at_threshold,ap,choose
from detector import infer,calibration
class DataTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.root=self.p/'images';self.d=create(self.root);self.m=self.p/'manifest.json'
 def tearDown(self):self.tmp.cleanup()
 def seal(self):
    dump(self.m,self.d);out=self.p/'split';prepare(self.m,self.root,out);return out
 def test_split_integrity(self):
    out=self.seal();a,co,r=load_split(out/'train.json',out/'receipt.json',self.root,'train');self.assertEqual(len(a['sources']),2);self.assertEqual(len(co['annotations']),2);self.assertEqual(r['splits']['train']['generated_frames'],2)
    self.assertRaises(ValueError,load_split,out/'locked_test.json',out/'receipt.json',self.root,'train')
 def test_tampered_split(self):
    out=self.seal();p=out/'train.json';p.write_text(p.read_text()+' ');self.assertRaises(ValueError,load_split,p,out/'receipt.json',self.root,'train')
 def test_mask_refusal(self):
    self.d['sources'][0]['review_region']=[5,5,155,115];dump(self.m,self.d);self.assertRaises(ValueError,prepare,self.m,self.root,self.p/'split');self.assertFalse((self.p/'split').exists())
 def test_group_leakage(self):
    self.d['sources'][2]['match_group']=self.d['sources'][0]['match_group'];dump(self.m,self.d);self.assertRaises(ValueError,prepare,self.m,self.root,self.p/'split')
 def test_unknown_infer_no_model(self):
    z=self.d['sources'][4];q=infer(self.root/z['file'],z['sha256'],self.p/'missing_model',self.p/'missing_calib','unknown');self.assertFalse(q['candidates']);self.assertFalse(q['state_write']);self.assertIsNone(q['row_or_inventory_count'])
 def test_wrong_hash_aborts(self):
    z=self.d['sources'][4];self.assertRaises(ValueError,infer,self.root/z['file'],'0'*64,self.p/'missing_model',self.p/'missing_calib','unknown')
 def test_calibration_receipt_binding(self):
    meta=dict(checkpoint_sha256='a',dataset_manifest_sha256='b',split_receipt_sha256='c');z=dict(version='tft-body-calibration/1.0',checkpoint_sha256='a',dataset_manifest_sha256='b',receipt_sha256='wrong',selected_threshold=.5);p=self.p/'cal.json';dump(p,z);self.assertRaises(ValueError,calibration,self.p,p,meta)
class MetricsTests(unittest.TestCase):
 def row(self,p,gt):
    return dict(scene='gameplay',predictions=[dict(bbox=b,score=s) for b,s in p],targets=[dict(bbox=b,zone='bench',kind='visible_actor',visibility='clear') for b in gt])
 def test_exact_ap_and_metrics(self):
    z=self.row([([0,0,10,10],.91)],[[0,0,10,10]]);a=at_threshold([z],.5);self.assertEqual((a['tp'],a['fp'],a['fn']),(1,0,0));self.assertEqual(ap([z],.5),1);self.assertEqual(ap([z],.75),1)
 def test_duplicate_and_negative(self):
    z=self.row([([0,0,10,10],.91),([0,0,10,10],.8)],[[0,0,10,10]]);neg=self.row([([15,15,25,25],.95)],[]);a=at_threshold([z,neg],.5)
    self.assertEqual((a['tp'],a['fp'],a['fn']),(1,2,0));self.assertEqual(a['negative_frames_with_false_regions'],1);self.assertLess(ap([z,neg],.5),1)
 def test_no_truth_uncertain_metric(self):
    z=self.row([],[]);self.assertIsNone(ap([z],.5));self.assertIsNone(at_threshold([z],.5)['recall']);self.assertRaises(ValueError,choose,[z])
 def test_calibration_threshold(self):
    z=self.row([([0,0,10,10],.85),([50,50,70,70],.35)],[[0,0,10,10]]);cut,a=choose([z]);self.assertEqual(a['f1'],1);self.assertTrue(.35<cut<=.85)
if __name__=='__main__':unittest.main()
