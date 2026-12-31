import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from protocol import *
def h(t):return hashlib.sha256(str(t).encode()).hexdigest()
def fixture():
    p=dict(schema=SCHEMA,field='lobby.level',reference_metric='exact_canonical_field_value',source_scope='generated_fixture_only',frozen_before_fit=True,shadow_only=True,policy=dict(threshold_grid=[0,.5,.8,.95],probability_bin_edges=[0,.5,.8,1],max_observed_risk=0,min_accepts=2,min_accepting_creator_groups=2,max_accept_creator_fraction=.6,hidden_false_limit=0))
    p.update({k:h(k) for k in (*MODELS,'inventory_sha256','inventory_review_sha256','calibration_rows_sha256','locked_evaluation_rows_sha256')})
    inv=dict(schema=SCHEMA,source_scope=p['source_scope'],inventory_review_sha256=p['inventory_review_sha256'],independent_inventory_reviewed=True,sources=[])
    def record(role,i,g,vis,ref,val,mass):
        s=dict(split=role,source_sha256=h(role+str(i)),decoded_rgb_sha256=h('RGB'+role+str(i)),asset_sha256=h('asset'+role+str(i)),match_id='match'+role+str(i),creator_player_group=g,capture_session='session'+role+str(i),local_shadow_use_permitted=True,ancestry_reviewed=True,permission_receipt_sha256=h('permit'+role+str(i)),ancestry_receipt_sha256=h('ancestry'+role+str(i)));inv['sources'].append(s)
        return dict(source_sha256=s['source_sha256'],frozen_baseline_record_sha256=h('baseline'+role+str(i)),reference_visibility=vis,reference_value=ref,baseline_admitted=val is not None,candidate_value=val,ctc_exact_string_mass=mass,emitted_token_ids_sha256=h('token'+role+str(i)) if val is not None else None,marginal_target_token_ids_sha256=h('token'+role+str(i)) if val is not None else None,decoder_route='greedy_unconstrained' if val is not None else None,mass_kind='exact_ctc_transcript_marginal' if val is not None else None)
    def doc(role,items):
        out=dict(schema=SCHEMA,source_scope=p['source_scope'],split=role,field=p['field'],source_inventory_sha256=p['inventory_sha256'],independent_reference_reviewed=True,reference_review_sha256=h('reference'+role),rows=[record(role,i,*v) for i,v in enumerate(items)])
        out.update({k:p[k] for k in MODELS});return out
    cal=doc('calibration',[('g1','readable','5','5',.95),('g2','readable','5','5',.92),('g1','readable','5','6',.55),('g2','hidden',None,'3',.6),('g3','unknown',None,'5',.75),('g3','readable','5',None,None),('g3','readable','5','5',.83),('g1','readable','5','6',.4)])
    ev=doc('locked_evaluation',[('g4','readable','5','5',.85),('g5','readable','5','6',.91),('g6','hidden',None,'3',.97),('g6','unknown',None,'5',.99),('g5','readable','5','5',.3),('g4','readable','5',None,None)])
    return p,inv,cal,ev
