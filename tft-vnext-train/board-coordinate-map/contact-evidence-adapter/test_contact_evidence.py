import copy
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image,ImageDraw

import contact_evidence as x
from test_board_coordinates import fixture,pixel


class GeneratedLayers(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)
        self.pt=pixel(1,2);cx,cy=map(round,self.pt)
        self.roi=[cx-44,cy-66,cx+45,cy+37]
        self.bbox=[cx-20,cy-45,cx+22,cy+24]
        # Layered source: visible foreground extends below the genuine
        # illustrative contact (decorative tail); bbox bottom is not a foot.
        self.im=Image.new('RGB',(1280,720),'#34563b');draw=ImageDraw.Draw(self.im)
        draw.ellipse((cx-28,cy-3,cx+28,cy+7),fill='#25362c')
        draw.rectangle((cx-12,cy-44,cx+12,cy-10),fill='#ffcc55')
        draw.rectangle((cx-8,cy-11,cx-2,cy),fill='#e9b94e')
        draw.polygon([(cx+10,cy-15),(cx+21,cy+23),(cx+14,cy+17)],fill='#e9b94e')
        self.source=self.d/'source.png';self.im.save(self.source)
        self.sh=x.sha(self.source.read_bytes());self.rgb=x.sha(self.im.tobytes())
        self.profile=fixture()|{'source_sha256':self.sh}
        self.base=dict(schema=x.REVIEW,scope='independent_local_visual_contact_review',source_sha256=self.sh,
                      native_rgb_sha256=self.rgb,frame_size=list(self.im.size),observation_id='fixture-contact',
                      roi_xyxy_px=self.roi,roi_rgb_sha256=x.crop_sha(self.im,self.roi),state='visible_floor_contact',
                      motion='stationary',point_xy_px=self.pt,uncertainty_px=2,bbox_xyxy_px=self.bbox,
                      direct_visible_floor_contact_verified=True,independent_from_other_review=True)
        self.a=self.base|{'reviewer_id':'first'};self.b=self.base|{'reviewer_id':'second'}
        self.mask=self.d/'mask.png';mask=Image.new('L',(self.roi[2]-self.roi[0],self.roi[3]-self.roi[1]),0)
        md=ImageDraw.Draw(mask);md.rectangle((22,20,55,60),fill=255);md.polygon([(55,50),(64,89),(58,81)],fill=255);mask.save(self.mask)
        self.desc=dict(schema=x.MASK,scope='manual_visible_foreground_only',source_sha256=self.sh,native_rgb_sha256=self.rgb,
                       observation_id='fixture-contact',roi_xyxy_px=self.roi,roi_rgb_sha256=self.base['roi_rgb_sha256'],
                       mask_sha256=x.sha(self.mask.read_bytes()),method_evidence_sha256=x.sha(b'generated foreground annotation'),reviewer_id='mask-reviewer')

    def put(self,k,d):
        p=self.d/k;p.write_text(json.dumps(d));return p,x.sha(p.read_bytes())

    def run_audit(self,attach_mask=False):
        pr,ph=self.put('profile',self.profile);a,ah=self.put('left',self.a);b,bh=self.put('right',self.b)
        kw=dict(source=self.source,source_sha=self.sh,profile=pr,profile_sha=ph,left=a,left_sha=ah,right=b,right_sha=bh,adjudicator='third',scope='generated_software_fixture',rights_evidence_sha=x.sha(b'generated rights'))
        if attach_mask:
            md,mh=self.put('mask-desc',self.desc);kw.update(mask=self.mask,mask_descriptor=md,mask_descriptor_sha=mh)
        return x.audit(**kw)

    def test_direct_floor_contact_and_mask_does_not_change_slot(self):
        self.b=self.b|{'point_xy_px':[self.pt[0]+1,self.pt[1]],'uncertainty_px':3}
        a=self.run_audit();b=self.run_audit(True)
        self.assertEqual(a['candidate_screen_slot'],dict(region='board',screen_row=1,screen_col=2))
        self.assertEqual(a['candidate_screen_slot'],b['candidate_screen_slot'])
        self.assertEqual(b['selected_reviewed_point_with_joint_uncertainty']['point_xy_px'],self.pt)
        self.assertAlmostEqual(b['selected_reviewed_point_with_joint_uncertainty']['uncertainty_px'],4)
        self.assertTrue(b['mask_evidence']['mask_has_no_contact_identity_or_body_authority'])
        self.assertGreater(b['mask_evidence']['visible_foreground_mask_pixel_count'],0)
        self.assertFalse(b['confirmed_occupancy']);self.assertIsNone(b['deployment_rc']);self.assertIsNone(b['empty'])

    def test_occlusion_mask_is_not_floor_contact(self):
        # Add a physically occluding layer at the genuine contact.
        cx,cy=map(round,self.pt);ImageDraw.Draw(self.im).rectangle((cx-14,cy-8,cx+11,cy+7),fill='darkgray')
        self.im.save(self.source);self.sh=x.sha(self.source.read_bytes());self.rgb=x.sha(self.im.tobytes());self.profile['source_sha256']=self.sh
        for r in (self.a,self.b):
            r.update(source_sha256=self.sh,native_rgb_sha256=self.rgb,roi_rgb_sha256=x.crop_sha(self.im,self.roi),
                     state='occluded',point_xy_px=None,uncertainty_px=None,direct_visible_floor_contact_verified=False)
        mm=Image.open(self.mask).copy();ImageDraw.Draw(mm).rectangle((cx-14-self.roi[0],cy-8-self.roi[1],cx+11-self.roi[0],cy+7-self.roi[1]),fill=0);mm.save(self.mask)
        self.desc.update(source_sha256=self.sh,native_rgb_sha256=self.rgb,roi_rgb_sha256=x.crop_sha(self.im,self.roi),mask_sha256=x.sha(self.mask.read_bytes()))
        o=self.run_audit(True)
        self.assertIsNone(o['candidate_screen_slot']);self.assertEqual(o['reason'],'no_two_direct_visible_floor_contact_reviews')
        self.assertTrue(o['mask_evidence']['mask_has_no_contact_identity_or_body_authority'])

    def test_proxy_and_disagreeing_review(self):
        self.b.update(state='bbox_bottom_proxy',point_xy_px=None,uncertainty_px=None,direct_visible_floor_contact_verified=False)
        r=self.run_audit(True)
        self.assertIsNone(r['candidate_screen_slot']);self.assertGreater(r['bbox_bottom_proxy_only_not_mapped'][1][1],self.pt[1])
        for state in ('visible_mask_only','inferred','ambiguous','unavailable'):
            self.b['state']=state;self.assertIsNone(self.run_audit()['candidate_screen_slot'])

    def test_moving_and_disjoint_uncertainty_abstain(self):
        for s in ('dragged','airborne','moving','unknown'):
            self.b['motion']=s;self.assertEqual(self.run_audit()['reason'],'not_independently_reviewed_stationary')
        self.b['motion']='stationary';self.b['point_xy_px']=[self.pt[0]+7,self.pt[1]]
        self.assertEqual(self.run_audit()['reason'],'disjoint_reviewed_contact_uncertainty')

    def test_joint_uncertainty_crosses_roi(self):
        # Both discs fit ROI separately, yet enclosing disk around exact
        # left point would extend outside the ROI.
        l,t,r,b=self.roi
        self.a['point_xy_px']=[l+3,t+20];self.a['uncertainty_px']=2
        self.b['point_xy_px']=[l+6,t+20];self.b['uncertainty_px']=2
        self.assertEqual(self.run_audit()['reason'],'combined_uncertainty_crosses_review_roi')

    def test_ambiguous_hex_boundary_and_invalid_calibration(self):
        mid=[(a+b)/2 for a,b in zip(pixel(1,2),pixel(1,3))]
        roi=[int(mid[0])-35,int(mid[1])-35,int(mid[0])+36,int(mid[1])+36]
        for r in (self.a,self.b):r.update(point_xy_px=mid,roi_xyxy_px=roi,roi_rgb_sha256=x.crop_sha(self.im,roi),bbox_xyxy_px=None)
        self.assertEqual(self.run_audit()['reason'],'calibration_or_contact_slot_not_unique')
        for r in (self.a,self.b):r.update(self.base|{'reviewer_id':r['reviewer_id']})
        next(a for a in self.profile['board']['anchors'] if a['role']=='check')['px'][0]+=80
        self.assertIsNone(self.run_audit()['candidate_screen_slot'])

    def test_bench_candidate_screen_only(self):
        pt=[465,590];roi=[425,540,505,625]
        for r in (self.a,self.b):r.update(point_xy_px=pt,roi_xyxy_px=roi,roi_rgb_sha256=x.crop_sha(self.im,roi),bbox_xyxy_px=None)
        o=self.run_audit()
        self.assertEqual(o['candidate_screen_slot'],dict(region='near_bench',screen_slot=2));self.assertIsNone(o['bench_owner_slot'])

    def test_tamper_roi_reviewer_and_mask(self):
        self.b['roi_rgb_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'ROI hash'):self.run_audit()
        self.b['roi_rgb_sha256']=self.a['roi_rgb_sha256'];self.b['reviewer_id']=' ＦＩＲＳＴ '
        with self.assertRaisesRegex(ValueError,'distinct adjudicator'):self.run_audit()
        self.b['reviewer_id']='second'
        mask=Image.open(self.mask).copy();mask.putpixel((0,0),128);mask.save(self.mask);self.desc['mask_sha256']=x.sha(self.mask.read_bytes())
        with self.assertRaisesRegex(ValueError,'binary values'):self.run_audit(True)

    def test_exact_source_profile_and_mask_digest_mismatch(self):
        old=self.source.read_bytes();self.source.write_bytes(old+b'x')
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):self.run_audit()
        self.source.write_bytes(old);self.profile['source_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'profile belongs'):self.run_audit()
        self.profile['source_sha256']=self.sh;self.desc['mask_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):self.run_audit(True)

    def test_mask_machine_scope_still_never_authority(self):
        self.desc.update(scope='machine_foreground_proposal_only',reviewer_id=None)
        for r in (self.a,self.b):r.update(state='visible_mask_only',point_xy_px=None,uncertainty_px=None,direct_visible_floor_contact_verified=False)
        o=self.run_audit(True);self.assertIsNone(o['candidate_screen_slot'])
        self.assertEqual(o['mask_evidence']['scope'],'machine_foreground_proposal_only')

if __name__=='__main__':unittest.main()
