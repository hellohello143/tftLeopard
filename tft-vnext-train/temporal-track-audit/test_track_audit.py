import copy
import hashlib
import itertools
import json
import shutil
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import track_audit as x
sys.path.insert(0,str(x.ROOT/'current-set19-identity'))
import test_panel_body_track as panel
sys.path.insert(0,str(x.ROOT/'temporal-body-intake'))
import test_body_intake_bridge as native


def sha(x):
    return hashlib.sha256(str(x).encode()).hexdigest()


def loc(i,pts=None,raster=None):
    f=f'f{i:08d}'
    return dict(frame_id=f,source_sha256=sha(i if raster is None else raster),file=f'frames/{f}.ppm',
                pts=i if pts is None else pts,time_base=[1,10],frame_size=[640,480])


def trace(l,steps):
    return {'locator':l,'rows':[{'body_id':k,'source_sha256':l['source_sha256'],'status':s,
                                 'track_id':t,'canonical_id':'toy' if s=='source_visible_name_observation' else None,
                                 'candidate_identity':'toy' if t is not None else None} for k,t,s in steps]}


DIRECT='source_visible_name_observation'
HYP='unconfirmed_track_hypothesis'
UNK='unknown'


def review(l,truth,start=False,incoming=None,**ctx):
    context=dict(segment='seg',owner='owner',view='own',camera='cam',stage='2-1',phase='planning',patch='fixture')|ctx
    return {'locator':l,'context':context,'incoming':incoming or ('start' if start else 'clear'),
            'interval_review_sha256':sha(['interval',l['frame_id']]),
            'rows':[{'body_id':k,'instance_id':v,'evidence_sha256':sha([l['frame_id'],k,'review'])} for k,v in truth]}


def run(tr,re):
    o=x.score([t['locator'] for t in tr],tr,re,Fraction(3,10)); return o


