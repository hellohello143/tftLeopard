import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageDraw

import contact_transition as x
from ingest import connect,register
from test_board_coordinates import fixture,pixel


def put(path,doc):
    path.write_text(json.dumps(doc,sort_keys=True));return x.contact.sha(path.read_bytes())


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'actual decoder fixture required')
class NativeGenerated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup);cls.root=Path(cls.tmp.name)
        cls.pts=[pixel(1,2),pixel(1,3),pixel(1,3),pixel(1,3)]
        for i,pt in enumerate(cls.pts):
            a=Image.new('RGB',(1280,720),'#354a3a');d=ImageDraw.Draw(a);cx,cy=map(round,pt)
            d.ellipse((cx-20,cy-4,cx+20,cy+5),fill='#263a2d')
            d.rectangle((cx-13,cy-42,cx+13,cy-8),fill='#ffbb66')
            d.rectangle((cx-8,cy-10,cx-2,cy),fill='#ffbb66')
            j=min(i,2);d.rectangle((20+j,20,25+j,24),fill='#ee5533')
            a.save(cls.root/f'layer-{i}.png')
        cls.media=cls.root/'fixture.mkv'
        subprocess.run(['ffmpeg','-v','error','-framerate','10','-i',str(cls.root/'layer-%d.png'),'-c:v','ffv1','-pix_fmt','bgr0',str(cls.media)],check=True)
        evidence=cls.root/'rights.txt';evidence.write_text('Generated original software fixture only.')
        grant=dict(schema_version='1.0.0',grant_id='fixture',source_id='fixture',basis='synthetic_fixture',evidence_ref='fixture',
                   evidence_sha256=x.contact.sha(evidence.read_bytes()),media_sha256=x.contact.sha(cls.media.read_bytes()),
                   scopes=dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
                   expires_at=None,completed_game=False,dataset_class='synthetic_fixture',family_key='fixture')
        gp=cls.root/'grant.json';put(gp,grant);cls.db=cls.root/'grants.sqlite'
        with connect(cls.db) as c:register(c,cls.media,gp,evidence)
        draft=cls.root/'draft';x.b.build_index(cls.media,cls.db,'fixture',draft,include_fixtures=True)
        idx=json.loads(draft.read_bytes())
        for row in idx['rows']:
            row.update(timestamp_reviewed=True,timestamp_reviewer_id='generated')
        idx['timestamp_review_complete']=True
        ip=cls.root/'index';ih=put(ip,idx);qp=cls.root/'queue'
        put(qp,dict(schema_version=x.b.SCHEMA,kind='review_requests',index_sha256=ih,asset_sha256=idx['asset_sha256'],purpose='generated_fixture',
                    review_sha256=x.contact.sha(b'generated explicit exact request list'),requests=[x.b.fields(r,x.b.QL) for r in idx['rows']]))
        cls.export=cls.root/'export';x.b.extract(cls.media,cls.db,'fixture',ip,qp,cls.export,include_fixtures=True)
        cls.receipt=cls.export/'receipt.json';cls.rh=x.contact.sha(cls.receipt.read_bytes());cls.rows=json.loads(cls.receipt.read_bytes())['frames']
        assert len(cls.rows)==4
        cls.file_bytes={}
        for i,r in enumerate(cls.rows):
            rgb,_=x.bridge.ppm_pixels(cls.export,r)
            cls.file_bytes[i]=x.bridge.png_bytes(rgb,r['frame_size'])

    def setUp(self):
        self.tmp1=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(self.tmp1.cleanup);self.d=Path(self.tmp1.name)
        self.ends=[self.endpoint(i) for i in range(4)]

    def endpoint(self,i):
        raw=self.file_bytes[i];pn=self.d/f'frame-{i}.png';pn.write_bytes(raw);h=x.contact.sha(raw);im=x.contact.raster(raw)
        roi=[int(self.pts[i][0])-35,int(self.pts[i][1])-60,int(self.pts[i][0])+36,int(self.pts[i][1])+25]
        p=self.d/f'profile-{i}.json';ph=put(p,fixture()|{'source_sha256':h})
        review=dict(schema=x.contact.REVIEW,scope='independent_local_visual_contact_review',source_sha256=h,
                    native_rgb_sha256=x.contact.sha(im.tobytes()),frame_size=list(im.size),observation_id=f'body-{i}',
                    roi_xyxy_px=roi,roi_rgb_sha256=x.contact.crop_sha(im,roi),state='visible_floor_contact',motion='stationary',
                    point_xy_px=self.pts[i],uncertainty_px=2,bbox_xyxy_px=None,direct_visible_floor_contact_verified=True,independent_from_other_review=True)
        a=self.d/f'a-{i}.json';b=self.d/f'b-{i}.json';ah=put(a,review|{'reviewer_id':'endpoint-a'});bh=put(b,review|{'reviewer_id':'endpoint-b'})
        return dict(schema=x.END,locator=x.loc(self.rows[i]),png_file=pn.name,png_sha256=h,profile_file=p.name,profile_sha256=ph,
                    first_review_file=a.name,first_review_sha256=ah,second_review_file=b.name,second_review_sha256=bh,adjudicator='endpoint-third')

    def pack(self,i,j,change_first=None,change_second=None):
        a=self.d/'left';b=self.d/'right';ah=put(a,self.ends[i]);bh=put(b,self.ends[j])
        base=dict(schema=x.LINK,scope='independent_anonymous_instance_and_context_interval_review',export_receipt_sha256=self.rh,endpoint_sha256=[ah,bh],
                  endpoint_locators=[self.ends[i]['locator'],self.ends[j]['locator']],endpoint_observation_ids=[f'body-{i}',f'body-{j}'],
                  independence_attested=True,segment_id='fixture-segment',camera_id='fixture-camera',own_view_session_id='fixture-view',stage='2-1',
                  phase_view='own_planning',interval_state='clear_same_camera',association_state='same_anonymous_instance',evidence_sha256=x.contact.sha(b'fixture interval'))
        l=self.d/'link-a';r=self.d/'link-b';lh=put(l,base|{'reviewer_id':'first-link'}|(change_first or {}));rh=put(r,base|{'reviewer_id':'second-link'}|(change_second or {}))
        return dict(receipt=self.receipt,receipt_sha=self.rh,registry=self.db,grant_id='fixture',private_root=self.d,left=a,left_sha=ah,right=b,right_sha=bh,
                    first_link=l,first_link_sha=lh,second_link=r,second_link_sha=rh,adjudicator='link-third',include_fixtures=True)

    def test_actual_native_distinct_slots_and_no_move_event(self):
        o=x.audit(**self.pack(0,1))
        self.assertEqual(o['status'],'candidate_only');self.assertTrue(o['possible_slot_change']);self.assertFalse(o['observed_same_endpoint_slot'])
        self.assertEqual(o['sample_gap_seconds_exact'],[1,10])
        self.assertEqual([e['candidate_screen_slot']['screen_col'] for e in o['endpoint_observations']],[2,3])
        self.assertIsNone(o['inferred_move_action_event_count_time_path']);self.assertFalse(o['source_event_or_training_label_produced'])

    def test_same_endpoint_not_continuous_stay(self):
        o=x.audit(**self.pack(1,2))
        self.assertTrue(o['observed_same_endpoint_slot']);self.assertFalse(o['possible_slot_change']);self.assertFalse(o['continuous_stationary_presence_inferred'])

    def test_gap_and_link_context_breaks(self):
        self.assertEqual(x.audit(**self.pack(0,2))['reason'],'not_adjacent_native_decoder_occurrences')
        self.assertEqual(x.audit(**(self.pack(0,1)|{'max_gap_ms':20}))['reason'],'unverified_or_excessive_exact_pts_gap')
        for changes,want in [({'interval_state':'cut'},'cut_changed_occluded_or_unreviewed_interval'),({'interval_state':'occluded'},'cut_changed_occluded_or_unreviewed_interval'),
                             ({'phase_view':'scout'},'unverified_or_disagreeing_own_view_context'),({'camera_id':'other'},'unverified_or_disagreeing_own_view_context'),
                             ({'association_state':'possible_same'},'anonymous_instance_link_not_independently_supported'),
                             ({'association_state':'different'},'anonymous_instance_link_not_independently_supported')]:
            o=x.audit(**self.pack(0,1,change_second=changes));self.assertEqual(o['reason'],want);self.assertIsNone(o['possible_slot_change'])

    def test_occluded_or_ambiguous_contact_withholds(self):
        for state in ('occluded','ambiguous','bbox_bottom_proxy'):
            for n,k in [('first_review_file','first_review_sha256'),('second_review_file','second_review_sha256')]:
                p=self.d/self.ends[1][n];r=json.loads(p.read_bytes());r.update(state=state,point_xy_px=None,uncertainty_px=None,direct_visible_floor_contact_verified=False)
                if state=='bbox_bottom_proxy':r['bbox_xyxy_px']=r['roi_xyxy_px']
                self.ends[1][k]=put(p,r)
            o=x.audit(**self.pack(0,1));self.assertEqual(o['reason'],'one_or_both_contact_slots_unresolved');self.assertIsNone(o['possible_slot_change'])

    def test_actual_repeated_pixels_do_not_become_two_observations(self):
        self.assertEqual(self.rows[2]['source_sha256'],self.rows[3]['source_sha256'])
        o=x.audit(**self.pack(2,3))
        self.assertEqual(o['reason'],'repeated_native_pixels');self.assertIsNone(o['observed_same_endpoint_slot'])

    def test_geometrically_ambiguous_adjacent_hex_contact(self):
        middle=[(a+b)/2 for a,b in zip(pixel(1,3),pixel(1,4))]
        roi=[int(middle[0])-35,int(middle[1])-35,int(middle[0])+36,int(middle[1])+36]
        im=x.contact.raster(self.file_bytes[1])
        for f,k in [('first_review_file','first_review_sha256'),('second_review_file','second_review_sha256')]:
            p=self.d/self.ends[1][f];r=json.loads(p.read_bytes())
            r.update(point_xy_px=middle,roi_xyxy_px=roi,roi_rgb_sha256=x.contact.crop_sha(im,roi))
            self.ends[1][k]=put(p,r)
        o=x.audit(**self.pack(0,1));self.assertEqual(o['reason'],'one_or_both_contact_slots_unresolved')

    def test_profile_geometry_changed_abstains(self):
        p=self.d/self.ends[1]['profile_file'];r=json.loads(p.read_bytes());r['bench_slots'][0]['polygon_px'][0][0]+=1
        self.ends[1]['profile_sha256']=put(p,r)
        self.assertEqual(x.audit(**self.pack(0,1))['reason'],'different_or_unverified_screen_calibration_geometry')

    def test_tampering_or_false_png_binding_rejected(self):
        q=copy.deepcopy(self.ends[1]);self.ends[1]['locator']['pts']+=1
        with self.assertRaisesRegex(ValueError,'exact native exported occurrence'):x.audit(**self.pack(0,1))
        self.ends[1]=q
        self.ends[1]['png_file']=self.ends[0]['png_file'];self.ends[1]['png_sha256']=self.ends[0]['png_sha256']
        with self.assertRaisesRegex(ValueError,'native RGB differ'):x.audit(**self.pack(0,1))

    def test_link_review_alias_or_wrong_source_locator_fail(self):
        with self.assertRaisesRegex(ValueError,'distinct adjudicator'):x.audit(**self.pack(0,1,change_second={'reviewer_id':' FIRST-LINK '}))
        with self.assertRaisesRegex(ValueError,'exact temporal/contact endpoints'):x.audit(**self.pack(0,1,change_second={'endpoint_observation_ids':['other','body-1']}))
        with self.assertRaises(ValueError):x.audit(**(self.pack(0,1)|{'include_fixtures':False}))


if __name__=='__main__':unittest.main()
