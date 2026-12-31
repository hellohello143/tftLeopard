import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image,ImageDraw
import region_audit as x
from intake import draft


def sh(v):return x.rr.sha(str(v).encode())


def geom(coverage='exhaustive_visible',empty=False):
    return dict(scene='gameplay',coverage=coverage,review_region=[10,10,90,90],verified_empty_actor_region=empty,
                bodies=[] if empty else [dict(bbox_xyxy_px=[20,20,40,40],kind='visible_actor',visibility='clear',zone_hint='field')],
                ignore_regions=[dict(bbox_xyxy_px=[65,20,85,40],reason='ambiguous_actor')])


def pred(box,score=.5):
    return dict(bbox_xyxy_px=box,score=score,**{'class':x.CLASS})


class Arithmetic(unittest.TestCase):
    def test_known_ref_and_exhaustive_fp_counts(self):
        g=geom();p=[pred([20,20,40,40]),pred([20,20,40,40]),pred([45,45,55,55]),pred([70,25,80,35]),
                    pred([0,0,9,9]),pred([5,25,15,35]),pred([60,20,65,40]),pred([10,45,20,55],.499)]
        o=x.score(g,p,[100,100],500)
        self.assertEqual(o['matched_known_references'],1)
        self.assertEqual(o['known_reference_match_fraction'],1.)
        self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],3)
        self.assertEqual(o['fp_duplicate_like_in_exhaustive_region'],1)
        self.assertEqual(o['fp_without_known_iou_link_in_exhaustive_region'],2)
        self.assertEqual(o['unmatched_proposals_unresolved_not_fp_or_tn'],3)
        self.assertEqual(o['predictions_below_predeclared_threshold'],1)
        self.assertEqual(o['unmatched_prediction_subgroups']['intersects_ignore_region']['proposals'],1)
        self.assertEqual(o['unmatched_prediction_subgroups']['crosses_review_border']['proposals'],1)

    def test_partial_review_never_supplies_negative(self):
        o=x.score(geom('partial_diagnostic'),[pred([20,20,40,40]),pred([20,20,40,40]),pred([45,45,55,55])],[100,100],500)
        self.assertEqual(o['matched_known_references'],1)
        self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],0)
        self.assertEqual(o['unmatched_prediction_subgroups']['partial_review_region']['duplicate_like'],1)
        self.assertEqual(o['unmatched_proposals_unresolved_not_fp_or_tn'],2)

    def test_reviewed_empty_roi_not_whole_image_negative(self):
        o=x.score(geom(empty=True),[pred([10,10,20,20]),pred([70,25,80,35]),pred([5,10,20,20]),pred([90,91,100,100])],[100,100],500)
        self.assertIsNone(o['known_reference_match_fraction'])
        self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],1)
        self.assertEqual(o['unmatched_proposals_unresolved_not_fp_or_tn'],3)
        self.assertTrue(o['empty_region_has_scored_false_proposal'])
        self.assertFalse(x.score(geom(empty=True),[pred([70,25,80,35])],[100,100],500)['empty_region_has_scored_false_proposal'])

    def test_match_boundary_priority_conservative(self):
        g=geom()
        # Reviewed box close to left border; a second proposal straddles the
        # border and is equally IoU compatible. Retain eligible match first.
        g['bodies'][0]['bbox_xyxy_px']=[10,20,30,40]
        o=x.score(g,[pred([0,20,30,40]),pred([10,20,30,40])],[100,100],500)
        self.assertEqual(o['matched_prediction_region_counts']['exhaustive_region'],1)
        self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],0)
        self.assertEqual(o['unmatched_prediction_subgroups']['crosses_review_border']['duplicate_like'],1)

    def test_max_cardinality_and_half_iou_threshold(self):
        g=geom();g['bodies'][0]['bbox_xyxy_px']=[20,20,40,40]
        g['bodies'].append(dict(g['bodies'][0],bbox_xyxy_px=[30,20,50,40]))
        # First proposal matches both at .5 or better; second only first.
        o=x.score(g,[pred([25,20,45,40]),pred([20,20,40,40])],[100,100],500)
        self.assertEqual(o['matched_known_references'],2)
        self.assertTrue(x.at_least_half([20,20,40,40],[20,20,30,40]))
        self.assertFalse(x.at_least_half([20,20,40,40],[20,20,29,40]))

    def test_all_three_by_three_graphs_priority_oracle(self):
        plans=[a for a in itertools.product(range(-1,3),repeat=3) if len([v for v in a if v>=0])==len(set(v for v in a if v>=0))]
        for mask in range(512):
            graph=[[j for j in range(3) if mask & (1<<(3*i+j))] for i in range(3)]
            valid=[a for a in plans if all(j<0 or j in graph[i] for i,j in enumerate(a))]
            for priority in itertools.product((False,True),repeat=3):
                best=max((sum(j>=0 for j in a),sum(j>=0 and priority[i] for i,j in enumerate(a))) for a in valid)
                matched,n=x.matching(graph,priority)
                self.assertEqual((n,sum(priority[i] for i in matched)),best)


