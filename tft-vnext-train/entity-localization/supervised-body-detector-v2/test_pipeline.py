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
    out=self.seal();a,co,r,rd,sd=load_split(out/'train.json',out/'receipt.json',self.root,'train',sha(out/'receipt.json'));self.assertEqual(len(a['sources']),2);self.assertEqual(len(co['annotations']),2);self.assertEqual(r['splits']['train']['generated_frames'],2)
    self.assertRaises(ValueError,load_split,out/'locked_test.json',out/'receipt.json',self.root,'train',sha(out/'receipt.json'))
 def test_tampered_split(self):
    out=self.seal();p=out/'train.json';p.write_text(p.read_text()+' ');self.assertRaises(ValueError,load_split,p,out/'receipt.json',self.root,'train',sha(out/'receipt.json'))
 def test_receipt_hash_tamper(self):
    out=self.seal();r=out/'receipt.json';old=sha(r);r.write_text(r.read_text()+' ');self.assertRaises(ValueError,load_split,out/'train.json',r,self.root,'train',old)
 def test_required_negative_control(self):
    # Remove the reviewed negative from calibration; no silent zero-negative test.
    self.d['sources']=[z for i,z in enumerate(self.d['sources']) if i!=3];dump(self.m,self.d);self.assertRaises(ValueError,prepare,self.m,self.root,self.p/'split')
 def test_real_eval_scope_rejects_generated(self):
    a=self.d['sources'][0];a['rights'].update(basis='owner_authorized_recording',authorization_review_status='explicitly_reviewed',authorization_reviewed_by='fixture',authorization_scope_note='mock rights test');dump(self.m,self.d);self.assertRaises(ValueError,prepare,self.m,self.root,self.p/'split')
 def test_mask_refusal(self):
    self.d['sources'][0]['review_region']=[5,5,155,115];dump(self.m,self.d);self.assertRaises(ValueError,prepare,self.m,self.root,self.p/'split');self.assertFalse((self.p/'split').exists())
 def test_group_leakage(self):
    self.d['sources'][2]['match_group']=self.d['sources'][0]['match_group'];dump(self.m,self.d);self.assertRaises(ValueError,prepare,self.m,self.root,self.p/'split')
 def test_unknown_infer_no_model(self):
    z=self.d['sources'][4];q=infer(self.root/z['file'],z['sha256'],self.p/'missing_model',self.p/'missing_calib','unknown');self.assertFalse(q['candidates']);self.assertFalse(q['state_write']);self.assertIsNone(q['row_or_inventory_count'])
 def test_wrong_hash_aborts(self):
    z=self.d['sources'][4];self.assertRaises(ValueError,infer,self.root/z['file'],'0'*64,self.p/'missing_model',self.p/'missing_calib','unknown')
 def test_missing_model_pins_before_load(self):
    z=self.d['sources'][4];self.assertRaises(ValueError,infer,self.root/z['file'],z['sha256'],self.p/'missing_model',self.p/'missing_calib','board_verified')
 def test_real_zero_calibration_blocks_locked_before_source_read(self):
    from detector import locked
    m=self.p/'model';m.mkdir();receipt=self.p/'receipt.json';dump(receipt,dict(dataset_scope='authorized_real_evaluation',splits={'calibration':{'sha256':'c'}}));meta=dict(checkpoint_sha256='a',dataset_manifest_sha256='b',split_receipt_sha256=sha(receipt),scope='private_authorized_supervised_training');dump(m/'metadata.json',meta);md=sha(m/'metadata.json');cal=self.p/'cal.json';dump(cal,dict(version='tft-body-calibration/2.0',checkpoint_sha256='a',dataset_manifest_sha256='b',receipt_sha256=sha(receipt),model_metadata_sha256=md,calibration_split_sha256='c',selected_threshold=.95,operating_status='no_valid_detection_threshold'));self.assertRaisesRegex(ValueError,'preserve locked test',locked,self.p/'nonexistent-locked',receipt,self.root,m,cal,self.p/'out',md,sha(cal))
 def test_calibration_receipt_binding(self):
    meta=dict(checkpoint_sha256='a',dataset_manifest_sha256='b',split_receipt_sha256='c');z=dict(version='tft-body-calibration/2.0',checkpoint_sha256='a',dataset_manifest_sha256='b',receipt_sha256='wrong',model_metadata_sha256='d',operating_status='calibrated_candidate_threshold',selected_threshold=.5);p=self.p/'cal.json';dump(p,z);self.assertRaises(ValueError,calibration,self.p,p,meta,'d',sha(p))
class CheckpointTests(unittest.TestCase):
 def test_hash_mismatch_never_deserializes(self):
    from detector import state_from_file
    from unittest.mock import Mock
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'local-checkpoint';p.write_bytes(b'not an authorized checkpoint');torch=Mock()
      self.assertRaises(ValueError,state_from_file,p,'0'*64,torch);torch.load.assert_not_called()
 def test_exact_verified_bytes_weights_only(self):
    from detector import state_from_file
    from unittest.mock import Mock
    class Tensor:
      def numel(self):return 1
      def element_size(self):return 4
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'local-checkpoint';p.write_bytes(b'generated test checkpoint bytes');torch=Mock();z={'weight':Tensor()};torch.load.return_value=z;torch.is_tensor.return_value=True
      self.assertIs(state_from_file(p,sha(p),torch),z);args,kw=torch.load.call_args;self.assertEqual(args[0].read(),p.read_bytes());self.assertTrue(kw['weights_only']);self.assertEqual(kw['map_location'],'cpu')
 def test_non_tensor_state_rejected(self):
    from detector import state_from_file
    from unittest.mock import Mock
    with tempfile.TemporaryDirectory() as d:
      p=Path(d)/'local-checkpoint';p.write_bytes(b'generated test');torch=Mock();torch.load.return_value={'unsafe_object':object()};torch.is_tensor.return_value=False
      self.assertRaises(ValueError,state_from_file,p,sha(p),torch)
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
