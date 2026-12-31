import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import reproduce as x
from still_builder import Builder
sys.path.insert(0,str(x.ROOT/'temporal-native-frame-bridge'))
import native_frame_bridge as native
from ingest import connect,register


def put(p,v):
    p.write_text(json.dumps(v,sort_keys=True));return x.sha(p.read_bytes())


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'actual decoder fixture required')
class GeneratedPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory();cls.addClassCleanup(t.cleanup);cls.root=Path(t.name)
        for i,col in enumerate(('red','green','green','blue')):Image.new('RGB',(64,48),col).save(cls.root/f'fixture-{i}.png')
        vid=cls.root/'vfr.mkv'
        subprocess.run(['ffmpeg','-v','error','-framerate','100','-i',str(cls.root/'fixture-%d.png'),'-vf',r'setpts=if(lt(N\,2)\,N\,2+3*(N-2))+50','-fps_mode','vfr','-c:v','ffv1','-pix_fmt','bgr0',str(vid)],check=True)
        ev=cls.root/'rights';ev.write_text('Original synthetic fixture.')
        g=dict(schema_version='1.0.0',grant_id='fixture',source_id='fixture',basis='synthetic_fixture',evidence_ref='fixture',
               evidence_sha256=x.sha(ev.read_bytes()),media_sha256=x.sha(vid.read_bytes()),
               scopes=dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
               expires_at=None,completed_game=False,dataset_class='synthetic_fixture',family_key='fixture')
        gp=cls.root/'grant';put(gp,g);cls.db=cls.root/'db.sqlite'
        with connect(cls.db) as c:register(c,vid,gp,ev)
        dr=cls.root/'draft';native.build_index(vid,cls.db,'fixture',dr,include_fixtures=True);idx=json.loads(dr.read_bytes())
        for r in idx['rows']:r.update(timestamp_reviewed=True,timestamp_reviewer_id='fixture')
        idx['timestamp_review_complete']=True;ip=cls.root/'index';ih=put(ip,idx);qp=cls.root/'queue'
        put(qp,dict(schema_version=native.SCHEMA,kind='review_requests',index_sha256=ih,asset_sha256=idx['asset_sha256'],purpose='generated_fixture',
                    review_sha256=x.sha(b'generated exact request'),requests=[native.fields(r,native.QL) for r in idx['rows']]))
        exp=cls.root/'export';native.extract(vid,cls.db,'fixture',ip,qp,exp,include_fixtures=True)
        cls.receipt=exp/'receipt.json';cls.rh=x.sha(cls.receipt.read_bytes());cls.intake=cls.root/'body'
        subprocess.run([sys.executable,'-B',str(x.ROOT/'temporal-body-intake/body_intake_bridge.py'),'--receipt',str(cls.receipt),
                        '--receipt-sha256',cls.rh,'--registry',str(cls.db),'--grant-id','fixture','--out',str(cls.intake),
                        '--creator','fixture','--match','fixture','--duplicate-family','fixture','--include-fixtures'],check=True,capture_output=True)
        cls.lh=x.sha((cls.intake/'link-receipt.json').read_bytes());cls.links=json.loads((cls.intake/'link-receipt.json').read_bytes())['links']

    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(t.cleanup);self.d=Path(t.name)
        b=Builder();self.binds=[];self.roi=[4,5,14,17]
        groups={}
        for l in self.links:groups.setdefault(l['png_sha256'],[]).append(l['original']['frame_id'])
        for n,(h,ids) in enumerate(groups.items()):
            sid=None
            if n<2:
                path=self.intake/f'images/{h}.png'
                with Image.open(path) as im:crop=x.sha(im.crop(self.roi).tobytes())
                sid=b.still(sha=h,locator='fixture:native',group_key='fixture',width=64,height=48,view_role='own',view_status='verified_visible_context',view_box=[0,0,64,48])
                sub=b.subject(sid,'hud_field','gold');e=b.evidence(sid,'visible_pixels','fixture:crop','Generated raw RGB crop.',self.roi,crop,'raw_rgb')
                claim=b.claim(sid,sub,'economy.gold','manual_label','known','visible_text',value=7,reviewer='fixture',evidence=[e])
                if n==0:self.claim=claim;self.evidence=e;self.crop=crop
                if n==1:
                    unknown=b.evidence(sid,'visible_pixels','fixture:unverified','Generated signal only.',[20,20,24,24],x.sha(b'fake generated signal'),'generated_signal')
                    b.claim(sid,sub,'economy.gold','manual_label','unknown','unknown',reviewer='fixture',evidence=[unknown])
            self.binds.append(dict(png_sha256=h,atlas_still_id=sid,occurrence_frame_ids=ids))
        self.release=b.finish()
        self.report=dict(schema='tftleopard-hud-cross-layer-audit/1',scope='generated_fixture_only',source_export_sha256=self.rh,
                        still_clock_assigned=False,claim_overwritten_or_promoted=False,native_locator=self.links[0]['original'],
                        field='economy.gold',roi_rgb_sha256=self.crop,comparison_counts={'independent_readings_conflict':1},
                        observations=[dict(comparison='independent_readings_conflict',claim_id=self.claim,evidence_id=self.evidence,
                                           still_value=7,still_status='known',still_origin='manual_label',temporal_value='PRIVATE_FIXTURE_LITERAL')])

    def pack(self):
        ar=self.d/'atlas.json';as_=put(ar,self.release);self.report.setdefault('still_release_sha256',as_)
        report=self.d/'report';rs=put(report,self.report)
        m=self.d/'artifact-manifest';mh=put(m,dict(schema='tftleopard-reviewed-artifact-index-input/1',scope='private_retrospective_artifact_discovery_only',
                                  source_export_sha256=self.rh,intake_link_sha256=self.lh,expected_occurrence_artifact_kinds=['hud_cross_layer'],
                                  artifacts=[dict(kind='hud_cross_layer',file=report.name,sha256=rs,still_occurrence_link=None)]))
        idx=x.reproduce_index(self.receipt,self.rh,self.db,'fixture',self.intake,self.lh,self.d,m,mh,True)
        ix=self.d/'index';ih=put(ix,idx)
        p=self.d/'plan';ph=put(p,dict(schema=x.PLAN,scope='private_read_only_reproduction_check',source_export_sha256=self.rh,intake_link_sha256=self.lh,
                           artifact_manifest_sha256=mh,artifact_index_sha256=ih,atlas_release_sha256=as_,native_png_bindings=self.binds))
        return dict(receipt=self.receipt,receipt_sha=self.rh,registry=self.db,grant_id='fixture',intake_dir=self.intake,intake_link_sha=self.lh,private_root=self.d,
                    artifact_manifest=m,artifact_manifest_sha=mh,frozen_index=ix,frozen_index_sha=ih,atlas_release=ar,atlas_release_sha=as_,plan=p,plan_sha=ph,include_fixtures=True)

    def test_actual_generated_reproduction_and_unverified_crop_class(self):
        r=x.run(**self.pack());c=r['counts']
        self.assertTrue(r['occurrence_index_recomputed_exact_json_equal']);self.assertEqual(c['unique_native_pngs'],3)
        self.assertEqual(c['unique_pngs_with_multiple_native_occurrences'],1);self.assertEqual(c['bound_atlas_stills'],2)
        self.assertEqual(c['unique_pngs_without_atlas_still'],1);self.assertEqual(c['raw_rgb_roi_evidence_verified'],2)
        self.assertEqual(c['evidence_hash_basis_not_recomputed'],1);self.assertEqual(c['visible_pixel_evidence_without_verified_raw_crop'],3)
        self.assertEqual(c['hud_reports_exact_atlas_release_verified'],1)
        self.assertEqual(c['cross_layer_atlas_observation_references_verified'],1)
        self.assertNotIn('PRIVATE_FIXTURE_LITERAL',json.dumps(r));self.assertFalse(r['timestamps_injected_into_still_claims'])

    def test_manifest_missing_png_and_repeated_occurrence(self):
        a=self.binds.pop()
        with self.assertRaisesRegex(ValueError,'complete unique-PNG'):x.run(**self.pack())
        self.binds.append(a);self.binds[1]['occurrence_frame_ids'].pop()
        with self.assertRaisesRegex(ValueError,'full occurrence list'):x.run(**self.pack())

    def test_atlas_raw_roi_forgery_detected_despite_new_hash_pin(self):
        ev=next(e for e in self.release['evidence'] if e['id']==self.evidence)
        ev['roi_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'Atlas raw RGB ROI'):x.run(**self.pack())

    def test_cross_layer_wrong_claim_value_or_release_reference(self):
        self.report['observations'][0]['still_value']=8
        with self.assertRaisesRegex(ValueError,'observation provenance/value'):x.run(**self.pack())
        self.report['observations'][0]['still_value']=7;self.report['still_release_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'different or absent Atlas release'):x.run(**self.pack())

    def test_repin_forged_index_still_fails_reproduction(self):
        kw=self.pack();doc=json.loads(kw['frozen_index'].read_bytes());doc['selected_export_occurrences']=999
        h=put(kw['frozen_index'],doc);p=json.loads(kw['plan'].read_bytes());p['artifact_index_sha256']=h
        kw['frozen_index_sha']=h;kw['plan_sha']=put(kw['plan'],p)
        with self.assertRaisesRegex(ValueError,'differs from deterministic'):x.run(**kw)

if __name__=='__main__':unittest.main()
