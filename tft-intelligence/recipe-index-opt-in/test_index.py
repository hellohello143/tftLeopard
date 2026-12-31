import json,subprocess,sys,unittest
from index import *
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.i=RecipeIndex.build();cls.m,cls.refs=next(iter(cls.i.index))
    def q(self,**kw):
        q=request(self.m,self.refs);q.update(kw);return self.i.query(q)
    def test_actual_index_coverage(self):
        self.assertEqual(len(self.i.index),1896);self.assertEqual(self.i.audit['global_cycle'],False)
        z=self.q();self.assertEqual(z['status'],'archived_candidate_only');self.assertFalse(z['verified_live_recipe']);self.assertIsNone(z['publisher_recipe_link'])
    def test_exact_scope_and_shape(self):
        for k,v in [('scope','live_game'),('provider','DataDragon'),('version','16.24.1'),('locale','ko_KR')]:
            self.assertEqual(self.q(**{k:v})['reason'],'exact_archive_scope_unavailable')
        self.assertEqual(self.q(component_refs=[self.refs[0]])['reason'],'exact_two_component_refs_required')
        self.assertEqual(self.q(extra=True)['reason'],'invalid_query_fields')
    def test_unknown_mutator_and_namespace(self):
        self.assertEqual(self.q(mutator='TFTSet19')['reason'],'exact_archived_mutator_unavailable')
        self.assertEqual(self.q(component_refs=['dd:16.24.1/invalid',self.refs[1]])['reason'],'wrong_component_namespace')
        self.assertEqual(self.q(component_refs=['cd:16.24/not_archived',self.refs[1]])['reason'],'exact_archived_component_ref_unavailable')
    def test_multiset_order_and_multiplicity(self):
        a,b=next((m,refs) for m,refs in self.i.index if refs[0]==refs[1])
        z=self.i.query(request(a,b));self.assertEqual(len(z['candidate_rows'][0]['component_refs']),2)
        self.assertEqual(z['candidate_rows'][0]['component_refs'][0],z['candidate_rows'][0]['component_refs'][1])
        self.assertEqual(self.i.query(request(self.m,reversed(self.refs))),self.i.query(request(self.m,self.refs)))
    def test_no_archive_candidate_and_copy(self):
        other=next(r for r in sorted(self.i.definitions) if (self.m,tuple(sorted((r,r)))) not in self.i.index)
        self.assertEqual(self.q(component_refs=[other,other])['status'],'no_archived_candidate')
        z=self.q();z['candidate_rows'][0]['component_refs'].clear()
        self.assertEqual(len(self.q()['candidate_rows'][0]['component_refs']),2)
    def test_two_request_private_process(self):
        a=request(self.m,self.refs);b=a|{'mutator':'TFTSet19'}
        proc=subprocess.run([sys.executable,'-B',str(BASE/'index.py')],input=json.dumps(a)+'\n'+json.dumps(b)+'\n',capture_output=True,text=True,timeout=15)
        self.assertEqual(proc.returncode,0,proc.stderr)
        z=[json.loads(s) for s in proc.stdout.splitlines()];self.assertEqual(len(z),2)
        self.assertEqual(z[0]['status'],'archived_candidate_only');self.assertEqual(z[1]['status'],'unknown')
    def test_invalid_json_duplicate_key(self):
        with self.assertRaises(ValueError):parse('{"scope":"x","scope":"y"}')
if __name__=='__main__':unittest.main()
