import unittest
from audit import *
def defs(*keys):return [{'source_id':VERSION,'ref':VERSION+'/'+k,'source_mutators':['one']} for k in keys]
def row(out,a,b):return dict(source_id=VERSION,output_ref=VERSION+'/'+out,input_refs=[VERSION+'/'+a,VERSION+'/'+b],compatible_listing_mutators=['one'],evidence='fixture')
def mut(n):return [{'source_id':VERSION,'mutator':'one','n_unique_ids':n,'set_number':18}]
class Tests(unittest.TestCase):
    def test_actual_pinned_graph(self):
        a,i=audit(*load());self.assertEqual(a['recipe_rows'],199);self.assertEqual(a['exact_multiset_mutator_keys'],1896)
        self.assertEqual(a['maximum_dependency_edge_depth'],1);self.assertEqual(a['dangling_ref_occurrences'],0);self.assertFalse(a['global_cycle'])
        self.assertEqual(a['multioutput_query_keys'],0)
    def test_cycle_and_depth(self):
        self.assertEqual(cycles_depth({'a':{'b'},'b':{'c'}}),(False,2))
        self.assertEqual(cycles_depth({'a':{'b'},'b':{'a'}}),(True,None))
        a,i=audit(defs('a','b','c'),[row('a','b','c'),row('b','a','c')],mut(3))
        self.assertTrue(a['global_cycle']);self.assertEqual(a['mutators_with_cycle'],1)
    def test_multiset_and_multioutput(self):
        a,i=audit(defs('a','b','c'),[row('b','a','a'),row('c','a','a')],mut(3))
        self.assertEqual(a['identical_input_multiset_rows'],2);self.assertEqual(a['multioutput_query_keys'],1)
        self.assertEqual(len(i['one',(VERSION+'/a',VERSION+'/a')]),2)
    def test_dangling_and_bad_namespace(self):
        r=row('b','a','unknown');r['input_refs'][1]='dd:16.24.1/unknown'
        a,i=audit(defs('a','b'),[r],mut(2));self.assertEqual(a['dangling_ref_occurrences'],1);self.assertEqual(a['cross_namespace_ref_occurrences'],1);self.assertFalse(i)
    def test_mutator_metadata_and_evidence(self):
        r=row('b','a','a');r['evidence']=None;r['compatible_listing_mutators']=[]
        a,i=audit(defs('a','b'),[r],mut(3))
        self.assertEqual(a['definition_count_mutator_metadata_mismatches'],1);self.assertEqual(a['mutator_listing_mismatches'],1);self.assertEqual(a['missing_or_malformed_evidence_rows'],1)
    def test_duplicate_definition_refused(self):
        with self.assertRaises(ValueError):audit(defs('a','a'),[],mut(2))
        with self.assertRaises(ValueError):parse('{"x":1,"x":2}')
if __name__=='__main__':unittest.main()
