import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from paired_eval import *

F='economy.gold';OTHER='lobby.level'

def sh(v):return digest(str(v).encode())

def row(i,g=None,**k):
    g=str(i if g is None else g)
    return dict(source_sha256=sh(('source',i)),decoded_rgb_sha256=sh(('rgb',i)),asset_sha256=sh(('asset',i)),source_family='source'+str(i),
                creator_group='creator'+g,capture_session='session'+str(i),match_group='match'+str(i),duplicate_family='unique'+str(i))|k

def setup(rs,fields=(F,)):
    p=dict(schema=PLAN,scope='retrospective_paired_diagnostic_only',origin='synthetic_fixture',ancestry_review_sha256=sh('ancestry'),
           gold_sha256=sh('gold'),baseline_model_manifest_sha256=sh('prior'),candidate_model_manifest_sha256=sh('after'),
           fields=list(fields),frames=rs,extra_component_links=[])
    ph=sh('plan')
    g=dict(schema=GOLD,scope='independent_complete_scalar_adjudication',plan_sha256=ph,rows=[])
    a=dict(schema=TRACE,scope='frozen_complete_scalar_predictions',plan_sha256=ph,model_manifest_sha256=p['baseline_model_manifest_sha256'],rows=[])
    z=dict(schema=TRACE,scope='frozen_complete_scalar_predictions',plan_sha256=ph,model_manifest_sha256=p['candidate_model_manifest_sha256'],rows=[])
    for r in rs:
        for f in fields:
            k=dict(source_sha256=r['source_sha256'],field=f)
            g['rows'].append(k|dict(status='readable',value='5'))
            a['rows'].append(k|dict(value=None));z['rows'].append(k|dict(value='5'))
    return p,g,a,z,ph

