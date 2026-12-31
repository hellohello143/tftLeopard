import copy
import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np

import stage_audit as x
from fixture_adapter import trace_generated_baseline
import localize
from intake import draft


def row(id,b,lab=None):return dict(id=id,box=b,identity_candidate=lab)
def disp(ps,ch,reason='keep',sup=None):return dict(parents=ps,child=ch,reason=reason,suppressor=sup)
def stage(name,rs,ds):return dict(stage=name,rows=rs,dispositions=ds)
def keep(r):return disp([r['id']],r['id'])
def carry(r):return copy.deepcopy(r)
def body(b):return dict(bbox_xyxy_px=b,kind='visible_actor',visibility='clear',zone_hint='field')
def geometry(boxes,coverage='partial_diagnostic'):
    return dict(scene='gameplay',coverage=coverage,review_region=[0,0,100,100],verified_empty_actor_region=False,bodies=[body(b) for b in boxes],ignore_regions=[])


def sample():
    # A broad box covers both neighboring references; a second true proposal
    # is lost by rank cap. Classifier retains one geometry and wrong label.
    a=row('a',[10,10,50,30]);b=row('b',[30,10,50,30]);c=row('c',[65,50,85,70]);d=row('d',[65,50,85,70])
    raw=stage('raw',[a,b,c,d],[])
    rank=stage('rank_cap',[a,c,d],[keep(a),disp(['b'],None,'drop_rank_cap'),keep(c),keep(d)])
    ca=a|{'identity_candidate':'Wrong'};cc=c|{'identity_candidate':None};cd=d|{'identity_candidate':'Other'}
    cls=stage('classification',[ca,cc,cd],[keep(a),keep(c),keep(d)])
    final=stage('nms_final',[ca,cc],[keep(ca),keep(cc),disp(['d'],None,'suppress_nms','c')])
    return [raw,rank,cls,final]


