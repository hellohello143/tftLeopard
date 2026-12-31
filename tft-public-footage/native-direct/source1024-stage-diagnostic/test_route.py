import unittest
from unittest.mock import patch
from PIL import Image
import route1024 as r
from fixtures import plate,receipt
class Tests(unittest.TestCase):
 def test_rational_mapping_edges(self):
    self.assertEqual(r.map_ref_box([0,0,1280,720]),[0,0,1024,576]);self.assertEqual(r.map_ref_box([1,1,6,6]),[0,0,5,5]);self.assertEqual(r.map_ref_box([1279,719,1280,720]),[1023,575,1024,576])
 def test_actual_source_crop_bytes_displaced(self):
    im,b=plate(offset=(27,19));v=r.View(im,b);local=[9,7,25,17];a=v.absolute(local)
    self.assertEqual(a,[36,26,52,36]);self.assertEqual(v.crop(local).tobytes(),im.crop(a).tobytes())
 def test_gate_unknown_no_ocr(self):
    im,b=plate();x=receipt(im,b);x['complete_viewport_independently_reviewed']=False
    z=r.predict(im,x,r.digest(x),lambda crop:self.fail('unexpected OCR'));self.assertFalse(z['qualification_allowed']);self.assertTrue(all(f['value'] is None for f in z['fields'].values()))
 def test_digest_scope_and_wrong_size(self):
    im,b=plate();x=receipt(im,b)
    self.assertIsNotNone(r.gate(im,x,'0'*64));q=im.copy();q.putpixel((0,0),(0,0,0));self.assertIsNotNone(r.gate(q,x,r.digest(x)))
    x['player_viewport_xyxy']=[0,0,1024,560];self.assertIsNotNone(r.gate(im,x,r.digest(x)))
 def test_fixture_cannot_pass_actual_scope(self):
    im,b=plate();x=receipt(im,b);x['source_scope']='authorized_current_diagnostic';self.assertIsNotNone(r.gate(im,x,r.digest(x)))
 def test_static_provenance_never_fakes_pts(self):
    from fixtures import h
    im,b=plate();x=receipt(im,b);x.update(source_scope='authorized_current_diagnostic',source_kind='authorized_local_diagnostic_static_preview',layout_scope='current_set19_diagnostic_only',source_claimed_set_id='19',layout_gate_result_sha256=h('synthetic_contract_receipt'),static_ordinal=0,pts=None,time_base=None)
    self.assertIsNone(r.gate(im,x,r.digest(x)));x['pts']=0;self.assertIsNotNone(r.gate(im,x,r.digest(x)))
 def test_no_frame_resize_and_fake_rail(self):
    im,b=plate(style='fake_world');x=receipt(im,b)
    with patch.object(Image.Image,'resize',side_effect=AssertionError('unexpected resize')):
        z=r.predict(im,x,r.digest(x),lambda crop:self.fail('fake rail should not call OCR'))
    self.assertIsNone(z['fields'][r.F]['value']);self.assertFalse(z['whole_frame_resized'])
 def test_visible_geometry_and_mocked_crop(self):
    im,b=plate();v=r.View(im,b);tt=r.tracks(v);self.assertTrue(tt)
    self.assertTrue(any(r.rail_context(v,t,'expanded')['eligible'] for t in tt))
    x=receipt(im,b);qs=r.proposals(v)
    self.assertTrue(qs)
    seen=[]
    def reader(crop):seen.append(crop.tobytes());return {'value':'3-2'}
    with patch.object(Image.Image,'resize',side_effect=AssertionError('whole-frame resize forbidden')):
        z=r.predict(im,x,r.digest(x),reader)
    self.assertEqual(z['fields'][r.F]['value'],'3-2');self.assertIsNone(z['fields']['lobby.level']['value'])
    self.assertEqual(seen,[v.crop(a['roi']).tobytes() for a in qs])
 def test_displaced_geometry_same(self):
    a,aa=plate();b,bb=plate(offset=(31,17));q=r.proposals(r.View(a,aa));z=r.proposals(r.View(b,bb));self.assertEqual(q,z)
    self.assertTrue(q);self.assertEqual(r.View(b,bb).absolute(q[0]['roi']),[q[0]['roi'][0]+31,q[0]['roi'][1]+17,q[0]['roi'][2]+31,q[0]['roi'][3]+17])
if __name__=='__main__':unittest.main()
