import unittest,sys,tempfile
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
from detector import backend,build,train,profile_sha,descriptor,verify_metadata
torch,_=backend()
from multislot_head import targets,decode,loss_for,pad_input
from center_head import targets as v1targets
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'training-assignment-coverage'))
from cases import CASES
from prepare import dump,sha
class Tests(unittest.TestCase):
    def setUp(self):torch.set_num_threads(1)
    def test_capacity_and_deterministic_order(self):
        q=CASES['crowded_tiny_integer'];a=targets(q,360,640,46,80);b=targets(q[::-1],360,640,46,80)
        for k in a:self.assertTrue(torch.equal(a[k],b[k]),k)
        self.assertEqual(int(a['heatmap'].sum()),12)
        with self.assertRaisesRegex(ValueError,'multiple reviewed bodies'):v1targets(q,360,640,46,80)
    def test_overflow_and_duplicate(self):
        q=[[96+x,96+y,97+x,97+y] for y in (0,2) for x in (0,2,4)]
        with self.assertRaisesRegex(ValueError,'more than four'):targets(q,360,640,46,80)
        with self.assertRaisesRegex(ValueError,'duplicate'):targets([q[0],q[0]],360,640,46,80)
    def test_generated_decode_all_slots(self):
        q=CASES['crowded_tiny_integer'];h,w=360,640;fh,fw=46,80;tar=targets(q,h,w,fh,fw)
        logits=torch.where(tar['heatmap']>0,torch.tensor(20.),torch.tensor(-20.))[None]
        outputs=dict(center_logits=logits,offset_logits=torch.logit(tar['offset'].clamp(1e-6,1-1e-6))[None],log_size=tar['log_size'][None])
        result=decode(outputs,h,w,30,.5)
        self.assertEqual(len(result),len(q))
        diff=np.abs(np.array([r['bbox'] for r in result])[:,None,:]-np.array(q)[None,:,:]).max(axis=2)
        i,j=linear_sum_assignment((diff<=1).astype(int),maximize=True)
        self.assertEqual(int((diff[i,j]<=1).sum()),len(q))
    def test_tiny_border_and_padding(self):
        q=CASES['border_small'];tar=targets(q,360,640,46,80)
        self.assertEqual(int(tar['heatmap'].sum()),2)
        self.assertFalse(tar['valid'][:,45,0].any())
    def test_shapes_and_finite_grad(self):
        m=build(dict(max_source_side=192,max_detections=30));t=torch.rand(3,121,157);out=m(pad_input(t))
        self.assertEqual(tuple(out['offset_logits'].shape),(1,4,2,16,20));self.assertEqual(tuple(out['center_logits'].shape),(1,4,16,20))
        q=targets([[8,8,10,10],[10,8,12,10],[8,10,10,12],[10,10,12,12]],121,157,16,20);loss=sum(loss_for(out,q).values());self.assertTrue(torch.isfinite(loss));loss.backward();self.assertTrue(m.offset.weight.grad.abs().sum()>0)
    def test_real_gate_before_source_open(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'receipt.json';dump(p,{'dataset_scope':'authorized_real_evaluation'})
            with self.assertRaisesRegex(ValueError,'real training forbidden'):train(Path('never'),p,Path('never'),Path(td)/'out',{},receipt_sha=sha(p))
    def test_v1_metadata_rejected(self):
        with self.assertRaisesRegex(ValueError,'architecture metadata incompatible'):verify_metadata({'version':'tft-body-supervised-center-head/1.0'})
if __name__=='__main__':unittest.main()