class Generated(unittest.TestCase):
    def test_rank_loss_duplicate_suppression_and_ambiguous_neighbors(self):
        g=geometry([[10,10,30,30],[30,10,50,30],[65,50,85,70]])
        r=x.score(g,sample(),[100,100],['A','B','C'])
        self.assertEqual(r['stages']['raw']['maximum_one_to_one_iou_matches'],3)
        self.assertEqual(r['stages']['rank_cap']['maximum_one_to_one_iou_matches'],2)
        self.assertEqual(r['stages']['rank_cap']['loose_any_candidate_iou_support_ceiling'],3)
        self.assertEqual(r['stages']['rank_cap']['guaranteed_matched_references_across_all_maximum_assignments'],1)
        self.assertEqual(r['first_stage_not_guaranteed_matched_in_maximum_assignment']['rank_cap'],2)
        self.assertEqual(r['first_stage_without_any_compatible_candidate']['never_absent'],3)
        self.assertEqual(r['reported_disposition_counts']['nms_final']['suppress_nms'],1)
        self.assertEqual(r['stages']['nms_final']['known_label_candidate_comparison']['known_label_candidate_unknown'],1)
        self.assertEqual(r['stages']['nms_final']['known_label_candidate_comparison']['known_label_geometry_not_mutually_unique'],2)
        self.assertIsNone(r['exhaustive_final_region_audit_if_native_integer_boxes'])

    def test_recovery_and_label_wrong_vs_unknown(self):
        g=geometry([[10,10,30,30],[60,60,80,80]])
        a=row('a',[0,0,5,5]);b=row('b',[60,60,80,80])
        raw=stage('raw',[a,b],[]);rank=stage('rank_cap',[a,b],[keep(a),keep(b)])
        aa=row('aa',[10,10,30,30],'wrong');cls=stage('classification',[aa,b],[disp(['a'],'aa','refine'),keep(b)])
        final=stage('nms_final',[aa,b],[keep(aa),keep(b)])
        o=x.score(g,[raw,rank,cls,final],[100,100],['a','b'])
        self.assertEqual(o['first_stage_without_any_compatible_candidate']['raw'],1)
        self.assertEqual(o['refs_with_later_loose_support_recovery'],1)
        z=o['stages']['nms_final']['known_label_candidate_comparison'];self.assertEqual(z['known_label_wrong_candidate'],1);self.assertEqual(z['known_label_candidate_unknown'],1)
        self.assertFalse(o['whole_frame_precision_or_ap_reported'])

    def test_merge_neighbor_lineage(self):
        a=row('a',[10,10,30,30]);b=row('b',[30,10,50,30]);m=row('m',[10,10,50,30])
        raw=stage('raw',[a,b],[]);rank=stage('rank_cap',[a,b],[keep(a),keep(b)]);cls=stage('classification',[a,b],[keep(a),keep(b)])
        final=stage('nms_final',[m],[disp(['a','b'],'m','merge')])
        o=x.score(geometry([a['box'],b['box']]),[raw,rank,cls,final],[100,100],[None,None])
        self.assertEqual(o['stages']['nms_final']['maximum_one_to_one_iou_matches'],1)
        self.assertEqual(o['stages']['nms_final']['loose_any_candidate_iou_support_ceiling'],2)
        self.assertEqual(o['reported_disposition_counts']['nms_final']['merge_parent_count'],2)

    def test_immutable_missing_or_suppressed_lineage_reject(self):
        for mutate in [lambda s:s[1]['dispositions'].pop(),lambda s:s[1]['rows'][0]['box'].__setitem__(0,11),
                       lambda s:s[3]['dispositions'][-1].__setitem__('suppressor','ghost'),
                       lambda s:s[2]['rows'][0].__setitem__('id','b')]:
            t=copy.deepcopy(sample())
            # copy.deepcopy maintains shared rows in sample; detach per stage before mutating.
            t=json.loads(json.dumps(t));mutate(t)
            with self.assertRaises(ValueError):x.validate_trace(t,[100,100])

    def test_all_small_alternating_path_guarantees(self):
        plans=[p for p in itertools.product(range(-1,3),repeat=3) if len([i for i in p if i>=0])==len(set(i for i in p if i>=0))]
        for mask in range(512):
            g=[[j for j in range(3) if mask&(1<<(3*i+j))] for i in range(3)]
            valid=[p for p in plans if all(j<0 or j in g[i] for i,j in enumerate(p))];m=max(sum(j>=0 for j in p) for p in valid)
            valid=[p for p in valid if sum(j>=0 for j in p)==m]
            a=x.assignment(g);self.assertEqual(len(a),m);self.assertEqual(x.guaranteed(g,a),{i for i in range(3) if all(p[i]>=0 for p in valid)})

    def test_exhaustive_region_is_explicit_separate_only(self):
        g=geometry([[10,10,30,30],[30,10,50,30],[65,50,85,70]],'exhaustive_visible')
        z=x.score(g,sample(),[100,100],[None]*3)['exhaustive_final_region_audit_if_native_integer_boxes']
        self.assertEqual(z['missed_known_references'],1)
        t=json.loads(json.dumps(sample()));t[0]['rows'][0]['box'][0]=10.0
        for i in range(1,4):t[i]['rows'][0]['box'][0]=10.0
        self.assertIsNone(x.score(g,t,[100,100],[None]*3)['exhaustive_final_region_audit_if_native_integer_boxes'])

    def test_actual_generated_baseline_stage_parity(self):
        a=Image.new('RGB',(100,100),'black');d=ImageDraw.Draw(a)
        d.rectangle((10,10,35,13),fill='lime');d.rectangle((60,19,65,21),fill='red')
        rgb=np.asarray(a);t=trace_generated_baseline(rgb,generated_fixture=True)
        self.assertGreaterEqual(len(t[0]['rows']),2)
        self.assertGreaterEqual(len(t[-1]['rows']),1)
        self.assertLess(len(t[-1]['rows']),len(t[0]['rows']))
        x.validate_trace(t,[100,100])
        self.assertEqual([r['box'] for r in t[-1]['rows']],[r['estimated_body_xyxy'] for r in localize.detect(rgb,None,0,baseline=True)])
        with self.assertRaises(ValueError):trace_generated_baseline(rgb,generated_fixture=False)


