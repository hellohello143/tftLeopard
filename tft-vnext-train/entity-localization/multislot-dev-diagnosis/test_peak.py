import unittest
from diagnose import torch,trace_decode,decode
class Tests(unittest.TestCase):
    def tensor(self):
        return dict(center_logits=torch.full((1,4,4,4),-20.),offset_logits=torch.zeros(1,4,2,4,4),log_size=torch.zeros(1,4,2,4,4))
    def test_exact_original(self):
        o=self.tensor();o['center_logits'][0,0,1,1]=10;o['center_logits'][0,1,1,1]=9
        a=trace_decode(o,31,31);self.assertEqual([{k:z[k] for k in ('bbox','score')} for z in a],decode(o,31,31))
    def test_independent_slots_retained(self):
        o=self.tensor()
        for k in range(4):o['center_logits'][0,k,1,1]=8+k
        q=trace_decode(o,31,31,min_score=.5,peak=True);self.assertEqual({z['slot'] for z in q},{0,1,2,3})
    def test_adjacent_same_slot_tradeoff(self):
        o=self.tensor();o['center_logits'][0,0,1,1]=10;o['center_logits'][0,0,1,2]=8
        self.assertEqual(len(trace_decode(o,31,31,min_score=.5)),2)
        self.assertEqual(len(trace_decode(o,31,31,min_score=.5,peak=True)),1)
    def test_padding_mask(self):
        o=self.tensor();o['center_logits'][0,0,3,3]=20;o['center_logits'][0,0,2,2]=10
        q=trace_decode(o,17,17,min_score=.5,peak=True)
        self.assertFalse(any(z['grid']==[3,3] for z in q))
if __name__=='__main__':unittest.main()