class Exact(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.im=Image.new('RGB',(100,100),'navy');ImageDraw.Draw(self.im).rectangle((20,20,39,39),fill='red')
        self.file=self.root/'toy.png';self.im.save(self.file)
        self.doc=draft(self.root,['toy.png'],creator='fixture',recording='fixture',match='fixture',duplicate_family='fixture',partition='diagnostic_only')
        self.intake=self.root/'intake.json';x.rr.exclusive(self.intake,self.doc)
        self.dh=x.rr.sha(self.intake.read_bytes());self.left=self.root/'left';self.right=self.root/'right'
        self.model=sh('frozen fixture arm')
        self.kw=dict(intake=self.intake,source_root=self.root,left=self.left,right=self.right,adjudicator='third',model_manifest_sha256=self.model,threshold_milli=500,
                     rights_evidence_sha256=sh('generated rights fixture'),scope='generated_software_fixture')
        self.records(geom(),geom())

    def records(self,g,h):
        for p,name,z in [(self.left,'first',g),(self.right,'second',h)]:
            p.write_bytes(x.rr.encoded(x.rr.create_record(self.doc,self.dh,self.root,self.doc['sources'][0]['id'],name,z)))

    def seal_trace(self):
        seal=x.freeze(**self.kw);sf=self.root/'seal';sf.write_bytes(x.rr.encoded(seal));shash=x.rr.sha(sf.read_bytes())
        tf=self.root/'trace';d=dict(schema=x.TRACE,scope='raw_frozen_single_class_geometry_predictions',frozen_review_sha256=shash,
                                  source_sha256=seal['source_sha256'],native_rgb_sha256=seal['native_rgb_sha256'],frame_size=seal['frame_size'],
                                  model_manifest_sha256=self.model,predictions=[pred([20,20,40,40]),pred([50,50,60,60])])
        tf.write_bytes(x.rr.encoded(d));th=x.rr.sha(tf.read_bytes())
        return dict(intake=self.intake,source_root=self.root,left=self.left,right=self.right,seal_file=sf,seal_sha=shash,trace_file=tf,trace_sha=th)

    def test_exact_native_crop_and_seal_tamper(self):
        kw=self.seal_trace();o=x.audit(**kw)
        self.assertEqual(o['matched_known_references'],1);self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],1)
        self.assertEqual(o['roi_rgb_sha256'],x.rr.sha(self.im.crop([10,10,90,90]).tobytes()))
        self.assertFalse(o['whole_frame_precision_ap_or_tn_reported'])
        seal=json.loads(kw['seal_file'].read_bytes());seal['geometry']['ignore_regions'].append(dict(bbox_xyxy_px=[45,45,64,64],reason='overlay'))
        kw['seal_file'].write_bytes(x.rr.encoded(seal))
        with self.assertRaisesRegex(ValueError,'pinned artifact SHA'):x.audit(**kw)
        kw['seal_sha']=x.rr.sha(kw['seal_file'].read_bytes())
        with self.assertRaisesRegex(ValueError,'frozen review'):x.audit(**kw)

    def test_posthoc_rereview_does_not_match_seal(self):
        kw=self.seal_trace();g=geom();g['ignore_regions'].append(dict(bbox_xyxy_px=[45,45,64,64],reason='overlay'))
        self.records(g,g)
        with self.assertRaisesRegex(ValueError,'frozen review'):x.audit(**kw)

    def test_model_or_source_trace_change(self):
        kw=self.seal_trace();d=json.loads(kw['trace_file'].read_bytes())
        d['model_manifest_sha256']=sh('different arm');kw['trace_file'].write_bytes(x.rr.encoded(d));kw['trace_sha']=x.rr.sha(kw['trace_file'].read_bytes())
        with self.assertRaisesRegex(ValueError,'source/model'):x.audit(**kw)
        kw=self.seal_trace();self.file.write_bytes(self.file.read_bytes()+b'x')
        with self.assertRaises(ValueError):x.audit(**kw)

    def test_independent_mask_disagreement_alias_and_ambiguous_boxes(self):
        g=geom();h=geom();h['ignore_regions'][0]['bbox_xyxy_px']=[65,20,84,40]
        self.records(g,h)
        with self.assertRaisesRegex(ValueError,'ignore region'):x.freeze(**self.kw)
        self.records(g,g)
        with self.assertRaisesRegex(ValueError,'distinct reviewers'):x.freeze(**(self.kw|{'adjudicator':' first '}))
        g['bodies'].append(dict(g['bodies'][0],bbox_xyxy_px=[21,20,41,40]));self.records(g,g)
        with self.assertRaisesRegex(ValueError,'ambiguous'):x.freeze(**self.kw)

    def test_partial_and_empty_real_receipt_modes(self):
        self.records(geom('partial_diagnostic'),geom('partial_diagnostic'));o=x.audit(**self.seal_trace())
        self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],0)
        self.records(geom(empty=True),geom(empty=True));o=x.audit(**self.seal_trace())
        self.assertEqual(o['unmatched_proposals_in_reviewed_exhaustive_region_fp'],2)
        self.assertIsNone(o['known_reference_match_fraction'])

if __name__=='__main__':unittest.main()