class Tests(unittest.TestCase):
 def setUp(self):self.p,self.i,self.c,self.e=fixture();self.ps=h('plan')
 def fit(self):return fit(self.p,self.i,self.c,self.ps,self.p['calibration_rows_sha256'])
 def test_locked_calibration_arithmetic(self):
    l=self.fit();self.assertEqual(l['threshold'],.8)
    r=score(self.p,self.i,l,self.e,self.ps);m=r['evaluation_shadow']
    self.assertEqual(m['counts'],dict(readable_correct=1,readable_incorrect=1,readable_withheld=2,hidden_accepted=1,hidden_withheld=0,unknown_accepted=1,unknown_withheld=0));self.assertAlmostEqual(m['known_precision'],1/3);self.assertEqual(m['readable_correct_fraction'],.25)
    self.assertEqual(r['reliability_only']['frozen_map_brier'],.75);self.assertEqual(r['reliability_only']['frozen_map_ece'],.75)
    self.assertEqual(r['qualification_claim'],False);self.assertEqual(r['locked_threshold'],.8)
 def test_unknown_hidden_fail_closed_fit(self):
    l=self.fit();g={r['threshold']:r for r in l['calibration_grid']}
    self.assertFalse(g[.5]['eligible']);self.assertGreater(g[.5]['calibration_only_metrics']['counts']['hidden_accepted'],0);self.assertGreater(g[.5]['calibration_only_metrics']['counts']['unknown_accepted'],0)
 def test_zero_accepts(self):
    for r in self.c['rows']:
        r.update(baseline_admitted=False,candidate_value=None,ctc_exact_string_mass=None,emitted_token_ids_sha256=None,marginal_target_token_ids_sha256=None,decoder_route=None,mass_kind=None)
    l=self.fit();self.assertIsNone(l['threshold']);r=score(self.p,self.i,l,self.e,self.ps)
    self.assertEqual(r['evaluation_shadow']['all_accepted'],0);self.assertIsNone(r['evaluation_shadow']['known_precision']);self.assertEqual(r['evaluation_shadow']['counts']['readable_withheld'],4);self.assertIsNone(r['reliability_only']['frozen_map_brier'])
 def test_cross_split_leakage_every_tag(self):
    for k in LINKS:
        with self.subTest(k=k):
            d=copy.deepcopy(self.i);d['sources'][-1][k]=d['sources'][0][k]
            with self.assertRaises(ValueError):inventory_validate(self.p,d)
 def test_duplicate_same_split_rgb(self):
    self.i['sources'][2]['decoded_rgb_sha256']=self.i['sources'][0]['decoded_rgb_sha256']
    with self.assertRaises(ValueError):self.fit()
 def test_ancestry_asset_conflict(self):
    self.i['sources'][1]['asset_sha256']=self.i['sources'][0]['asset_sha256']
    with self.assertRaises(ValueError):self.fit()
 def test_missing_review(self):
    self.i['sources'][1]['ancestry_reviewed']=False
    with self.assertRaises(ValueError):self.fit()
 def test_missing_group(self):
    del self.i['sources'][1]['creator_player_group']
    with self.assertRaises(ValueError):self.fit()
 def test_unknown_group_rejected(self):
    self.i['sources'][1]['creator_player_group']='unknown'
    with self.assertRaises(ValueError):self.fit()
 def test_review_roster_binding(self):
    r={'schema':SCHEMA,'source_scope':self.p['source_scope'],'source_records_sha256':digest(self.i['sources']),'local_shadow_scope_authorized':True,'identity_ancestry_independently_reviewed':True,'split_leakage_and_prior_exposure_reviewed':True,'upstream_review_evidence_sha256':h('review'),'reviewer_id':'fixture'}
    r.update({k:self.p[k] for k in MODELS});review_validate(self.p,self.i,r);r['source_records_sha256']=h('wrong')
    with self.assertRaises(ValueError):review_validate(self.p,self.i,r)
 def test_no_cherry_pick(self):
    self.c['rows'].pop()
    with self.assertRaises(ValueError):self.fit()
 def test_wrong_binding_and_oov(self):
    for key,val in [('decoder_route','forced_grammar'),('mass_kind','token_mean'),('marginal_target_token_ids_sha256',h('wrong'))]:
        d=copy.deepcopy(self.c);d['rows'][0][key]=val
        with self.assertRaises(ValueError):rows_validate(self.p,self.i,d,'calibration')
 def test_abstention_never_upgraded(self):
    d=copy.deepcopy(self.c);d['rows'][5]['ctc_exact_string_mass']=.99
    with self.assertRaises(ValueError):rows_validate(self.p,self.i,d,'calibration')
 def test_eval_no_refit_and_lock_binding(self):
    l=self.fit()
    # Altered evaluation performance cannot change locked threshold
    self.e['rows'][0]['candidate_value']='6';self.assertEqual(score(self.p,self.i,l,self.e,self.ps)['locked_threshold'],.8)
    l['plan_sha256']=h('bad')
    with self.assertRaises(ValueError):score(self.p,self.i,l,self.e,self.ps)
 def test_missing_frozen_row_digest_and_model(self):
    d=copy.deepcopy(self.c);d['rows'][0]['frozen_baseline_record_sha256']='bad'
    with self.assertRaises(ValueError):rows_validate(self.p,self.i,d,'calibration')
    d=copy.deepcopy(self.c);d['model_lock_sha256']=h('other')
    with self.assertRaises(ValueError):rows_validate(self.p,self.i,d,'calibration')
 def test_byte_pinned_cli_generated(self):
    from fixture_demo import demo
    q=demo();self.assertTrue(q['fit_evaluation_file_absent']);self.assertTrue(q['tampered_eval_rejected']);self.assertEqual(q['calibration_selected_threshold'],.8)
 def test_strict_json_and_exclusive(self):
    for raw in ('{"x":1,"x":2}','{"x":NaN}'):
        with self.assertRaises(ValueError):strict_json(raw)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'lock.json';sha=write_exclusive(p,self.fit())
        self.assertEqual(read_pinned(p,sha)['threshold'],.8)
        with self.assertRaises(ValueError):read_pinned(p,h('wrong'))
        with self.assertRaises(FileExistsError):write_exclusive(p,self.fit())
if __name__=='__main__':unittest.main()
