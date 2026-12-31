import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image
from certificate import *
H=np.array([[78.,21.,302.],[1.,-28.,538.],[.0008,.049,1.]])
def fixture():
    m=mapper();anchors=[]
    for role,cells in [('fit',[(0,0),(0,1),(0,5),(0,6),(1,0),(1,6),(2,0),(2,6),(3,0),(3,6)]),
                       ('check',[(0,2),(1,1),(2,3),(3,5)])]:
        for r,c in cells:
            anchors.append(dict(row=r,col=c,role=role,evidence='reviewed_hex_center',px=m.project(H,[m.grid_point(r,c,0)])[0].tolist()))
    return dict(source_sha256='a'*64,frame_size=[1280,720],viewport_xyxy_px=[0,0,1280,720],orientation_reviewed=True,board=dict(rows=4,shifted_parity=0,anchors=anchors))
class Tests(unittest.TestCase):
    def test_verified_indexed_grid_no_claim(self):
        z=certificate(fixture());self.assertEqual(z['loo_valid'],10);self.assertEqual(z['all_projected_cells'],28)
        self.assertLess(z['per_cell_max_loo_drift_px']['max'],1e-7);self.assertIsNone(z['review_anchor_uncertainty_px'])
        self.assertFalse(z['confidence_or_guaranteed_uncertainty_bound']);self.assertFalse(z['occupancy_or_absolute_grid_inferred'])
        self.assertEqual(z['conditional_radius_sweep'][0]['heldback_unique_expected_cell'],4)
        self.assertGreater(z['conditional_radius_sweep'][0]['hypothetical_midpoints_multi_cell_possible'],0)
    def test_multi_cell_screen_interval(self):
        q=np.array([[0.,0.],[10.,0.],[20.,0.]])
        self.assertEqual(alternatives([0,0],q,np.ones(3),0),{0})
        self.assertEqual(alternatives([5,0],q,np.ones(3),0),{0,1})
        self.assertEqual(alternatives([0,0],q,np.ones(3),5),{0,1})
    def test_refuses_unindexed_duplicate_and_orientation(self):
        p=fixture();p['orientation_reviewed']=False
        with self.assertRaises(ValueError):certificate(p)
        p=fixture();p['board']['anchors'][0]['evidence']='unlabeled_repeating_pattern'
        with self.assertRaises(ValueError):certificate(p)
        p=fixture();p['board']['anchors'].append(copy.deepcopy(p['board']['anchors'][0]))
        with self.assertRaises(ValueError):certificate(p)
    def test_withheld_residual_and_loo_degenerate(self):
        p=fixture();p['board']['anchors'][-1]['px'][0]+=100
        with self.assertRaises(ValueError):certificate(p)
        p=fixture();p['board']['anchors']=[a for a in p['board']['anchors'] if a['role']!='fit' or a['row']!=3 or a['col']==0]
        z=certificate(p);self.assertLess(z['loo_valid'],z['loo_attempts']);self.assertIsNone(z['conditional_radius_sweep'])
    def test_source_and_profile_pin(self):
        with tempfile.TemporaryDirectory() as td:
            b=Path(td);s=b/'r.png';Image.new('RGB',(1280,720),(12,34,56)).save(s)
            f=fixture();f['source_sha256']=sha(s);p=b/'p.json';p.write_text(json.dumps(f))
            self.assertTrue(run(p,sha(p),s)['source_raster_bytes_and_header_dimensions_verified'])
            with self.assertRaises(ValueError):run(p,'0'*64,s)
            s.write_bytes(s.read_bytes()+b' ')
            with self.assertRaises(ValueError):run(p,sha(p),s)
if __name__=='__main__':unittest.main()
