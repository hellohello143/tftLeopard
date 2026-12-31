import unittest,sys
from pathlib import Path
from detector import backend,build,descriptor
torch,_=backend()
from multislot_head import targets,loss_for as original
from slot_loss import loss_for as weighted
class Tests(unittest.TestCase):
    def test_gradient_scaling(self):
        tar=targets([[2,2,5,5]],17,17,4,4)
        def g(fn):
            o=dict(center_logits=torch.zeros(1,4,4,4,requires_grad=True),offset_logits=torch.zeros(1,4,2,4,4,requires_grad=True),log_size=torch.zeros(1,4,2,4,4,requires_grad=True));loss=fn(o,tar);sum(loss.values()).backward();return loss,{k:v.grad for k,v in o.items()}
        a,x=g(original);b,y=g(weighted);pos=tar['heatmap'].bool();valid=tar['valid'];neg=valid&~pos
        self.assertTrue(torch.equal(x['center_logits'][0][pos],y['center_logits'][0][pos]))
        self.assertTrue(torch.equal(x['center_logits'][0][neg]/4,y['center_logits'][0][neg]))
        self.assertTrue((y['center_logits'][0][~valid]==0).all())
        self.assertTrue(torch.equal(a['offset'],b['offset']));self.assertTrue(torch.equal(a['size'],b['size']))
        self.assertTrue(torch.equal(x['offset_logits'],y['offset_logits']));self.assertTrue(torch.equal(x['log_size'],y['log_size']))
    def test_head_unchanged(self):
        m=build(dict(max_source_side=1280,max_detections=100));self.assertEqual(sum(p.numel() for p in m.parameters()),95380);self.assertEqual(descriptor()['training_loss_profile'],'negative_slot_focal_weight_1_over_4')
    def test_empty(self):
        tar=targets([],17,17,4,4);o=dict(center_logits=torch.zeros(1,4,4,4),offset_logits=torch.zeros(1,4,2,4,4),log_size=torch.zeros(1,4,2,4,4))
        self.assertTrue(torch.equal(original(o,tar)['center']/4,weighted(o,tar)['center']))
if __name__=='__main__':unittest.main()
