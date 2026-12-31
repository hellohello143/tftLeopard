import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image

import artifact_index as x
from ingest import connect,register


def put(path,v):
    path.write_text(json.dumps(v,sort_keys=True));return x.b.digest(path.read_bytes())


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'actual decoder required')
class VFRFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t=tempfile.TemporaryDirectory();cls.addClassCleanup(t.cleanup);cls.root=Path(t.name)
        for i,c in enumerate(('red','green','blue','blue')):Image.new('RGB',(64,48),c).save(cls.root/f'fixture-{i}.png')
        video=cls.root/'vfr.mkv'
        subprocess.run(['ffmpeg','-v','error','-framerate','100','-i',str(cls.root/'fixture-%d.png'),'-vf',r'setpts=if(lt(N\,2)\,N\,2+3*(N-2))+50','-fps_mode','vfr','-c:v','ffv1','-pix_fmt','bgr0',str(video)],check=True)
        ev=cls.root/'rights.txt';ev.write_text('Original generated software fixture.')
        grant=dict(schema_version='1.0.0',grant_id='fixture',source_id='fixture',basis='synthetic_fixture',evidence_ref='fixture',
                   evidence_sha256=x.b.digest(ev.read_bytes()),media_sha256=x.b.digest(video.read_bytes()),
                   scopes=dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
                   expires_at=None,completed_game=False,dataset_class='synthetic_fixture',family_key='fixture')
        gp=cls.root/'grant';put(gp,grant);cls.db=cls.root/'db'
        with connect(cls.db) as con:register(con,video,gp,ev)
        cls.g,cls.ge=x.bridge.grant_evidence(cls.db,'fixture',True)
        draft=cls.root/'draft';x.b.build_index(video,cls.db,'fixture',draft,include_fixtures=True);idx=json.loads(draft.read_bytes())
        for r in idx['rows']:r.update(timestamp_reviewed=True,timestamp_reviewer_id='generated')
        idx['timestamp_review_complete']=True;ip=cls.root/'index';ih=put(ip,idx);qp=cls.root/'queue'
        put(qp,dict(schema_version=x.b.SCHEMA,kind='review_requests',index_sha256=ih,asset_sha256=idx['asset_sha256'],purpose='generated_fixture',
                    review_sha256=x.b.digest(b'generated reviewed selected occurrence list'),requests=[x.b.fields(r,x.b.QL) for r in idx['rows']]))
        exp=cls.root/'export';x.b.extract(video,cls.db,'fixture',ip,qp,exp,include_fixtures=True)
        cls.receipt=exp/'receipt.json';cls.rh=x.b.digest(cls.receipt.read_bytes());cls.intake=cls.root/'body-intake'
        x.bridge.create(cls.receipt,cls.rh,cls.db,'fixture',cls.intake,creator='generated',match='fixture-match',duplicate_family='fixture-family',include_fixtures=True)
        cls.lh=x.b.digest((cls.intake/'link-receipt.json').read_bytes());cls.links=json.loads((cls.intake/'link-receipt.json').read_bytes())['links']
        assert len(cls.links)==4

    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(t.cleanup);self.d=Path(t.name);self.items=[]

    def artifact(self,k,doc,occ=None):
        p=self.d/f'{len(self.items)}.json';h=put(p,dict(schema=x.KINDS[k])|doc);binding=None
        if occ is not None:
            l=self.links[occ];bp=self.d/f'binding-{len(self.items)}'
            bh=put(bp,dict(schema=x.LINK,scope='reviewed_still_occurrence_link_only_no_clock_injection',source_export_sha256=self.rh,
                           artifact_sha256=h,native_locator=l['original'],source_png_sha256=l['png_sha256'],
                           occurrence_review_evidence_sha256=x.b.digest(b'generated occurrence record'),reviewed_occurrence_binding_attested=True))
            binding=dict(file=bp.name,sha256=bh)
        self.items.append(dict(kind=k,file=p.name,sha256=h,still_occurrence_link=binding))
        return h

    def hud(self,occ=0):
        return self.artifact('hud_cross_layer',dict(scope='generated_fixture_only',source_export_sha256=self.rh,still_clock_assigned=False,
                             claim_overwritten_or_promoted=False,native_locator=self.links[occ]['original'],
                             comparison_counts={'independent_readings_conflict':1},observations=[dict(comparison='independent_readings_conflict',still_value='PRIVATE_TEST_GOLD_LITERAL')]))

    def contact(self,occ):
        l=self.links[occ]
        return self.artifact('visible_contact',dict(scope='generated_software_fixture',confirmed_occupancy=False,body_identity_or_owner_inferred=False,
                             status='withheld',source_sha256=l['png_sha256'],native_rgb_sha256=l['native_rgb24_sha256']),occ)

    def pack(self):
        m=self.d/'manifest';mh=put(m,dict(schema=x.MANIFEST,scope='private_retrospective_artifact_discovery_only',source_export_sha256=self.rh,
                                     intake_link_sha256=self.lh,expected_occurrence_artifact_kinds=list(x.FRAME_KINDS),artifacts=self.items))
        return dict(receipt=self.receipt,receipt_sha=self.rh,registry=self.db,grant_id='fixture',intake_dir=self.intake,intake_link_sha=self.lh,
                    private_root=self.d,manifest=m,manifest_sha=mh,include_fixtures=True)

    def test_exact_vfr_and_integrity_index_missing_and_conflict_flags(self):
        a=self.hud();c=self.contact(1);repeat=self.contact(2)
        l,z=self.links[2:4]
        t=self.artifact('timed_contact_pair',dict(scope='generated_software_fixture',source_export_sha256=self.rh,asset_sha256=self.ge['asset_sha256'],
                                                source_grant_sha256=self.ge['record_sha256'],source_event_or_training_label_produced=False,status='withheld',
                                                endpoint_observations=[dict(locator=e['original'],png_sha256=e['png_sha256']) for e in (l,z)]))
        tk=self.artifact('sparse_track_audit',dict(access='private_local_retrospective_only',source_export_sha256=self.rh,source_grant_sha256=self.ge['record_sha256'],
                                               dataset_class='synthetic_fixture',sampled_occurrences=4,identity_labels_emitted=False,time_interpolation_emitted=False,
                                               counts=dict(known_different_instance_links=1,track_reuse_across_rejected_boundary=1)))
        tr=self.artifact('terminal_roster',dict(access='private_retrospective_review_only',identities_or_training_labels_emitted=False,timestamps_inferred=False,
                                               minimum_reviewed_cards_without_a_distinct_compatible_row=1))
        r=x.build(**self.pack());self.assertEqual(r['selected_export_occurrences'],4)
        loc=[e['locator'] for e in r['occurrences']]
        self.assertGreater(loc[0]['pts'],0);gaps=[b['pts']-a['pts'] for a,b in zip(loc,loc[1:])];self.assertGreater(len(set(gaps)),1)
        self.assertEqual(r['occurrences'][0]['artifact_ids'],[a]);self.assertEqual(r['occurrences'][1]['artifact_ids'],[c])
        self.assertEqual(r['occurrences'][2]['artifact_ids'],[t]);self.assertEqual(r['occurrences'][3]['artifact_ids'],[t])
        self.assertEqual(r['export_wide_artifact_ids'],[tk]);self.assertEqual(r['detached_artifact_ids'],[repeat,tr])
        self.assertEqual(r['selected_occurrences_with_kind'],dict(partial_region_body=0,stage_loss=0,visible_contact=1,hud_cross_layer=1,timed_contact_pair=2))
        self.assertIn('recorded_independent_hud_reading_conflict',r['occurrences'][0]['recorded_flags'])
        self.assertNotIn('PRIVATE_TEST_GOLD_LITERAL',json.dumps(r));self.assertFalse(r['event_timeline_or_still_clocks_created'])

    def test_body_region_and_stage_scope_and_consistency(self):
        a=self.artifact('partial_region_body',dict(scope='generated_software_fixture',whole_frame_precision_ap_or_tn_reported=False,
                     identity_training_or_qualification_claimed=False,coverage='partial_diagnostic',missed_known_references=1,source_sha256=self.links[0]['png_sha256']),0)
        b=self.artifact('stage_loss',dict(source_scope='generated_software_fixture',identity_labels_or_training_admitted=False,
                     whole_frame_precision_or_ap_reported=False,coverage='exhaustive_visible',source_sha256=self.links[1]['png_sha256']),1)
        o=x.build(**self.pack())
        self.assertEqual(o['occurrences'][0]['artifact_ids'],[a]);self.assertEqual(o['occurrences'][1]['artifact_ids'],[b])
        self.assertIn('recorded_known_reference_misses',o['occurrences'][0]['recorded_flags'])
        self.hud(1);p=self.d/self.items[-1]['file'];v=json.loads(p.read_bytes());v['comparison_counts']['independent_readings_conflict']=2
        self.items[-1]['sha256']=put(p,v)
        with self.assertRaisesRegex(ValueError,'HUD consistency counts mismatch'):x.build(**self.pack())

    def test_pin_tamper_duplicate_and_path_rejected(self):
        self.hud();kw=self.pack();p=self.d/self.items[0]['file'];raw=p.read_bytes();p.write_bytes(raw+b' ')
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):x.build(**kw)
        p.write_bytes(raw);self.items.append(dict(self.items[0]))
        with self.assertRaisesRegex(ValueError,'duplicate or unsupported'):x.build(**self.pack())
        self.items.pop();self.items[0]['file']='../external.json'
        with self.assertRaisesRegex(ValueError,'outside specified'):x.build(**self.pack())

    def test_native_and_still_link_mismatch_fail(self):
        a=self.hud();p=self.d/self.items[0]['file'];doc=json.loads(p.read_bytes());doc['native_locator']['pts']+=1
        self.items[0]['sha256']=put(p,doc)
        with self.assertRaisesRegex(ValueError,'unbound native report locator'):x.build(**self.pack())
        self.items=[];self.contact(0);binding=self.items[0]['still_occurrence_link'];p=self.d/binding['file'];doc=json.loads(p.read_bytes());doc['source_png_sha256']=self.links[1]['png_sha256'];binding['sha256']=put(p,doc)
        with self.assertRaisesRegex(ValueError,'still artifact/source PNG mismatch'):x.build(**self.pack())

    def test_export_and_terminal_scope_no_manual_time(self):
        self.artifact('terminal_roster',dict(access='private_retrospective_review_only',identities_or_training_labels_emitted=False,timestamps_inferred=False,
                                               minimum_reviewed_cards_without_a_distinct_compatible_row=0),0)
        with self.assertRaisesRegex(ValueError,'cannot be manually attached'):x.build(**self.pack())
        self.items=[];self.hud()
        with self.assertRaises(ValueError):x.build(**(self.pack()|{'include_fixtures':False}))

    def test_intake_png_and_receipt_tamper(self):
        self.hud();d=self.d/'copy';shutil.copytree(self.intake,d)
        p=d/self.links[0]['png_file'];p.write_bytes(p.read_bytes()+b'x')
        with self.assertRaisesRegex(ValueError,'PNG digest mismatch'):x.build(**(self.pack()|{'intake_dir':d}))
        p.write_bytes((self.intake/self.links[0]['png_file']).read_bytes())
        lr=d/'link-receipt.json';a=json.loads(lr.read_bytes());a['links'][0]['original']['pts']+=1;h=put(lr,a)
        with self.assertRaisesRegex(ValueError,'artifact digest mismatch'):x.build(**(self.pack()|{'intake_dir':d}))
        # Even with new externally pinned link hash, the mismatched locator fails.
        kw=self.pack()|{'intake_dir':d,'intake_link_sha':h}
        with self.assertRaisesRegex(ValueError,'not exact exported occurrence'):x.build(**kw)

if __name__=='__main__':unittest.main()
