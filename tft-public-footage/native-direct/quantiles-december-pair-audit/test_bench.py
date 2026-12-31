import unittest
from bench import canon,controls
class Contract(unittest.TestCase):
    def test_timing_only(self):
        self.assertEqual(canon({'x':[{'roi':[1,2,3,4],'phase_ms':4}]}),canon({'x':[{'roi':[1,2,3,4],'phase_ms':6}]}))
        self.assertNotEqual(canon({'x':[{'roi':[1,2,3,4],'value':None}]}),canon({'x':[{'roi':[1,2,3,4],'value':3}]}))
    def test_generated_controls(self):
        a,b=controls()
        self.assertEqual(a.tobytes(),b.crop((80,45,1360,765)).tobytes())
