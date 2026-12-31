import unittest
from relationships import *
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=load()
    def test_actual_corpus(self):
        a=audit(self.data)
        self.assertEqual(a['publisher']['champion_rows_with_direct_trait_fields'],0)
        b=a['external_champion'];self.assertEqual(b['exact_shared_ids'],94);self.assertEqual(b['source_trait_edge_occurrences'],192)
        self.assertEqual(b['literal_publisher_trait_id_edges'],0);self.assertEqual(b['derived_candidate_association_mismatches'],0)
        self.assertEqual(b['compared_typed_fields']['cost__cost'],{'equal':90,'different':4})
        self.assertEqual(b['compared_typed_fields']['tier__cost'],{'equal':94});self.assertEqual(b['compared_typed_fields']['cost__price'],{'equal':94})
        e=a['external_item'];self.assertEqual(e['exact_string_candidate_edges'],124);self.assertEqual(e['dangling_recipe_ref_occurrences'],0);self.assertEqual(e['set19_listing_count'],0)
    def test_typed_status(self):
        self.assertEqual(typed({},'traits',list)[0],'missing');self.assertEqual(typed({'traits':None},'traits',list)[0],'null')
        self.assertEqual(typed({'traits':'a'},'traits',list)[0],'invalid_type');self.assertEqual(typed({'traits':['a','a']},'traits',list)[0],'invalid_value')
    def test_collision_and_dangling(self):
        t={'DA_A19':{},'DA_A':{}}
        self.assertEqual(trait_candidates(t,{'traits':['a']})['ambiguous'],1)
        z=trait_candidates({'DA_A19':{}},{'traits':['a','b']});self.assertEqual(z['dangling'],1);self.assertIsNone(z['candidate_ids'])
    def test_no_publisher_promotion(self):
        c,t,e,tc,di,ci,edges,recipes,mut=self.data
        p=next(iter(c));z=query(self.data,'DataDragon','16.24.1','en_US','champion',p)
        self.assertEqual(z['status'],'unknown');self.assertIsNone(z['relationships']);self.assertEqual(z['external_candidate']['status'],'normalized_candidate_only')
        p=next(iter(di.values()))['provider_item_id'];z=query(self.data,'DataDragon','16.24.1','en_US','item',p)
        self.assertIsNone(z['relationships']);self.assertFalse(z['verified_live'])
    def test_scope_refusal(self):
        for scope,v,l in [('CommunityDragon','16.24.1','en_US'),('DataDragon','16.24.2','en_US'),('DataDragon','16.24.1','ko_KR')]:
            self.assertEqual(query(self.data,scope,v,l,'champion','A')['reason'],'exact_snapshot_unavailable')
    def test_ambiguous_namespace_and_json(self):
        with self.assertRaises(ValueError):index([{'id':'A'},{'id':'A'}],'id')
        with self.assertRaises(ValueError):index([{'id':None}],'id')
        with self.assertRaises(ValueError):parse('{"id":"a","id":"b"}')
if __name__=='__main__':unittest.main()
