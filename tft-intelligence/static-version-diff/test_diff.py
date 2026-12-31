import unittest
from diff import *
class Tests(unittest.TestCase):
    def test_current_archive_runs(self):
        z=run();self.assertEqual(len(z['snapshots']),72);self.assertEqual(sum(r['rows'] for r in z['snapshots']),32566)
        old,new=z['adjacent_version_transitions'][-2:]
        self.assertEqual(old['kinds']['champion']['counts']['exact_id_pairs_unambiguous'],0)
        self.assertEqual(new['kinds']['champion']['counts']['fully_known_equal_pairs'],94)
        self.assertEqual(new['kinds']['item']['counts']['left_only_provider_ids'],1)
        self.assertEqual(new['kinds']['trait']['counts']['fully_known_equal_pairs'],50)
    def test_no_name_guess(self):
        a={'provider_id':'A','provider_key':'first','name':'Same'}
        b={'provider_id':'B','provider_key':'second','name':'Same'}
        d=diff([a],[b],'item')['counts']
        self.assertEqual((d['exact_id_pairs_unambiguous'],d['left_only_provider_ids'],d['right_only_provider_ids']),(0,1,1))
    def test_stable_id_changed_key_and_attributes(self):
        a={'provider_id':'A','provider_key':'first','name':'One','cost':2,'tier':2}
        b=a|{'provider_key':'second','cost':3}
        d=diff([a],[b],'champion')['counts']
        self.assertEqual(d['pairs_with_any_observed_field_difference'],1)
        self.assertEqual(d['field_comparisons']['provider_key'],{'different':1})
        self.assertEqual(d['field_comparisons']['cost'],{'different':1})
    def test_unknown_not_no_change(self):
        a={'provider_id':'A','provider_key':'A','name':None,'cost':1}
        b={'provider_id':'A','provider_key':'A','name':'One','cost':'1','tier':1}
        d=diff([a],[b],'champion')['counts']
        self.assertEqual(d['pairs_with_no_observed_difference_but_unknown_field'],1)
        self.assertEqual(d['field_comparisons']['name'],{'unknown_null__present':1})
        self.assertEqual(d['field_comparisons']['cost'],{'unknown_present__invalid_type':1})
        self.assertEqual(d['field_comparisons']['tier'],{'unknown_missing__present':1})
    def test_ambiguous_and_invalid_id(self):
        a={'provider_id':'A','provider_key':'A','name':'One'}
        d=diff([a,a],[a],'item')['counts'];self.assertEqual(d['ambiguous_id_keys'],1);self.assertEqual(d['exact_id_pairs_unambiguous'],0)
        d=diff([{'name':'unknown'}],[a],'item')['counts'];self.assertIsNone(d['right_only_provider_ids']);self.assertEqual(d['invalid_left_id_rows'],1)
    def test_missing_snapshot_versus_empty(self):
        self.assertIsNone(diff(None,[],'trait')['counts'])
        self.assertEqual(diff([],[],'trait')['counts']['left_only_provider_ids'],0)
if __name__=='__main__':unittest.main()
