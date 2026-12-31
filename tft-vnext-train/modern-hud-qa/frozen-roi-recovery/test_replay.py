import unittest
from replay import verdict, box, unique
class Contract(unittest.TestCase):
    def test_visible(self):
        r={'status':'visible','value':3}
        self.assertEqual([verdict(x,r) for x in (None,3,'3',4)],['visible_abstain','exact','visible_wrong','visible_wrong'])
    def test_hidden(self):
        r={'status':'hidden','value':None}
        self.assertEqual([verdict(x,r) for x in (None,0)],['hidden_withheld','hidden_false_candidate'])
    def test_outside(self):
        for v in ((0,0,0,2),(-1,0,3,3),(0,0,641,360),(True,0,2,2)):
            with self.assertRaises(ValueError): box(v)
    def test_duplicate(self):
        with self.assertRaises(ValueError): unique([{'k':1}]*4,'k')
