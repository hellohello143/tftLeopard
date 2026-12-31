import unittest
from generator import *
from model import Head,torch
from evaluate import select,accept
class Tests(unittest.TestCase):
 def test_font_family_disjoint(self):
    a,b,c=[{Path(x).parent.name for x in FONTS[k]} for k in ('train','calibration','test')]
    self.assertFalse(a&b or b&c or a&c)
 def test_literal_grammar(self):
    self.assertEqual(parse(FIELDS[0],'3-3'),'3-3');self.assertIsNone(parse(FIELDS[0],'33'));self.assertIsNone(parse(FIELDS[0],'3.3'))
    self.assertEqual(parse(FIELDS[1],'11'),'11');self.assertIsNone(parse(FIELDS[1],'I1'))
    self.assertEqual(parse(FIELDS[2],'1,111'),'1111');self.assertIsNone(parse(FIELDS[2],'1,11'));self.assertIsNone(parse(FIELDS[2],'?1'))
 def test_generator_deterministic_and_invalid(self):
    a=dataset('train',36,987);b=dataset('train',36,987)
    for x,y in zip(a,b):
        self.assertEqual(x[0].tobytes(),y[0].tobytes());self.assertEqual(x[1:],y[1:]);self.assertEqual(prep(x[0]).shape,(1,16,80))
    self.assertEqual(sum(r[2] is None for r in a),12);self.assertTrue(any(r[-1]=='truncated' and r[3]==encode('?') for r in a))
 def test_output_shape(self):
    m=Head().eval()
    with torch.inference_mode():z=m(torch.zeros((2,1,16,80)))
    self.assertEqual(tuple(z.shape),(2,40,len(VOCAB)));self.assertEqual(sum(p.numel() for p in m.parameters()),8632)
 def test_no_forced_legal_or_fallback(self):
    f=FIELDS[1];q={'field':f,'truth':'5','h':'5','hscore':.02,'generic':None,'font':'A'};self.assertIsNone(accept(q,None));self.assertIsNone(select([q],f)['threshold'])
 def test_calibration_rejects_hidden(self):
    f=FIELDS[1];rr=[{'field':f,'truth':'5','h':'5','hscore':.9,'generic':None,'font':'A' if i%2==0 else 'B'} for i in range(40)]
    rr.append({'field':f,'truth':None,'h':'5','hscore':.99,'generic':None,'font':'A'})
    self.assertIsNone(select(rr,f)['threshold'])
if __name__=='__main__':unittest.main()