class Tests(unittest.TestCase):
    def test_actual_tracker_and_reanchor(self):
        t=panel.tr();ls=[];tr=[];gr=[]
        for i in range(4):
            f=panel.f(i);l=loc(i,raster=i)
            self.assertEqual(f['source_sha256'],l['source_sha256'])
            ls.append(l); tr.append(dict(locator=l,rows=t.step(f,[panel.b(f,'body'+str(i))],
                   [panel.a(f,'body'+str(i))] if i in (0,2) else [])))
            gr.append(review(l,[('body'+str(i),'same-instance')],start=i==0))
        r=run(tr,gr)
        self.assertEqual(r['counts']['retained_known_instance_links'],2)
        self.assertEqual(r['counts']['same_instance_track_key_changed'],1)
        self.assertEqual(r['sample_link_precision_given_known_review'],1.)
        self.assertAlmostEqual(r['sample_link_retention_given_known_adjacent_instances'],2/3)

    def test_wrong_link_despite_same_character_and_unknown_exclusion(self):
        l,m=loc(0),loc(1);tr=[trace(l,[('x','t',DIRECT),('y','u',DIRECT)]),trace(m,[('a','t',HYP),('b','u',HYP)])]
        gr=[review(l,[('x','copy-1'),('y',None)],True),review(m,[('a','copy-2'),('b','copy-1')])]
        r=run(tr,gr)
        self.assertEqual(r['counts']['known_different_instance_links'],1)
        self.assertEqual(r['counts']['unknown_gold_candidate_links_excluded'],1)
        self.assertEqual(r['sample_link_precision_given_known_review'],0.)
        self.assertEqual(r['sample_link_retention_given_known_adjacent_instances'],0.)

    def test_all_rejected_boundaries(self):
        a=loc(0)
        for kwargs,override in [({'incoming':'cut'},{}),({'incoming':'unknown'},{}),({'camera':'new'},{}),({'owner':'new'},{}),({'segment':'new'},{}),({'stage':'new'},{}),({'patch':'new'},{}),({'phase':'combat'},{}),({'view':'scout'},{}),({},dict(pts=10)),({},dict(raster=0))]:
            with self.subTest(kwargs=kwargs,override=override):
                m=loc(1,**override);tr=[trace(a,[('x','t',DIRECT)]),trace(m,[('y','t',HYP)])]
                r=run(tr,[review(a,[('x','same')],True),review(m,[('y','same')],**kwargs)])
                self.assertEqual(r['counts']['track_reuse_across_rejected_boundary'],1)
                self.assertIsNone(r['sample_link_precision_given_known_review'])
                self.assertIsNone(r['sample_link_retention_given_known_adjacent_instances'])

    def test_gap_reuse_anchor_unknown_and_suppression(self):
        ls=[loc(i) for i in range(4)]
        tr=[trace(ls[0],[('a','first',DIRECT)]),trace(ls[1],[('a',None,UNK)]),
            trace(ls[2],[('a','first',HYP)]),trace(ls[3],[('a','second',HYP)])]
        gr=[review(l,[('a','same')],i==0) for i,l in enumerate(ls)]
        r=run(tr,gr)['counts']
        self.assertEqual(r['track_reuse_after_missing_sample'],1)
        self.assertEqual(r['hypothesis_without_earlier_observed_anchor'],1)
        self.assertEqual(r['same_instance_link_abstained'],2)
        self.assertEqual(r['same_instance_track_key_changed'],1)

    def test_mismatched_locator_including_zero_bool(self):
        a=loc(0)
        tr=[trace(a,[('a','g',DIRECT)])];gr=[review(a,[('a','same')],True)]
        gr[0]['locator']=a|{'pts':False}
        with self.assertRaisesRegex(ValueError,'locator mismatch'):run(tr,gr)

    def test_duplicate_instance_or_track_rejected(self):
        a=loc(0);tr=[trace(a,[('x','t',DIRECT),('y','t',DIRECT)])];gr=[review(a,[('x','a'),('y','b')],True)]
        with self.assertRaisesRegex(ValueError,'same track'):run(tr,gr)
        tr[0]['rows'][1]['track_id']='other';gr[0]['rows'][1]['instance_id']='a'
        with self.assertRaisesRegex(ValueError,'duplicate known instance'):run(tr,gr)
        gr[0]['rows'].pop()
        with self.assertRaisesRegex(ValueError,'shared body universe'):run(tr,gr)

    def test_exhaustive_two_body_assignment_oracle(self):
        # Identity swap and abstention, independently enumerate all partial
        # candidate permutations over two prior tracks and two current bodies.
        a,m=loc(0),loc(1)
        for pair in itertools.product((None,'t0','t1'),repeat=2):
            if pair[0] is not None and pair[0]==pair[1]:continue
            for truths in [('gold0','gold1'),('gold1','gold0'),('gold0',None),(None,None)]:
                tr=[trace(a,[('x','t0',DIRECT),('y','t1',DIRECT)]),trace(m,[(str(i),t,HYP if t else UNK) for i,t in enumerate(pair)])]
                gr=[review(a,[('x','gold0'),('y','gold1')],True),review(m,[(str(i),t) for i,t in enumerate(truths)])]
                c=run(tr,gr)['counts']
                expected=[None if pair[i] is None or truths[i] is None else pair[i][-1]==truths[i][-1] for i in range(2)]
                self.assertEqual(c.get('known_correct_candidate_links',0),sum(v is True for v in expected))
                self.assertEqual(c.get('known_different_instance_links',0),sum(v is False for v in expected))
                self.assertEqual(c.get('unknown_gold_candidate_links_excluded',0),sum(t is not None and truths[i] is None for i,t in enumerate(pair)))
                self.assertEqual(c.get('known_same_instance_adjacent_opportunities',0),sum(t is not None for t in truths))


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'requires actual decoder')
class ExactExports(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.TestBodyBridge.setUpClass();cls.addClassCleanup(native.TestBodyBridge.tearDownClass)

    def test_native_and_shard_receipts_with_actual_raster_bytes(self):
        fixture=native.TestBodyBridge
        with tempfile.TemporaryDirectory(dir=fixture.root) as td:
            d=Path(td)
            for src in (fixture.native,fixture.batch):
                export=d/src.name;shutil.copytree(src,export)
                receipt=export/'receipt.json'; rh=x.b.digest(receipt.read_bytes())
                rows=json.loads(receipt.read_bytes())['frames']; ls=[x.b.fields(r,x.LOC) for r in rows]
                tr=[trace(l,[('x','t',DIRECT if i==0 else HYP)]) for i,l in enumerate(ls)]
                gr=[review(l,[('x','same')],i==0) for i,l in enumerate(ls)]
                tf=d/'trace';gf=d/'review'
                tdct=dict(schema=x.TRACE,scope='frozen_panel_tracker_outputs',source_export_sha256=rh,frames=tr)
                gdct=dict(schema=x.GOLD,scope='independent_blind_instance_review_shared_body_universe',source_export_sha256=rh,frames=gr)
                tf.write_text(json.dumps(tdct));gf.write_text(json.dumps(gdct))
                def call(**kw):return x.audit(receipt,rh,fixture.db,'fixture',tf,gf,**kw)
                r=call(include_fixtures=True)
                self.assertEqual(r['sampled_occurrences'],len(ls))
                self.assertEqual(r['dataset_class'],'synthetic_fixture')
                with self.assertRaises(ValueError):call()
                if len(ls)>1:
                    self.assertEqual(r['counts']['track_reuse_across_rejected_boundary'],1)
                    gdct['frames'].pop();gf.write_text(json.dumps(gdct))
                    with self.assertRaises(ValueError):call(include_fixtures=True)
                    gdct['frames'].append(gr[-1]);gf.write_text(json.dumps(gdct))
                p=export/ls[0]['file'];p.write_bytes(p.read_bytes()+b'x')
                with self.assertRaises(ValueError):call(include_fixtures=True)


if __name__=='__main__':unittest.main()
