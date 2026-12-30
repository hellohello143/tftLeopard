import copy, hashlib,json,unittest
from collections import Counter
from item_events import *
class ItemTests(unittest.TestCase):
    def test_hashes_and_rows(self):
        for tab in json.loads((P/'items_manifest.json').read_text())['tables']:
            b=(P/tab['file']).read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),tab['sha256']);self.assertEqual(len(b.splitlines()),tab['rows'])
    def test_keys_and_coverage(self):
        rr=load_rows('riot_items.jsonl');c=load_rows('community_item_definitions.jsonl')
        self.assertEqual(Counter(i['source_id'] for i in rr),{'dd:16.24.1':170,'dd:14.24.1':340})
        self.assertEqual(len({r['ref'] for r in rr+c}),len(rr+c));s={(r['source_id'],r['mutator']) for r in load_rows('mutator_index.jsonl')}
        self.assertNotIn(('cd:16.24','TFTSet19'),s)
        for v in c:self.assertTrue(v['source_mutators'] and all((v['source_id'],m) in s for m in v['source_mutators']))
    def test_recipe_integrity(self):
        defs={r['ref']:set(r['source_mutators']) for r in load_rows('community_item_definitions.jsonl')}
        for r in load_rows('item_recipes.jsonl'):
            self.assertEqual(len(r['input_refs']),2)
            self.assertEqual(set(r['compatible_listing_mutators']),set.intersection(*(defs[k] for k in r['input_refs']+[r['output_ref']])))
        sword='cd:14.24/TFT_Item_BFSword';a=reverse_recipes([sword,sword],'TFTSet13');self.assertIn('cd:14.24/TFT_Item_Deathblade',[r['output_ref'] for r in a]);self.assertFalse(reverse_recipes([sword],'TFTSet13'));self.assertFalse(reverse_recipes([sword,sword],'TFTSet19'))
    def test_namespace(self):
        self.assertTrue(find_items('Deathblade','dd:16.24.1'));self.assertFalse(find_items('DA_Deathblade','dd:14.24.1'))
        dd={r['ref']:r for r in load_rows('riot_items.jsonl')};cd={r['ref']:r for r in load_rows('community_item_definitions.jsonl')}
        for b in load_rows('provider_id_candidates.jsonl'):self.assertEqual(dd[b['left_ref']]['provider_item_id'],cd[b['right_ref']]['provider_item_id'])
    def test_temporal_quarantine(self):
        ev=load_rows('synthetic_item_events.jsonl');self.assertTrue(all(not check(e) for e in ev))
        self.assertEqual([r['event_id'] for r in as_of(ev,'demo-only','p0',2200)],['e1'])
        self.assertEqual([r['event_id'] for r in as_of(ev,'demo-only','p0',7000)],['e1','e2'])
        self.assertEqual(as_of(ev,'demo-only','p1',7000),[])
        leak=copy.deepcopy(ev[0]);leak['placement']=1;leak['outputs'][0]['future_sale_ms']=5000;v=as_of([leak],'demo-only','p0',1000)[0];self.assertNotIn('placement',v);self.assertNotIn('future_sale_ms',v['outputs'][0])
        bad=copy.deepcopy(ev[1]);bad['inputs'][0]['instance_id']=bad['inputs'][1]['instance_id'];self.assertTrue(check(bad))
        bad=copy.deepcopy(ev[1]);bad['available_ms']=1000;self.assertTrue(check(bad))
        bad=copy.deepcopy(ev[1]);bad['source_kind']='official_postgame';self.assertTrue(check(bad))
    def test_evidence_and_uncertainty(self):
        e=load_rows('synthetic_item_events.jsonl')[0]
        for k,v in [('confidence',float('nan')),('evidence',[]),('source_kind','inferred'),('dataset_tier','real_video_claim')]:
            bad=copy.deepcopy(e);bad[k]=v;self.assertTrue(check(bad))
    def test_ontology(self):
        obj=json.loads((P/'item_event_ontology.json').read_text());self.assertEqual(set(EVENTS),{x['id'] for x in obj['event_types']});self.assertEqual(32,len(EVENTS))
if __name__=='__main__':unittest.main()
