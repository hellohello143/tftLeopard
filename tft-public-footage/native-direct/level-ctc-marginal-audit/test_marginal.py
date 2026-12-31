import unittest,math,itertools,collections
import numpy as np
from marginal import *
def exhaustive(raw):
    p=normalize(raw);out=collections.defaultdict(float)
    for path in itertools.product(range(p.shape[1]),repeat=len(p)):
        out[collapse(path)]+=math.prod(p[t,a] for t,a in enumerate(path))
    return out
class Tests(unittest.TestCase):
 def test_exhaustive_multiple_sequences(self):
    rng=np.random.default_rng(197);n=0
    for T in (1,2,3,4,5):
      for C in (2,3,4):
        p=rng.uniform(.01,1.,(T,C));p=normalize(p);lp=ln(p);exact=exhaustive(p)
        self.assertAlmostEqual(sum(exact.values()),1,places=12)
        for q,v in exact.items():
            self.assertAlmostEqual(math.exp(logp_exact(lp,q)),v,places=12);n+=1
        d,_=diagnostic(p);self.assertLessEqual(d['greedy_log_path'],d['greedy_log_mass']+1e-12)
    self.assertGreater(n,100)
 def test_repeated_requires_blank(self):
    p=np.array([[0,1],[1,0],[0,1]],float);lp=ln(p)
    self.assertEqual(logp_exact(lp,(1,1)),0.);self.assertEqual(logp_exact(ln(p[:2]),(1,1)),NEG)
 def test_blank_and_zero_paths(self):
    p=np.array([[1,0,0],[1,0,0]],float);z,_=diagnostic(p)
    self.assertEqual(z['greedy'],());self.assertEqual(z['greedy_log_mass'],0);self.assertEqual(z['residual'],0)
    self.assertEqual(logp_exact(ln(p),(2,)),NEG)
 def test_tied(self):
    p=np.ones((4,3))/3;out=exhaustive(p);lp=ln(p)
    for q,v in out.items():self.assertAlmostEqual(math.exp(logp_exact(lp,q)),v,places=12)
    z,_=diagnostic(p);self.assertTrue(z['shortlist_disagreement']);self.assertLess(z['greedy_log_mass'],z['best_other_log_mass'])
 def test_long_stability(self):
    p=np.tile([.01,.99],(1200,1));z=logp_exact(ln(p),());self.assertTrue(np.isfinite(z));self.assertAlmostEqual(z,1200*math.log(.01))
 def test_residual_finite_subset(self):
    p=np.tile([.2,.3,.5],(5,1));z,lp=diagnostic(p)
    c=set(shortlist(lp))|{z['greedy'],()};br=exhaustive(p)
    self.assertAlmostEqual(z['residual'],sum(v for q,v in br.items() if q not in c),places=12)
 def test_unpruned_toy_shortlist_has_all_outputs(self):
    p=normalize(np.array([[.2,.3,.5],[.3,.25,.45],[.4,.4,.2],[.25,.5,.25]]));lp=ln(p);br=exhaustive(p)
    c=set(shortlist(lp,width=100,top=2));self.assertEqual(c,{q for q,v in br.items() if v>0})
    self.assertAlmostEqual(max(math.exp(logp_exact(lp,q)) for q in c),max(br.values()),places=12)
 def test_reject_bad(self):
    for p in (np.array([[0,0]]),np.array([[-1,2]]),np.array([[np.nan,1]])):
        with self.assertRaises(ValueError):normalize(p)
    with self.assertRaises(ValueError):logp_exact(ln(np.ones((1,2))/2),(0,))
if __name__=='__main__':unittest.main()