class ExactStages(unittest.TestCase):
    def test_source_region_plan_and_independent_name_crop_pins(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);im=Image.new('RGB',(100,100),'navy')
            draw=ImageDraw.Draw(im);draw.text((10,32),'A',fill='white');im.save(root/'fixture.png')
            doc=draft(root,['fixture.png'],creator='fixture',recording='fixture',match='fixture',duplicate_family='fixture',partition='diagnostic_only')
            intake=root/'intake';x.region.rr.exclusive(intake,doc);dh=x.region.rr.sha(intake.read_bytes())
            g=geometry([[10,10,30,30],[30,10,50,30],[65,50,85,70]])
            left=root/'a';right=root/'b';sid=doc['sources'][0]['id']
            for path,who in [(left,'first'),(right,'second')]:
                x.region.rr.exclusive(path,x.region.rr.create_record(doc,dh,root,sid,who,g))
            sha=x.region.rr.sha
            s=x.region.freeze(intake,root,left,right,'third',sha(b'fixture model'),500,sha(b'fixture rights'),'generated_software_fixture')
            sr=root/'region';sr.write_bytes(x.region.rr.encoded(s));rs=sha(sr.read_bytes());p=root/'plan'
            box=[10,32,30,45]
            pd=dict(schema=x.PLAN,scope='caller_attested_frozen_pre_prediction_stage_audit_only',region_freeze_sha256=rs,
                    identity_review_scope='independent_direct_visible_name_review_not_geometry_inference',
                    identity_reviews=[dict(reference_index=0,exact_candidate_key='A',visible_name_box=box,rgb_crop_sha256=sha(im.crop(box).tobytes()),separate_review_evidence_sha256=sha(b'fixture name'))])
            p.write_bytes(x.region.rr.encoded(pd));ph=sha(p.read_bytes());t=root/'trace'
            td=dict(schema=x.TRACE,scope='frozen_stage_snapshots_with_reported_dispositions',stage_plan_sha256=ph,region_freeze_sha256=rs,
                    source_sha256=s['source_sha256'],native_rgb_sha256=s['native_rgb_sha256'],frame_size=s['frame_size'],
                    model_manifest_sha256=s['model_manifest_sha256'],stages=sample())
            t.write_bytes(x.region.rr.encoded(td));th=sha(t.read_bytes())
            args=dict(intake=intake,source_root=root,left=left,right=right,region_seal=sr,region_seal_sha=rs,plan=p,plan_sha=ph,trace=t,trace_sha=th)
            o=x.audit(**args);self.assertEqual(o['stages']['raw']['known_label_candidate_comparison']['gold_identity_unknown'],2)
            self.assertFalse(o['identity_labels_or_training_admitted'])
            pd['identity_reviews'][0]['rgb_crop_sha256']='0'*64;p.write_bytes(x.region.rr.encoded(pd));args['plan_sha']=sha(p.read_bytes())
            with self.assertRaisesRegex(ValueError,'identity evidence'):x.audit(**args)
            pd['identity_reviews'][0]['rgb_crop_sha256']=sha(im.crop(box).tobytes());p.write_bytes(x.region.rr.encoded(pd));args['plan_sha']=sha(p.read_bytes())
            td['model_manifest_sha256']='0'*64;t.write_bytes(x.region.rr.encoded(td));args['trace_sha']=sha(t.read_bytes())
            with self.assertRaisesRegex(ValueError,'trace/source/model'):x.audit(**args)


if __name__=='__main__':unittest.main()
