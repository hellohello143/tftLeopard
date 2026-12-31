import importlib.util,unittest
from pathlib import Path
from detector import backend,build,train
from anchor_profile import descriptor,profile_sha,verify_model_metadata,verify_state_shapes
P=Path(__file__).resolve().parent
CFG=dict(min_size=128,max_size=192,rpn_pre=100,rpn_post=40,max_detections=30)
class Tests(unittest.TestCase):
    def test_descriptor_and_shape(self):
        t,_=backend();t.set_num_threads(1);t.manual_seed(999)
        m=build({**CFG,'anchor_profile':'compact_level_half_octave'});d=descriptor('compact_level_half_octave')
        self.assertEqual(d['anchors_per_location'],9)
        self.assertEqual([list(z) for z in m.rpn.anchor_generator.sizes],d['sizes'])
        verify_state_shapes(m.state_dict(),d)
        with self.assertRaisesRegex(ValueError,'head shape mismatch'):verify_state_shapes(m.state_dict(),descriptor('original'))
    def test_v2_original_parity_and_common_init(self):
        t,_=backend();t.set_num_threads(1)
        spec=importlib.util.spec_from_file_location('frozen_v2',P.parent/'supervised-body-detector-v2'/'detector.py');v2=importlib.util.module_from_spec(spec);spec.loader.exec_module(v2)
        t.manual_seed(1);old=v2.build(CFG);t.manual_seed(1);new=build({**CFG,'anchor_profile':'original'});t.manual_seed(1);compact=build({**CFG,'anchor_profile':'compact_level_half_octave'})
        a,b,c=old.state_dict(),new.state_dict(),compact.state_dict()
        self.assertEqual(set(a),set(b));self.assertEqual(set(a),set(c))
        for k in a:
            self.assertTrue(t.equal(a[k],b[k]),k)
            if k not in descriptor('original')['anchor_head_shape']:self.assertTrue(t.equal(a[k],c[k]),k)
        old.eval();new.eval()
        with t.inference_mode():
            x=t.zeros(3,128,160);o=old([x])[0];n=new([x])[0]
        for k in o:self.assertTrue(t.equal(o[k],n[k]),k)
    def test_metadata_tamper(self):
        d=descriptor('original');m=dict(version='tft-body-supervised-anchor-ablation/1.0',architecture='torchvision_fasterrcnn_mobilenet_v3_large_fpn_anchor_ablation',config={'anchor_profile':'original'},anchor_profile=d,anchor_profile_sha256=profile_sha(d),initialization='random_no_download')
        self.assertEqual(verify_model_metadata(m),d)
        m['anchor_profile_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'profile metadata mismatch'):verify_model_metadata(m)
    def test_external_checkpoint_rejected_before_data(self):
        with self.assertRaisesRegex(ValueError,'external checkpoints forbidden'):train(None,None,None,None,CFG,receipt_sha='unused',init_checkpoint=Path('not_opened.pt'))
    def test_profile_definition_matches_frozen_audit(self):
        spec=importlib.util.spec_from_file_location('frozen_profiles',P.parent/'body-anchor-profile-audit'/'profiles.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
        for n in ('original','compact_level_half_octave'):
            self.assertEqual(descriptor(n)['sizes'],[list(x) for x in f.PROFILES[n][0]])
            self.assertEqual(descriptor(n)['ratios'],[list(x) for x in f.PROFILES[n][1]])
if __name__=='__main__':unittest.main()
