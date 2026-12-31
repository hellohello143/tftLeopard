import copy
import unittest
from unittest.mock import patch
from PIL import Image
from local_hud_benchmark_v22 import result_signature, FIELDS
import native720_benchmark_v22_entry as adapter
import native720_viewport_exact as exact

class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.image=Image.new('RGB',(640,360))
        self.raw=exact.predict(self.image)

    def test_actual_refusal_matches_frozen_contract(self):
        assert self.raw['status']=='unsupported_source_viewport'
        with self.assertRaisesRegex(ValueError,'invalid model response status'):
            result_signature(self.raw,list(self.image.size))
        adapted=adapter.predict(self.image)
        sig=result_signature(adapted,list(self.image.size))
        self.assertEqual(set(sig),set(FIELDS))
        self.assertEqual(adapted | {'status':self.raw['status'],'elapsed_ms':self.raw['elapsed_ms']},self.raw)
        for q in sig.values():
            self.assertEqual(q,{'value':None,'roi':None,'attempt_count':0,'model_status':'unsupported_viewport','raw_reason':'source_raster_outside_high_quality_bounds','visibility_reason':None})

    def test_admitted_and_canonical_pass_through_unchanged(self):
        image=Image.new('RGB',(1280,720),(120,80,70))
        def backend(im):
            assert im.size==(1280,720)
            return {'status':'research_candidate_only','game_state':None,'fields':{f:{'reason':None,'attempts':[],'roi':[10,10,20,20] if j==0 else None,'value':'2-1' if j==0 else None} for j,f in enumerate(FIELDS)}}
        pos=exact.predict_with(image,backend)
        self.assertEqual(pos['status'],'research_candidate_only')
        self.assertIs(adapter.benchmark_response(pos),pos)
        self.assertEqual(result_signature(pos,list(image.size))[FIELDS[0]]['value'],'2-1')
        canonical=self.raw | {'status':'unsupported_viewport'}
        self.assertIs(adapter.benchmark_response(canonical),canonical)

    def test_malformed_refusal_rejected(self):
        for key,value in (('value','2-1'),('roi',[0,0,1,1]),('attempts',[{}]),('accepted_game_state',{}),('visibility_reason','own_hud_absent'),('reason','altered')):
            with self.subTest(key=key):
                bad=copy.deepcopy(self.raw)
                bad['fields'][FIELDS[0]][key]=value
                with self.assertRaises(ValueError): adapter.benchmark_response(bad)
        for key,value in (('game_state',{}),('source_route',{'eligible':True,'reason':self.raw['source_route']['reason']}),('fields',{})):
            with self.subTest(key=key):
                with self.assertRaises(ValueError): adapter.benchmark_response(self.raw | {key:value})

    def test_configuration_delegates(self):
        with patch.object(exact,'configure') as fn:
            self.assertIs(adapter.configure(),adapter.predict)
            fn.assert_called_once_with()

if __name__=='__main__':
    unittest.main()
