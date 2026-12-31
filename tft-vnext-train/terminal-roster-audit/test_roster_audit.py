import io
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
from roster_audit import CAPTURE, REVIEW, audit, compare, digest, maximum, resolve
from match_import import make_receipt


class Generated(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        self.paths = {k: self.d / k for k in ('payload', 'receipt', 'image', 'review', 'capture', 'capture_evidence')}
        im = Image.new('RGB', (120, 40))
        draw = ImageDraw.Draw(im)
        cards = []
        for i, (key, t, ns) in enumerate([('UnitA', None, []), ('UnitA', 2, ['A', 'A']), ('UnitB', 1, [])]):
            b = [40*i, 0, 40*i+40, 40]; draw.text((b[0]+1, 2), key, fill='white')
            draw.text((b[0]+1, 17), str(t or '') + ' '.join(ns), fill='white')
            cards.append(dict(box_xyxy=b, roi_rgb_sha256=digest(im.crop(b).tobytes()), character_id=key, tier=t, visible_item_names=ns))
        image = io.BytesIO(); im.save(image, format='PNG')
        png = image.getvalue(); ih = digest(png); self.paths['image'].write_bytes(png)
        self.patch = 'fixture.19.123'
        self.raw = dict(metadata=dict(data_version='2', match_id='PRIVATE-MATCH-ID', participants=['PRIVATE-PLAYER-ID','other']),
                        info=dict(game_version=self.patch, participants=[dict(puuid='other', units=[]), dict(puuid='PRIVATE-PLAYER-ID',units=[
                            dict(character_id='UnitA',tier=2,itemNames=['A','A','B']),
                            dict(character_id='UnitA',tier=1,itemNames=['A']),
                            dict(character_id='UnitB',tier=1,itemNames=[]),
                        ])]))
        self.rv = dict(schema=REVIEW,image_sha256=ih,game_version=self.patch,scope='manually_reviewed_terminal_result_cards',
                       namespace='reviewed_exact_match_v1_keys_no_aliasing',cards=cards)
        self.ev = {'capture/rows':[{'match':'PRIVATE-MATCH-ID','participant':'PRIVATE-PLAYER-ID','sha':ih,'patch':self.patch,'phase':'terminal_result_screen'}]}
        pts = {k:'/capture~1rows/0/'+v for k,v in dict(match='match',participant='participant',frame_sha256='sha',game_version='patch',phase='phase').items()}
        self.cap = dict(schema=CAPTURE,match_id_sha256=digest(b'PRIVATE-MATCH-ID'),puuid_sha256=digest(b'PRIVATE-PLAYER-ID'),
                        image_sha256=ih,evidence_sha256='',scope='same_completed_match_participant_terminal_result_screen',
                        source='independent_capture_session_record_not_roster_inference',image_local_analysis_rights='own',
                        game_version=self.patch,pointers=pts)
        self.sync()

    def put(self,k,obj):
        content = json.dumps(obj,sort_keys=True).encode()
        self.paths[k].write_bytes(content)
        return digest(content)

    def sync(self):
        h = self.put('payload',self.raw)
        self.put('receipt', make_receipt(h,'americas','own'))
        self.put('review',self.rv)
        self.cap['evidence_sha256'] = self.put('capture_evidence',self.ev)
        self.put('capture',self.cap)

    def run_audit(self):
        return audit(**self.paths)

    def test_global_compatibility_and_source_pointers(self):
        o = self.run_audit()
        self.assertEqual(o['maximum_pairs_supported_on_all_reviewed_fields'],3)
        self.assertEqual(o['minimum_reviewed_cards_without_a_distinct_compatible_row'],0)
        # Generic UnitA must leave the only dual-A holder for the second card.
        self.assertEqual([[z['terminal_unit_index'] for z in r['alternatives_in_maximum_possible_assignments']] for r in o['cards']], [[1],[0],[2]])
        self.assertEqual(o['evidence']['participants_units_pointer'],'/info/participants/1/units')
        self.assertFalse(o['timestamps_inferred']);self.assertFalse(o['identities_or_training_labels_emitted'])
        self.assertNotIn('PRIVATE-',json.dumps(o))

    def test_missing_is_not_empty_or_equivalent_to_numeric_ids(self):
        a = self.raw['info']['participants'][1]['units'][0];a.pop('itemNames');a['items']=[1,1]
        self.sync(); r=self.run_audit()
        self.assertEqual((r['maximum_pairs_supported_on_all_reviewed_fields'],r['maximum_pairs_not_contradicted_by_reported_fields']),(2,3))
        a['itemNames']=[]
        self.sync();self.assertEqual(self.run_audit()['minimum_reviewed_cards_without_a_distinct_compatible_row'],1)

    def test_ambiguous_duplicates_and_missing_unit_list(self):
        a = self.raw['info']['participants'][1];a['units'][1]=dict(a['units'][0])
        self.sync();self.assertEqual(len(self.run_audit()['cards'][0]['alternatives_in_maximum_possible_assignments']),2)
        a['units']=[];self.sync();self.assertEqual(self.run_audit()['minimum_reviewed_cards_without_a_distinct_compatible_row'],3)
        a['units']=None;self.sync()
        with self.assertRaises(ValueError): self.run_audit()

    def test_two_observed_cards_compete_for_one_row(self):
        self.raw['info']['participants'][1]['units']=self.raw['info']['participants'][1]['units'][:1]
        self.sync();r=self.run_audit()
        self.assertTrue(r['cards'][0]['may_remain_unassigned']);self.assertTrue(r['cards'][1]['may_remain_unassigned'])
        self.assertEqual(r['minimum_reviewed_cards_without_a_distinct_compatible_row'],2)

    def test_receipt_rejects_changed_source(self):
        self.paths['payload'].write_bytes(self.paths['payload'].read_bytes()+b' ')
        with self.assertRaises(ValueError):self.run_audit()

    def test_capture_file_and_subject_bindings(self):
        for k in ['match','participant','sha','patch','phase']:
            with self.subTest(k=k):
                r=self.ev['capture/rows'][0];old=r[k];r[k]='unrelated';self.sync()
                with self.assertRaises(ValueError): self.run_audit()
                r[k]=old
        self.cap['source']='roster_similarity';self.sync()
        with self.assertRaises(ValueError): self.run_audit()

    def test_cross_record_join_rejected(self):
        self.ev['another']={'match':'PRIVATE-MATCH-ID'}
        self.cap['pointers']['match']='/another/match';self.sync()
        with self.assertRaisesRegex(ValueError,'share one session record'):self.run_audit()

    def test_scope_and_image(self):
        self.rv['scope']='last_gameplay_frame';self.sync()
        with self.assertRaises(ValueError):self.run_audit()
        self.rv['scope']='manually_reviewed_terminal_result_cards'
        self.rv['cards'][1]['box_xyxy']=self.rv['cards'][0]['box_xyxy'];self.sync()
        with self.assertRaisesRegex(ValueError,'overlap'):self.run_audit()

    def test_wrong_crop_or_image(self):
        self.rv['cards'][0]['roi_rgb_sha256']='0'*64;self.sync()
        with self.assertRaisesRegex(ValueError,'card crop'):self.run_audit()
        self.paths['image'].write_bytes(b'other')
        with self.assertRaisesRegex(ValueError,'capture mismatch'):self.run_audit()

    def test_unknown_schema_is_never_considered(self):
        for v in ('1','3'):
            self.raw['metadata']['data_version']=v;self.sync()
            with self.assertRaises(ValueError):self.run_audit()

    def test_participant_ambiguity_and_placeholder_version(self):
        self.raw['metadata']['participants']=['other','other'];self.sync()
        with self.assertRaises(ValueError):self.run_audit()
        self.raw['metadata']['participants']=['other','PRIVATE-PLAYER-ID'];self.raw['info']['game_version']='unknown';self.sync()
        with self.assertRaises(ValueError):self.run_audit()

    def test_capture_pointers_are_local_exact(self):
        for ptr in ['../private','/capture~2rows','/capture~1rows/00','/capture~1rows/-','/capture~1rows/99','/bad']:
            with self.assertRaises(ValueError): resolve(self.ev,ptr)

    def test_malformed_item_no_strings_or_bool_tiers(self):
        a=self.raw['info']['participants'][1]['units'][0];a['itemNames']='A';self.sync()
        with self.assertRaises(ValueError):self.run_audit()
        a['itemNames']=[];a['tier']=True;self.sync()
        with self.assertRaises(ValueError):self.run_audit()


class Oracle(unittest.TestCase):
    def test_all_three_by_three_graphs_against_exhaustive_assignments(self):
        # Independent enumeration, including unmatched rows and nongreedy graphs.
        plans=[a for a in itertools.product(range(-1,3),repeat=3) if len([v for v in a if v>=0])==len(set(v for v in a if v>=0))]
        for mask in range(512):
            g=[[j for j in range(3) if mask & (1<<(3*i+j))] for i in range(3)]
            ok=[a for a in plans if all(j<0 or j in g[i] for i,j in enumerate(a))]
            best=max(sum(j>=0 for j in a) for a in ok); winners=[a for a in ok if sum(j>=0 for j in a)==best]
            self.assertEqual(maximum(g),best)
            for i in range(3):
                self.assertEqual(maximum(g,i)==best,any(a[i]<0 for a in winners))
                for j in g[i]:
                    self.assertEqual(1+maximum(g,i,j)==best,any(a[i]==j for a in winners))


if __name__ == '__main__':
    unittest.main()
