import unittest
from replay import verdict
class Contract(unittest.TestCase):
    def test_exact_and_type(self):
        t={'status':'visible','value':2}
        self.assertEqual(verdict(2,t),'correct')
        self.assertEqual(verdict('2',t),'wrong')
        self.assertEqual(verdict(True,t),'wrong')
    def test_missing(self):
        self.assertEqual(verdict(None,{'status':'visible','value':'3-4'}),'abstain')
    def test_hidden_not_counted_correct(self):
        self.assertEqual(verdict(None,{'status':'hidden','value':None}),'withheld_hidden')
        self.assertEqual(verdict(6,{'status':'hidden','value':None}),'candidate_hidden')
    def test_unverified_states(self):
        for state in ('unreadable','unknown'):
            self.assertEqual(verdict(None,{'status':state,'value':None}),'withheld_'+state)
        with self.assertRaises(ValueError): verdict(None,{'status':'unknown','value':1})
