import ast
import copy
import hashlib
import inspect
import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
import prepare_fast as fast
import contract
import prepare as reference


def fixtures(root, n=12):
    assert n >= 6 and n % 6 == 0
    rows = []
    for i in range(n):
        p = root / f'generated-{i}.png'
        image = Image.fromarray(np.random.default_rng(i + 11023).integers(
            0, 256, (80,128,3), dtype=np.uint8))
        image.save(p)
        positive = (i // 3) % 2 == 0
        rows.append(dict(
            id=f'generated-{i}', file=p.name, sha256=reference.sha(p), frame_size=[128,80],
            partition=reference.PARTS[i % 3], creator_group=f'creator-{i}', match_group=f'match-{i}',
            video_group=f'video-{i}', duplicate_group=f'family-{i}',
            rights=dict(basis='generated_original', permission_reference='generated test fixture only',
                        training_allowed=True, redistribute_allowed=False),
            scene='gameplay' if positive else 'other', coverage='exhaustive_visible',
            review_region=[0,0,128,80],reviewers=['fixture-A','fixture-B'],review_status='adjudicated',
            verified_empty_actor_region=not positive, ignore_regions=[],
            bodies=[dict(bbox_xyxy_px=[10,10,20,20],kind='visible_actor',visibility='clear',
                         zone_hint='unknown',identity=None,owner=None,cell=None)] if positive else []))
    return dict(version=contract.VERSION, split_policy='creator_disjoint', sources=rows)


def ordinary_statements(fn, index_name):
    """Exclude only known index mechanics; leave all admission logic in the comparison."""
    class Strip(ast.NodeTransformer):
        def visit_Assign(self,node):
            if any(isinstance(x,ast.Name) and x.id==index_name for x in node.targets):
                return None
            return self.generic_visit(node)
        def visit_For(self,node):
            if isinstance(node.iter,ast.Name) and node.iter.id==index_name:
                return None
            return self.generic_visit(node)
        def visit_Expr(self,node):
            if any(isinstance(x,ast.Name) and x.id==index_name for x in ast.walk(node)):
                return None
            return self.generic_visit(node)
    a = ast.parse(inspect.getsource(fn))
    return ast.dump(Strip().visit(a),include_attributes=False)


class IndexTests(unittest.TestCase):
    def test_field_validations_match_reference(self):
        self.assertEqual(ordinary_statements(contract.validate,'previous'),
                         ordinary_statements(fast.validate,'index'))

    def test_all_at_most_three_bit_changes(self):
        base = 0xa1c93dff99ba7025
        idx = fast.NearIndex()
        idx.add(base,'train')
        for k in range(4):
            for diffs in itertools.combinations(range(64), k):
                h = base
                for bit in diffs:
                    h ^= 1 << bit
                self.assertTrue(idx.cross_match(h,'locked_test'))

    def test_four_differences_are_not_near(self):
        idx = fast.NearIndex(); idx.add(0,'train')
        for x in (0x1111, (1<<0)|(1<<16)|(1<<32)|(1<<48)):
            self.assertFalse(idx.cross_match(x,'locked_test'))

    def test_exact_same_partition_ignored_by_index(self):
        idx = fast.NearIndex(); idx.add(0,'train')
        self.assertFalse(idx.cross_match(0,'train'))
        self.assertTrue(idx.cross_match(0,'diagnostic_only'))

    def test_mixed_random_partitions_vs_brute_force(self):
        rng = random.Random(623)
        idx = fast.NearIndex(); prior = []
        for i in range(1500):
            part = rng.choice(('train','calibration','locked_test','diagnostic_only'))
            if prior and i % 3:
                h = rng.choice(prior)[0]
                for bit in rng.sample(range(64),rng.randrange(0,7)):
                    h ^= 1 << bit
            else:
                h = rng.getrandbits(64)
            expected = any(p!=part and (v^h).bit_count()<=3 for v,p in prior)
            self.assertEqual(idx.cross_match(h,part),expected)
            idx.add(h,part); prior.append((h,part))

    def test_collision_bucket_is_not_a_near_match(self):
        idx=fast.NearIndex()
        for i in range(500):
            idx.add((i<<16)|0xcafe,'train')
        self.assertFalse(idx.cross_match(0xffffffffff00cafe,'locked_test'))


class SealTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.doc=fixtures(self.root)
    def tearDown(self): self.tmp.cleanup()

    def compare(self,doc,name):
        manifest=self.root/(name+'.json');reference.dump(manifest,doc)
        outputs=[]; errors=[]
        for label,fn in [('old',reference.prepare),('new',fast.prepare)]:
            dest=self.root/(name+'-'+label)
            try: fn(manifest,self.root,dest)
            except ValueError as err:
                errors.append(str(err)); self.assertFalse(dest.exists())
            else:
                outputs.append({p.name:p.read_bytes() for p in dest.iterdir()})
        if errors:
            self.assertEqual(len(errors),2, name)
            self.assertEqual(errors[0], errors[1], name)
            return False
        self.assertEqual(len(outputs),2)
        self.assertEqual(outputs[0],outputs[1]);return True

    def test_byte_identical_splits_compatible_with_original_trainer(self):
        self.assertTrue(self.compare(self.doc,'positive'))
        dest=self.root/'positive-new';receipt=dest/'receipt.json'
        for part in fast.PARTS:
            _,co,_,_,_=reference.load_split(dest/(part+'.json'),receipt,self.root,part,reference.sha(receipt))
            self.assertEqual(len(co['images']),4)

    def test_once_per_source_vs_four_decodes(self):
        path=self.root/'manifest.json';reference.dump(path,self.doc)
        with patch.object(contract,'source_image',wraps=contract.source_image) as original:
            reference.prepare(path,self.root,self.root/'old')
            self.assertEqual(original.call_count,48)
        with patch.object(fast,'source_image',wraps=fast.source_image) as new:
            fast.prepare(path,self.root,self.root/'new')
            self.assertEqual(new.call_count,12)

    def test_rights_and_partition_regressions(self):
        mutators=[
            lambda r:r[0]['rights'].update(training_allowed=False),
            lambda r:r[1].update(match_group=r[0]['match_group']),
            lambda r:r[0].update(frame_size=[128,81]),
            lambda r:r[0].update(review_region=[0,0,120,80]),
            lambda r:r[0].update(ignore_regions=[dict(bbox_xyxy_px=[30,30,40,40],reason='overlay')]),
            lambda r:r[0].update(coverage='partial_diagnostic'),
            lambda r:r[1].update(reviewers=['a']),
            lambda r:r[1].update(id=r[0]['id']),
            lambda r:r[0]['rights'].update(basis='explicit_training_license'),
            lambda r:r[1].update(file=r[0]['file'],sha256=r[0]['sha256']),
            lambda r:r[1].update(sha256='0'*64),
            lambda r:r[0]['bodies'][0].update(identity='unsupported'),
        ]
        for i,mut in enumerate(mutators):
            with self.subTest(mutation=i):
                doc=copy.deepcopy(self.doc);mut(doc['sources'])
                self.assertFalse(self.compare(doc,str(i)))

    def test_near_duplicate_resave_diff_sha(self):
        a,b=self.doc['sources'][:2]
        with Image.open(self.root/a['file']) as im: im.save(self.root/b['file'],compress_level=0)
        b['sha256']=reference.sha(self.root/b['file']);self.assertNotEqual(a['sha256'],b['sha256'])
        self.assertFalse(self.compare(self.doc,'near'))

    def test_diagnostic_row_not_a_supervised_negative(self):
        a=self.doc['sources'][9];a.update(partition='diagnostic_only',coverage='partial_diagnostic',
            verified_empty_actor_region=False,review_region=[0,0,40,40]);a['rights']['training_allowed']=False
        self.assertTrue(self.compare(self.doc,'diagnostic'))

    def test_real_scope_rules(self):
        for row in self.doc['sources']:
            row['rights'].update(basis='owner_authorized_recording',authorization_review_status='explicitly_reviewed',
                authorization_reviewed_by='QA-fixture-not-actual-authorization',authorization_scope_note='generated test of schema only')
        self.assertTrue(self.compare(self.doc,'mock-real'))
        self.doc['sources'][2]['rights']['basis']='generated_original'
        self.assertFalse(self.compare(self.doc,'mixed'))

if __name__ == '__main__': unittest.main()
