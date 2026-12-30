"""Generated-only tests for the independent stage policy and compact input contract."""
import unittest
from unittest.mock import patch
from PIL import Image
import numpy as np
import stage_crosscheck_predictor as stage
from compact_pp_worker import CompactPPReader
class StagePolicyTests(unittest.TestCase):
    def test_missing_independent_read_is_not_support(self):
        self.assertFalse(stage.evidence_policy('3-5',[None,None]))
    def test_contradiction_never_becomes_a_vote(self):
        self.assertFalse(stage.evidence_policy('3-5',['3-5','5-5']))
    def test_one_valid_independent_read_enough(self):
        self.assertTrue(stage.evidence_policy('3-5',[None,'3-5']))
    def test_no_original_candidate_cannot_be_promoted(self):
        self.assertFalse(stage.evidence_policy(None,['3-5']))
    def test_disagreement_with_fast_read_abstains_without_overwrite(self):
        attempt={'eligible':True,'attempted':True,'roi':[16,3,40,18],'geometry_score':0.5,'readback':{'value':'5-5','method':'two_sequence_agreement'}}
        z={'status':'research_candidate_only','fields':{'phase.round_raw':{'value':'5-5','roi':attempt['roi'],'attempts':[attempt]}}}
        with patch.object(stage.base,'predict',return_value=z),patch.object(stage.shared,'pp_fast',return_value={'value':'3-5','pp_inferences':1}):
            read=stage.predict(Image.new('RGB',(1280,720)))['fields']['phase.round_raw']
        self.assertIsNone(read['value']);self.assertEqual(read['attempts'][-1]['readback']['pp_inferences'],1)
class CompactTensorTests(unittest.TestCase):
    def test_all_widths_keep_full_resized_token(self):
        for i in range(1,321):
            w=CompactPPReader.tensor_width(i)
            self.assertTrue(i<=w<=320 and w%32==0)
        self.assertEqual(CompactPPReader.tensor_width(64),128)
        self.assertEqual(CompactPPReader.tensor_width(320),320)
    def test_impossible_width_rejected(self):
        for i in [0,321]:
            with self.assertRaises(ValueError):CompactPPReader.tensor_width(i)
    def test_ctc_output_and_zero_padding(self):
        class DummySession:
            def run(self,_unused,feed):
                x=feed['x'];self.input=x
                out=np.zeros((1,6,4),dtype=np.float32)
                for j,k in enumerate([1,1,0,2,0,3]):out[0,j,k]=1
                return [out]
        class DummyReader:
            vocab=['','3','-','5'];s=DummySession()
        reader=CompactPPReader(DummyReader());a=Image.new('RGB',(32,16),(255,0,0))
        self.assertEqual(reader.read(a),('3-5',1.0))
        x=reader.s.input
        self.assertEqual(x.shape,(1,3,48,128))
        self.assertTrue(np.all(x[:,:,:,96:]==0))
        self.assertTrue(np.all(x[:,2,:,:96]==1) and np.all(x[:,0,:,:96]==-1))
if __name__=='__main__':unittest.main()
