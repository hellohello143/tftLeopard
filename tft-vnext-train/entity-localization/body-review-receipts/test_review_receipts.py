import copy
import tempfile
import subprocess
import sys
import unittest
from pathlib import Path
from PIL import Image
import numpy as np
import review_receipts as r
from intake import draft

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for i in (1,2):
            Image.fromarray(np.random.default_rng(i).integers(0,256,(64,96,3),dtype=np.uint8)).save(self.root/f'{i}.png')
        self.doc=draft(self.root,['1.png','2.png'],creator='fixture-creator',recording='fixture-recording',match='fixture-match',duplicate_family='fixture-family',partition='train')
        self.ids=[x['id'] for x in self.doc['sources']]
        self.sha=r.sha(r.encoded(self.doc));self.i=0
        self.geom=dict(scene='gameplay',coverage='exhaustive_visible',review_region=[0,0,96,64],
            verified_empty_actor_region=False,bodies=[dict(bbox_xyxy_px=[15,18,40,52],kind='visible_actor',visibility='clear',zone_hint='field')],
            ignore_regions=[])
        self.empty=dict(scene='other',coverage='exhaustive_visible',review_region=[0,0,96,64],
            verified_empty_actor_region=True,bodies=[],ignore_regions=[])
    def tearDown(self):self.tmp.cleanup()
    def save(self,who,geometry,index=0):
        self.i+=1;p=self.root/f'review-{self.i}.json';r.exclusive(p,r.create_record(self.doc,self.sha,self.root,self.ids[index],who,geometry));return p
    def pairs(self):
        slightly=copy.deepcopy(self.geom);slightly['bodies'][0]['bbox_xyxy_px']=[16,18,41,52]
        return [(self.save('reviewer A',self.geom),self.save('reviewer B',slightly)),
                (self.save('reviewer A',self.empty,1),self.save('reviewer B',self.empty,1))]
    def test_original_intake_without_authorization_remains_blocked(self):
        out,receipt=r.merge(self.doc,self.sha,self.root,self.pairs(),'adjudicator')
        self.assertEqual([s['rights'] for s in out['sources']],[s['rights'] for s in self.doc['sources']])
        self.assertFalse(out['sources'][0]['rights']['training_allowed'])
        self.assertEqual(receipt['reviewed_manifest_sha256'],r.sha(r.encoded(out)))
        self.assertEqual(out['sources'][0]['bodies'][0]['bbox_xyxy_px'],[15,18,40,52])
        self.assertTrue(out['sources'][1]['verified_empty_actor_region'])
        with self.assertRaisesRegex(ValueError,'authorization'):
            r.contract.validate(out,self.root)
    def test_generated_fixture_admitted_only_with_explicit_original_rights(self):
        for s in self.doc['sources']:
            s['rights'].update(basis='generated_original',permission_reference='software fixture',training_allowed=True)
        self.sha=r.sha(r.encoded(self.doc))
        out,_=r.merge(self.doc,self.sha,self.root,self.pairs(),'adjudicator')
        counts=r.contract.validate(out,self.root)
        self.assertEqual(counts['train']['body'],1);self.assertEqual(counts['train']['negative_frames'],1)
        self.assertEqual(len(r.contract.coco(out,self.root,'train')['annotations']),1)
    def test_distinct_reviewer_alias_rejected(self):
        a=self.save('Reviewer A',self.geom);b=self.save(' reviewer  a ',self.geom)
        with self.assertRaisesRegex(ValueError,'different adjudicator'):
            r.pair(self.doc,self.sha,self.root,a,b,'other')
    def test_adjudicator_cannot_be_reviewer_alias(self):
        a=self.save('reviewer A',self.geom);b=self.save('reviewer B',self.geom)
        with self.assertRaisesRegex(ValueError,'different adjudicator'):
            r.pair(self.doc,self.sha,self.root,a,b,'Reviewer Ａ')
    def test_duplicate_identical_box_rejected(self):
        d=copy.deepcopy(self.geom);d['bodies'].append(d['bodies'][0].copy())
        # Original diagnostic contract accepts exact duplicate labels.
        row=copy.deepcopy(self.doc['sources'][0]);row.update(d,partition='diagnostic_only',reviewers=['a'],review_status='single_reviewed')
        # add v2 mandatory null attributes
        for z in row['bodies']:z.update(identity=None,owner=None,cell=None)
        self.assertEqual(r.contract.validate(dict(version=r.contract.VERSION,sources=[row]),self.root)['diagnostic_only']['body'],2)
        with self.assertRaisesRegex(ValueError,'duplicate exact rectangle'):self.save('reviewer A',d)
    def test_overlap_many_to_one_refused(self):
        d=copy.deepcopy(self.geom);d['bodies'].append(dict(d['bodies'][0],bbox_xyxy_px=[18,19,42,50]))
        e=copy.deepcopy(d);e['bodies'][0]['bbox_xyxy_px']=[17,18,40,50]
        a=self.save('reviewer A',d);b=self.save('reviewer B',e)
        with self.assertRaisesRegex(ValueError,'ambiguous'):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_unmatched_or_label_difference(self):
        for bbox,zone in [([0,0,10,12],'field'),([15,18,40,52],'bench')]:
            d=copy.deepcopy(self.geom);d['bodies'][0].update(bbox_xyxy_px=bbox,zone_hint=zone)
            a=self.save('reviewer A',self.geom);b=self.save('reviewer B',d)
            with self.assertRaises(ValueError):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_partial_and_ignored_refused(self):
        for patch in [dict(coverage='partial_diagnostic'),dict(ignore_regions=[dict(bbox_xyxy_px=[0,0,7,7],reason='overlay')]),dict(review_region=[0,0,90,64])]:
            d=copy.deepcopy(self.geom);d.update(patch)
            a=self.save('reviewer A',d);b=self.save('reviewer B',d)
            with self.assertRaises(ValueError):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_negative_disagreement_refused(self):
        e=copy.deepcopy(self.empty);e['scene']='gameplay'
        a=self.save('reviewer A',self.geom);b=self.save('reviewer B',e)
        with self.assertRaisesRegex(ValueError,'disagreement'):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_changed_exact_source_refused(self):
        a,b=self.pairs()[0]
        Image.new('RGB',(96,64)).save(self.root/'1.png')
        with self.assertRaisesRegex(ValueError,'hash mismatch'):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_intake_change_refused(self):
        a,b=self.pairs()[0];self.doc['sources'][0]['match_group']='new-match';self.sha=r.sha(r.encoded(self.doc))
        with self.assertRaisesRegex(ValueError,'intake digest'):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_different_sources_refused(self):
        a=self.save('reviewer A',self.geom);b=self.save('reviewer B',self.geom,1)
        with self.assertRaisesRegex(ValueError,'source mismatch'):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
    def test_duplicate_key_rejected(self):
        p=self.root/'bad.json';p.write_text('{"source_id":"a","source_id":"b"}')
        with self.assertRaisesRegex(ValueError,'duplicate JSON key'):r.read(p)
    def test_real_cli_roundtrip(self):
        manifest=self.root/'draft.json';r.exclusive(manifest,self.doc)
        cmd=[sys.executable,str(Path(r.__file__).resolve()),str(manifest),str(self.root)]
        paths=[]
        for i,geom in enumerate((self.geom,self.empty)):
            local=self.root/f'geometry-{i}.json';r.exclusive(local,geom)
            pair=[]
            for reviewer in ('reviewer-a','reviewer-b'):
                target=self.root/f'{i}-{reviewer}.json'
                proc=subprocess.run(cmd+['record',self.ids[i],reviewer,str(local),str(target)],capture_output=True,text=True)
                self.assertEqual(proc.returncode,0,proc.stderr);pair.append(str(target))
            paths.extend(['--pair',*pair])
        out=self.root/'manifest-reviewed.json';receipt=self.root/'receipt.json'
        args=cmd+['merge',*paths,'--adjudicator','caller-c',str(out),str(receipt)]
        result=subprocess.run(args,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertFalse(out.exists());self.assertFalse(receipt.exists())
        result=subprocess.run(args+['--confirm-independent-review-and-adjudication'],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        d,h=r.read(out);proof,_=r.read(receipt)
        self.assertEqual(h,proof['reviewed_manifest_sha256'])
        self.assertEqual([q['rights'] for q in d['sources']],[q['rights'] for q in self.doc['sources']])
    def test_template_cannot_be_mistaken_for_empty(self):
        t=r.template(self.doc,self.root,self.ids[0]);self.assertFalse(t['verified_empty_actor_region']);self.assertEqual(t['review_region'],[0,0,96,64])
        with self.assertRaises(ValueError):self.save('reviewer A',t)
    def test_no_overwrite(self):
        p=self.save('reviewer A',self.geom)
        with self.assertRaises(FileExistsError):r.exclusive(p,{})
    def test_complete_manifest_required(self):
        a,b=self.pairs()
        with self.assertRaisesRegex(ValueError,'every intake row'):r.merge(self.doc,self.sha,self.root,[a],'adjudicator')
        with self.assertRaisesRegex(ValueError,'duplicate review pair'):r.merge(self.doc,self.sha,self.root,[a,a,b],'adjudicator')
    def test_receipt_tampered_source_hash_refused(self):
        a,b=self.pairs()[0];record,_=r.read(a);record['source_sha256']='0'*64;a.write_bytes(r.encoded(record))
        with self.assertRaisesRegex(ValueError,'source binding'):r.pair(self.doc,self.sha,self.root,a,b,'adjudicator')
if __name__=='__main__':unittest.main()
