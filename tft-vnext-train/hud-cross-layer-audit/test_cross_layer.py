import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PIL import Image,ImageDraw

import cross_layer as x
from still_builder import Builder
from ingest import connect,register


def put(path,v):
    path.write_text(json.dumps(v,sort_keys=True));return x.sha(path.read_bytes())


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'actual fixture decoder required')
class GeneratedNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory();cls.addClassCleanup(tmp.cleanup);cls.root=Path(tmp.name)
        for i in range(3):
            im=Image.new('RGB',(64,48),'navy');d=ImageDraw.Draw(im)
            d.text((22,18),'7' if i==0 else '8',fill='white');im.save(cls.root/f'fixture-{i}.png')
        media=cls.root/'fixture.mkv';subprocess.run(['ffmpeg','-v','error','-framerate','10','-i',str(cls.root/'fixture-%d.png'),'-c:v','ffv1','-pix_fmt','bgr0',str(media)],check=True)
        ev=cls.root/'rights.txt';ev.write_text('Original generated source only.')
        grant=dict(schema_version='1.0.0',grant_id='fixture',source_id='fixture',basis='synthetic_fixture',evidence_ref='fixture',
                   evidence_sha256=x.sha(ev.read_bytes()),media_sha256=x.sha(media.read_bytes()),
                   scopes=dict(analyze_local=True,train=False,evaluate=False,publish_labels=False,redistribute_media=False,use_audio=False),
                   expires_at=None,completed_game=False,dataset_class='synthetic_fixture',family_key='fixture')
        gp=cls.root/'grant';put(gp,grant);cls.db=cls.root/'registry.sqlite'
        with connect(cls.db) as c:register(c,media,gp,ev)
        dr=cls.root/'draft';x.native.build_index(media,cls.db,'fixture',dr,include_fixtures=True);idx=json.loads(dr.read_bytes())
        for n,r in enumerate(idx['rows']):
            r.update(timestamp_reviewed=True,timestamp_reviewer_id='fixture',context=dict(reviewed=True,reviewer_id='fixture',segment_id='segment',camera_id='camera',view='own',phase='planning'))
            if n:r['interval']=dict(previous_frame_id=idx['rows'][n-1]['frame_id'],previous_source_sha256=idx['rows'][n-1]['source_sha256'],reviewed=True,reviewer_id='fixture',state='clear',camera_cut=False)
        idx['timestamp_review_complete']=True;cls.index=cls.root/'index';cls.ih=put(cls.index,idx);cls.idx=idx
        queue=cls.root/'queue';put(queue,dict(schema_version=x.native.SCHEMA,kind='review_requests',index_sha256=cls.ih,asset_sha256=idx['asset_sha256'],purpose='generated_fixture',
                                        review_sha256=x.sha(b'generated fixture reviewed export request'),requests=[x.native.fields(r,x.native.QL) for r in idx['rows']]))
        dest=cls.root/'native';x.native.extract(media,cls.db,'fixture',cls.index,queue,dest,include_fixtures=True);cls.receipt=dest/'receipt.json';cls.rh=x.sha(cls.receipt.read_bytes())
        cls.row=idx['rows'][0];raw=(dest/cls.row['file']).read_bytes()
        hdr=f"P6\n64 48\n255\n".encode();assert raw.startswith(hdr);cls.im=Image.frombytes('RGB',(64,48),raw[len(hdr):])
        cls.png=cls.root/'frame.png';cls.im.save(cls.png);cls.ph=x.sha(cls.png.read_bytes())

    def setUp(self):
        self.t=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(self.t.cleanup);self.d=Path(self.t.name)
        self.roi=[20,16,37,32];self.roih=x.sha(self.im.crop(self.roi).tobytes())
        self.builder=Builder();b=self.builder
        s=b.still(sha=self.ph,locator='fixture:native-png',group_key='fixture-family',width=64,height=48,view_role='own',view_status='verified_visible_context',view_box=[0,0,64,48],verified=True)
        self.sub=b.subject(s,'hud_field','gold-literal');self.s=s;self.e=b.evidence(s,'visible_pixels','fixture:hud','Direct generated crop.',self.roi,self.roih,'raw_rgb')
        self.reading=dict(frame_id=self.row['frame_id'],source_sha256=self.row['source_sha256'],field='economy.gold',value=7,status='visible',reviewed_by_human=True,reviewer_id='time-reader')
        self.temp=dict(schema_version=x.brackets.SCHEMA,asset_sha256=self.idx['asset_sha256'],index_sha256=self.ih,purpose='generated_fixture',
                       single_game_single_own_pov_reviewed=True,reviewer_id='temporal-context',game_id='fixture-game',own_pov_id='fixture-own',
                       development_only_not_held_out=True,local_review_permitted=True,readings=[self.reading])
        self.temporal_record=x.sha(b'fixture-review-temporal')
        self.records=[]

    def claim(self,who,val,status='known',origin='manual_label',basis='visible_text',record=None,parents=(),note='fixture'):
        b=self.builder
        cid=b.claim(self.s,self.sub,'economy.gold',origin,status,basis,value=val,reviewer=who,note=note,evidence=[self.e])
        self.records.append(dict(claim_id=cid,evidence_id=self.e,review_record_sha256=record or x.sha((who+note).encode()),ancestor_review_sha256s=list(parents)))
        return cid

    def pack(self,changes=None):
        r=self.d/'still';rh=put(r,self.builder.finish());t=self.d/'temporal';th=put(t,self.temp)
        q=dict(schema=x.JOIN,scope='same_native_occurrence_own_visible_literal_hud_diagnostic',source_export_sha256=self.rh,index_sha256=self.ih,
               temporal_review_sha256=th,still_release_sha256=rh,locator=x.native.fields(self.row,x.native.LOC),still_png_sha256=self.ph,
               still_subject_id=self.sub,field='economy.gold',roi_xyxy_px=self.roi,roi_rgb_sha256=self.roih,
               native_occurrence_evidence_sha256=x.sha(b'fixture occurrence evidence'),temporal_review_record_sha256=self.temporal_record,
               independent_semantic_context_review_attested=True,claim_lineage=self.records)|(changes or {})
        bp=self.d/'binding';bh=put(bp,q)
        return dict(receipt=self.receipt,receipt_sha=self.rh,index=self.index,index_sha=self.ih,temporal=t,temporal_sha=th,registry=self.db,grant_id='fixture',
                    still_png=self.png,still_release=r,still_release_sha=rh,binding_file=bp,binding_sha=bh,include_fixtures=True)

    def test_conflict_agreement_unknown_machine_and_shared_lineage(self):
        self.claim('still-reader-a',5);self.claim('still-reader-b',7);self.claim('still-reader-c',None,status='unknown',basis='unknown')
        self.claim('not-time-reader',6,record=self.temporal_record)
        self.claim('TIME-READER',4)
        m=self.builder.run('fixture-model','v1',x.sha(b'config'));cid=self.builder.claim(self.s,self.sub,'economy.gold','machine_prediction','ambiguous','machine_only',run=m,evidence=[self.e],candidates=[dict(value=5,score_kind='rank_only')])
        self.records.append(dict(claim_id=cid,evidence_id=self.e,review_record_sha256=None,ancestor_review_sha256s=[]))
        o=x.audit(**self.pack());self.assertEqual(o['comparison_counts'],dict(independent_readings_agree=1,independent_readings_conflict=1,nonmanual_candidate_or_context_not_truth=1,shared_review_lineage_not_independent=2,unknown_or_hidden_preserved=1))
        self.assertFalse(o['claim_overwritten_or_promoted']);self.assertFalse(o['still_clock_assigned'])

    def test_superseded_ancestry_preserved_and_shared_review_not_independent(self):
        a=self.claim('first',6,record=self.temporal_record);new=self.claim('adjudicator',7,origin='adjudicated_label',parents=[self.temporal_record])
        self.builder.relation(new,a,'supersedes','Generated adjudication example.')
        out=x.audit(**self.pack())
        self.assertEqual(out['comparison_counts'],dict(shared_review_lineage_not_independent=1,superseded_still_claim_preserved=1))
        self.assertEqual(out['reused_still_review_lineage_digest_count'],1)
        self.records[-1]['ancestor_review_sha256s']=[]
        with self.assertRaisesRegex(ValueError,'ancestor lineage'):x.audit(**self.pack())

    def test_hidden_temporal_reading_and_exact_other_roi(self):
        self.claim('still-reader',7)
        self.reading.update(status='hidden',value=None)
        ev=self.builder.evidence(self.s,'visible_pixels','fixture:other-roi','Different crop.',[0,0,8,8],x.sha(self.im.crop([0,0,8,8]).tobytes()),'raw_rgb')
        self.builder.claim(self.s,self.sub,'economy.gold','manual_label','known','visible_text',value=9,reviewer='other',evidence=[ev])
        o=x.audit(**self.pack())
        self.assertEqual(o['comparison_counts'],{'unknown_or_hidden_preserved':1})
        self.assertEqual(o['same_subject_field_other_roi_or_unbound_evidence_count'],1)

    def test_literal_domain_mismatch_not_gameplay_rule(self):
        self.claim('still-reader',7)
        self.reading['value']=200000 # native review supports this; still contract does not
        o=x.audit(**self.pack());self.assertEqual(o['comparison_counts'],{'literal_domain_not_shared':1})

    def test_scope_receipt_and_native_locator_rejections(self):
        self.claim('still-reader',7)
        with self.assertRaisesRegex(ValueError,'scope unsupported'):x.audit(**self.pack({'field':'unit.final_reported_key'}))
        loc=x.native.fields(self.row,x.native.LOC);loc['pts']+=1
        with self.assertRaisesRegex(ValueError,'exact reviewed native index'):x.audit(**self.pack({'locator':loc}))
        with self.assertRaisesRegex(ValueError,'repeated native raster'):x.audit(**self.pack({'locator':x.native.fields(self.idx['rows'][1],x.native.LOC)}))

    def test_exact_roi_and_lineage_missing_fail(self):
        self.claim('still-reader',7)
        with self.assertRaisesRegex(ValueError,'ROI bytes mismatch'):x.audit(**self.pack({'roi_rgb_sha256':'0'*64}))
        self.claim('still-reader2',8);self.records.pop()
        with self.assertRaisesRegex(ValueError,'account for all'):x.audit(**self.pack())

    def test_source_png_tamper_or_fixture_scope_reject(self):
        self.claim('still-reader',7);a=self.pack()
        with self.assertRaises(ValueError):x.audit(**(a|{'include_fixtures':False}))
        bad=self.d/'bad.png';Image.new('RGB',(64,48),'red').save(bad)
        with self.assertRaisesRegex(ValueError,'still pixels differ'):x.audit(**(self.pack({'still_png_sha256':x.sha(bad.read_bytes())})|{'still_png':bad}))

if __name__=='__main__':unittest.main()
