"""Generated exact-source provenance, confirmation and fail-closed export tests."""
import hashlib
import io
import unittest

import numpy as np
from PIL import Image

from export_positions import aggregate, export_position_records, REVIEW
from board_coordinates import grid_point, project
from still_contract import validate


DIMS=[960,560]
H=np.array([[69.,19.,208.],[1.,-32.,411.],[0.,.045,1.]])
CELL=project(H,[grid_point(1,2,0)])[0].tolist()


def bounds(point):
    x,y=point
    return [int(x)-8,int(y)-12,int(x)+9,int(y)+11]


class Tests(unittest.TestCase):
    def setUp(self):
        self.img=Image.new("RGB",DIMS,(31,49,88))
        f=io.BytesIO();self.img.save(f,format='PNG')
        self.sha=hashlib.sha256(f.getvalue()).hexdigest()
        fit=[(0,0),(0,4),(0,6),(1,1),(2,4),(3,0),(3,6)]
        check=[(0,2),(1,0),(2,3),(3,3),(3,5)]
        self.profile=dict(source_sha256=self.sha,frame_size=DIMS,viewport_xyxy_px=[0,0,*DIMS],
                          view='own',phase='planning',owner_alignment='near_same_as_screen',
                          orientation_reviewed=True,
                          board=dict(rows=4,shifted_parity=0,anchors=[dict(role=role,row=r,col=c,
                                    px=project(H,[grid_point(r,c,0)])[0].tolist(),evidence='reviewed_hex_center')
                                    for role,anchors in (('fit',fit),('check',check)) for r,c in anchors]),
                          bench_slots=[dict(region='near_bench',screen_slot=2,
                                      polygon_px=[[318,432],[378,432],[378,452],[318,452]],
                                      evidence='reviewed_bench_polygon')])
        x,y=CELL
        self.hints=dict(source_sha256=self.sha,frame_size=DIMS,coordinates='source_pixel_xyxy_half_open',
                        candidates=[dict(candidate_id='raw',bbox_xyxy_px=[x-11,y-21,x+10,y+1],
                                         point_xy_px=[x-.5,y],uncertainty_px=3.,anchor_kind='bbox_bottom_center',
                                         foot_contact_observed=False,edge_clipped=False)])
        self.scene=dict(source_sha256=self.sha,frame_size=DIMS,fields={
            k:dict(value=v,review_status=REVIEW,reviewer_id='reviewer',note='Generated synthetic evidence.',
                   bbox_xyxy_px=[318,432,378,452])
            for k,v in [('view','own'),('phase','planning'),('owner_alignment','near_same_as_screen')]})
        self.review=dict(source_sha256=self.sha,frame_size=DIMS,observations=[
            dict(observation_id='reviewed-1',body_visible_verified=True,
                 review_status=REVIEW,reviewer_id='reviewer',
                 evidence_bbox_xyxy_px=bounds(CELL),point_xy_px=CELL,
                 anchor_kind='reviewed_contact',contact_visible='yes',
                 uncertainty_px=2.,actor_kind='unit',actor_is_viewed_owner_unit=True,
                 motion_state='stationary')])

    def export(self,**params):
        return export_position_records(self.img,self.sha,profile=self.profile,hints=self.hints,
                source_family='generated-export-family',private=False,**params)

    def test_raw_detector_does_not_confirm_atlas_or_panel(self):
        doc,atlas=self.export(scene=self.scene)
        a=aggregate(doc,atlas)
        self.assertEqual(a["confirmed_slots"],0)
        self.assertEqual(a["admitted_machine_facts"],0)
        raw=doc['body_observations'][0]
        self.assertIsNone(raw['cell'])
        self.assertTrue(raw['candidates'])
        validate(atlas)

    def test_manual_exact_scene_and_contact_is_only_confirmation_path(self):
        d,a=self.export(scene=self.scene,review=self.review)
        good=[r for r in d['slots'] if r['status']=='confirmed']
        self.assertEqual(len(good),1)
        self.assertEqual(good[0]['screen_rc'],[1,2])
        atom=validate(a)['claims'][good[0]['atlas_claim_id']]
        self.assertEqual((atom['origin'],atom['status'],atom['value']),('manual_label','known',True))
        self.assertTrue(all(r['occupied'] is None for r in d['slots'] if r['status']!='confirmed'))
        self.assertFalse(any(r.get('empty') is True for r in d['slots']))
        f=d['panel_body_interface']['frame']
        self.assertFalse(f['temporal_provenance_verified'])
        self.assertIsNone(f['pts'])

    def test_scene_missing_does_not_reuse_profile_owner(self):
        d,a=self.export(review=self.review)
        self.assertEqual(d['frame']['scene']['owner_alignment'],'unknown')
        self.assertEqual(aggregate(d,a)['confirmed_slots'],0)

    def test_contact_roi_hash_and_dirty_source_rejected(self):
        self.review['observations'][0]['roi_rgb_sha256']='b'*64
        with self.assertRaisesRegex(ValueError,'ROI digest mismatch'):
            self.export(scene=self.scene,review=self.review)
        self.scene['source_sha256']='c'*64
        with self.assertRaisesRegex(ValueError,'exact source'):
            self.export(scene=self.scene)

    def test_duplicate_candidate_and_review_identity_rejected(self):
        self.review['observations'][0]['observation_id']='raw'
        with self.assertRaisesRegex(ValueError,'collide'):
            self.export(scene=self.scene,review=self.review)

    def test_conflicting_stationary_claims_do_not_confirm(self):
        y=dict(self.review['observations'][0],observation_id='reviewed-2')
        self.review['observations'].append(y)
        d,a=self.export(scene=self.scene,review=self.review)
        self.assertEqual(aggregate(d,a)['confirmed_slots'],0)

    def test_drag_and_combat_never_confirm(self):
        self.review['observations'][0]['motion_state']='dragged'
        d,a=self.export(scene=self.scene,review=self.review)
        self.assertEqual(aggregate(d,a)['confirmed_slots'],0)
        self.review['observations'][0]['motion_state']='moving'
        self.scene['fields']['phase']['value']='combat'
        d,a=self.export(scene=self.scene,review=self.review)
        self.assertEqual(aggregate(d,a)['confirmed_slots'],0)

    def test_stable_source_local_ids_and_outputs(self):
        d1,a1=self.export(scene=self.scene,review=self.review)
        d2,a2=self.export(scene=self.scene,review=self.review)
        self.assertEqual(d1,d2)
        self.assertEqual(a1,a2)
        self.assertTrue(all(x['still_id']==d1['frame']['still_id'] for x in d1['slots']))


if __name__=='__main__':unittest.main()
