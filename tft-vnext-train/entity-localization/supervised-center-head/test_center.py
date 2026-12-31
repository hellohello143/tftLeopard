import unittest,math
from detector import backend,build,descriptor,profile_sha,verify_metadata,train
torch,_=backend()
from center_head import targets,loss_for,pad_input,decode
class Tests(unittest.TestCase):
    def setUp(self):torch.set_num_threads(1)
    def test_collision_reject(self):
        with self.assertRaisesRegex(ValueError,'multiple reviewed bodies'):targets([[0,0,6,6],[2,2,8,8]],33,41,6,6)
    def test_target_decode_and_padding(self):
        h,w=33,41;bb=[12,9,30,26]
        tar=targets([bb],h,w,6,6);self.assertEqual(int(tar['valid'].sum()),30);self.assertEqual(int(tar['heatmap'].sum()),1)
        outputs={'center_logits':torch.full((1,1,6,6),-20.),'offset_logits':torch.zeros(1,2,6,6),'log_size':torch.zeros(1,2,6,6)}
        y,x=torch.nonzero(tar['heatmap'])[0].tolist();outputs['center_logits'][0,0,y,x]=20
        outputs['center_logits'][0,0,5,5]=30 # padded row cannot suppress real peaks or emit candidate
        outputs['offset_logits'][0,:,y,x]=torch.logit(tar['offset'][:,y,x].clamp(1e-6,1-1e-6))
        outputs['log_size'][0,:,y,x]=tar['log_size'][:,y,x]
        q=decode(outputs,h,w,10,.5);self.assertEqual(len(q),1);self.assertTrue(all(abs(a-b)<=1 for a,b in zip(q[0]['bbox'],bb)))
    def test_finite_training_losses_and_sizes(self):
        m=build(dict(max_source_side=192,max_detections=30));x=torch.rand(3,121,157);out=m(pad_input(x))
        self.assertEqual(tuple(out['center_logits'].shape),(1,1,16,20));self.assertEqual(tuple(out['offset_logits'].shape),(1,2,16,20));self.assertEqual(tuple(out['log_size'].shape),(1,2,16,20))
        t=targets([[20,20,45,60]],121,157,16,20);z=sum(loss_for(out,t).values());self.assertTrue(torch.isfinite(z));z.backward();self.assertTrue(m.center.weight.grad.abs().sum()>0);self.assertTrue(m.offset.weight.grad.abs().sum()>0)
        m.zero_grad(set_to_none=True);neg=targets([],121,157,16,20);z=sum(loss_for(m(pad_input(x)),neg).values());self.assertTrue(torch.isfinite(z));z.backward()
    def test_metadata_binding(self):
        meta=dict(version='tft-body-supervised-center-head/1.0',architecture=descriptor()['name'],head_descriptor=descriptor(),head_descriptor_sha256=profile_sha(),initialization='random_no_download')
        verify_metadata(meta);meta['head_descriptor_sha256']='a'*64
        with self.assertRaises(ValueError):verify_metadata(meta)
    def test_no_external_init(self):
        with self.assertRaises(ValueError):train(None,None,None,None,{},receipt_sha='none',init_checkpoint='never')
if __name__=='__main__':unittest.main()