class Test(unittest.TestCase):
    def test_dominant_component_and_loo(self):
        # Nine samples from one creator favor new model, two independent creators worsen.
        q=setup([row(i,'large' if i<9 else i) for i in range(11)])
        for i in (9,10):
            q[2]['rows'][i]['value']='5';q[3]['rows'][i]['value']=None
        m=compare(*q);r=m['overall']['metrics']['exact_accuracy_readable']
        self.assertEqual(m['components'],3);self.assertAlmostEqual(m['largest_component_share'],9/11)
        self.assertAlmostEqual(r['pooled']['delta_candidate_minus_baseline'],7/11)
        self.assertAlmostEqual(r['component_equal_on_common_defined_groups']['delta_candidate_minus_baseline'],-1/3)
        self.assertEqual(r['pooled']['leave_one_component_out_delta']['minimum'],-1)
        self.assertAlmostEqual(r['pooled']['leave_one_component_out_delta']['maximum'],.8)
        self.assertEqual(r['paired_bootstrap']['resamples'],0)

    def test_transitive_dependency_namespaces_and_manual_edge(self):
        rs=[row(0),row(1),row(2),row(3),row(4)]
        rs[1]['creator_group']=rs[0]['creator_group'];rs[2]['capture_session']=rs[1]['capture_session'];rs[3]['duplicate_family']=rs[2]['duplicate_family']
        # Matching token text in another namespace must not join.
        rs[4]['match_group']=rs[0]['capture_session']
        q=setup(rs)
        self.assertEqual(compare(*q)['components'],2)
        q[0]['extra_component_links']=[[rs[3]['source_sha256'],rs[4]['source_sha256']]]
        self.assertEqual(compare(*q)['components'],1)

    def test_missing_pair_duplicate_pair_reject(self):
        q=setup([row(0),row(1)])
        q[2]['rows'].pop()
        with self.assertRaisesRegex(ValueError,'paired opportunities'):compare(*q)
        q=setup([row(0),row(1)])
        q[3]['rows'][1]=q[3]['rows'][0]
        with self.assertRaisesRegex(ValueError,'duplicate or unexpected'):compare(*q)

    def test_repeated_source_and_decoded_pixels_rejected(self):
        for f in ('source_sha256','decoded_rgb_sha256'):
            r,s=row(0),row(1);s[f]=r[f]
            with self.assertRaisesRegex(ValueError,'duplicate exact'):compare(*setup([r,s]))

    def test_visibility_and_abstention_exact_metrics(self):
        q=setup([row(i) for i in range(5)],(F,OTHER))
        # For F: exact, wrong, abstain, hidden emitted, unknown withheld.
        g,a,z=q[1:4]
        for k,qv in zip((0,2,4,6,8),[('readable','05'),('readable','4'),('readable','5'),('hidden',None),('unknown',None)]):
            s,v=qv;g['rows'][k].update(status=s,value=v)
        for k,v in zip((0,2,4,6,8),['05','5',None,'x',None]):z['rows'][k]['value']=v
        m=compare(*q)['fields'][F]
        self.assertEqual(m['candidate_counts'],dict(readable=3,hidden=1,unknown=1,correct=1,wrong=1,abstain_readable=1,hidden_emitted=1,hidden_withheld=0,unknown_emitted=0,unknown_withheld=1))
        self.assertAlmostEqual(m['metrics']['exact_accuracy_readable']['pooled']['candidate'],1/3)
        self.assertEqual(m['metrics']['selective_risk_readable']['pooled']['candidate'],.5)
        self.assertIsNone(m['metrics']['selective_risk_readable']['pooled']['delta_candidate_minus_baseline'])
        self.assertEqual(m['metrics']['hidden_claim_rate']['pooled']['delta_candidate_minus_baseline'],1)
        self.assertEqual(m['metrics']['unknown_claim_rate_not_error']['pooled']['delta_candidate_minus_baseline'],0)

    def test_group_paired_bootstrap_oracle_equal_effect(self):
        # All 10 dependence components improve by exactly 1. Bootstrap must
        # preserve the paired difference on ANY group draw in both summaries.
        q=setup([row(i) for i in range(13)])
        m=compare(*q)
        b=m['overall']['metrics']['exact_accuracy_readable']['paired_bootstrap']
        self.assertEqual(b['pooled_delta_percentiles'],[1,1]);self.assertEqual(b['component_equal_delta_percentiles'],[1,1])
        self.assertEqual(b['pooled_defined_resamples'],SAMPLES)
        self.assertIsNone(m['overall']['metrics']['hidden_claim_rate']['paired_bootstrap']['pooled_delta_percentiles'])

    def test_bootstrap_exact_seeded_arithmetic_oracle(self):
        # Independently count improved vs worsened clusters in each resample,
        # with a dominant component whose frame-weight differs from component weight.
        sizes=[7,1,1,1,1,1,1,1,1,1]
        rs=[row(str(i)+'-'+str(j),i,source_family='source'+str(i)+'-'+str(j)) for i,n in enumerate(sizes) for j in range(n)]
        p,g,a,z,ph=setup(rs)
        for i,r in enumerate(rs):
            if r['creator_group'] not in ('creator0','creator1'):a['rows'][i]['value']='5';z['rows'][i]['value']=None
        m=compare(p,g,a,z,ph)['overall']['metrics']['exact_accuracy_readable']['paired_bootstrap']
        # Components sorted by min exact source hash; reproduce only sampling
        # ordering and calculate expected differences from independent weights.
        gr={}
        for r in rs:gr.setdefault(r['creator_group'],[]).append(r['source_sha256'])
        order=sorted(gr,key=lambda c:min(gr[c]))
        weights=[len(gr[c]) for c in order];sign=[1 if c in ('creator0','creator1') else -1 for c in order]
        rng=random.Random(SEED);pp=[];mm=[]
        for _ in range(SAMPLES):
            idx=[rng.randrange(len(order)) for _ in order]
            pp.append(sum(weights[i]*sign[i] for i in idx)/sum(weights[i] for i in idx));mm.append(sum(sign[i] for i in idx)/len(idx))
        def pct(arr):arr.sort();return [arr[49],arr[1949]]
        for x,y in zip(m['pooled_delta_percentiles'],pct(pp)):self.assertAlmostEqual(x,y)
        for x,y in zip(m['component_equal_delta_percentiles'],pct(mm)):self.assertAlmostEqual(x,y)

    def test_unknown_ancestry_and_model_mismatch(self):
        q=setup([row(0,creator_group='unknown')])
        with self.assertRaisesRegex(ValueError,'ancestry'):compare(*q)
        q=setup([row(0)])
        q[2]['model_manifest_sha256']=q[3]['model_manifest_sha256']
        with self.assertRaisesRegex(ValueError,'frozen arm'):compare(*q)

    def test_literal_unsafe_missing_hidden_value(self):
        q=setup([row(0)])
        q[1]['rows'][0]['status']='hidden'
        with self.assertRaisesRegex(ValueError,'gold visibility'):compare(*q)
        q=setup([row(0)])
        q[3]['rows'][0]['value']=5
        with self.assertRaisesRegex(ValueError,'exact literal'):compare(*q)

    def test_real_file_pinning_and_no_private_tokens_in_report(self):
        p,g,a,z,_=setup([row(0)])
        with tempfile.TemporaryDirectory() as d:
            paths={k:Path(d)/k for k in ('plan','gold','baseline','candidate')}
            def put(k,v):r=json.dumps(v,sort_keys=True).encode();paths[k].write_bytes(r);return digest(r)
            g['plan_sha256']=digest(json.dumps({k:v for k,v in p.items() if k!='gold_sha256'},sort_keys=True,separators=(',',':')).encode())
            p['gold_sha256']=put('gold',g)
            ph=put('plan',p);a['plan_sha256']=ph;z['plan_sha256']=ph
            ah=put('baseline',a);zh=put('candidate',z)
            args=dict(paths,plan_sha=ph,baseline_sha=ah,candidate_sha=zh)
            out=run(**args)
            self.assertNotIn('creator0',json.dumps(out));self.assertFalse(out['qualification_claimed'])
            paths['candidate'].write_bytes(paths['candidate'].read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'digest'):run(**args)

if __name__=='__main__':unittest.main()
