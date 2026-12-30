"""Deterministic synthetic contract checks, not gameplay accuracy benchmarks."""
import json,random,collections
from pathlib import Path
from candidate_evidence import Catalog,ROOT
def vis(*ids):return [{'canonical_id':x,'similarity':round(.9-i*.02,3)}for i,x in enumerate(ids)]
def main():
    c=Catalog();ids=sorted(c.units); rng=random.Random(192019);checks=collections.Counter();coverage=collections.Counter()
    def run(case,e,assert_fn):
        # Explicit synthetic provenance IDs; no actual source claims.
        e=dict(e)
        if e.get('patch_verified'):e['patch_evidence_id']='synthetic-patch'
        if 'unit_panel' in e:
            panel=dict(e['unit_panel']);panel['name_evidence_id']='synthetic-name';panel['association_evidence_id']='synthetic-association';panel['observed_traits']=[t|{'source_evidence_id':'synthetic-trait'} for t in panel.get('observed_traits',[])];e['unit_panel']=panel
        if 'shop_bench_trace' in e:e['shop_bench_trace']=e['shop_bench_trace']|{'trace_evidence_id':'synthetic-trace'}
        if 'team_trait_counts' in e:
            t=e['team_trait_counts'];e['team_trait_counts']=t|{'team_context_evidence_id':'synthetic-complete-context','observations':[o|{'source_evidence_id':'synthetic-count'}for o in t.get('observations',[])]}
        r=c.rank(e,limit=94);assert r['raw_visual_candidates']==e.get('visual_candidates',[])[:100]
        assert r['trusted_visual_identity'] is False
        assert_fn(r);checks[case]+=1;return r
    for i in range(150):
        target,*others=rng.sample(ids,6);raw=vis(*rng.sample([k for k in ids if k!=target],3));name=c.units[target]['name']
        # Exact synthetic visible unique-name association resolves only a direct observation.
        e={'patch':'19.2','patch_verified':True,'visual_candidates':raw,'unit_panel':{'visible':True,'association_verified':True,'printed_name_verified':True,'printed_name':name}}
        possible=c.lookup_name(name)
        run('verified_direct_panel_name',e,lambda r: (r['canonical_id']==next(iter(possible)) if len(possible)==1 else r['canonical_id'] is None) or (_ for _ in ()).throw(AssertionError()))
        p=e|{'patch_verified':False}
        run('patch_unknown_disables_static_resolution',p,lambda r: (r['canonical_id'] is None and r['candidate_pool_size']==len(raw)) or (_ for _ in ()).throw(AssertionError()))
        # Synthetic complete board distinct-unit counts; no assumption of actual game semantics.
        team=collections.Counter(t for k in [target]+others for t in c.units[k]['traits'])
        observations=[{'trait_key':t,'exact_count':n,'verified':True}for t,n in team.items()]
        e={'patch':'19.2','patch_verified':True,'visual_candidates':raw,'team_trait_counts':{'visible':True,'count_basis_verified':'unique_units','other_units_complete_verified':True,'no_trait_modifiers_verified':True,'other_verified_canonical_ids':others,'observations':observations}}
        r=run('synthetic_complete_board_soft_residual',e,lambda r:r['canonical_id'] is None or (_ for _ in ()).throw(AssertionError()))
        coverage['synthetic_target_in_candidate_pool']+=target in [x['canonical_id']for x in r['candidate_shortlist']]
        coverage['synthetic_target_combined_top3']+=target in [x['canonical_id']for x in r['candidate_shortlist'][:3]]
        coverage['synthetic_target_context_only_top3']+=target in [x['canonical_id']for x in r['evidence_only_shortlist'][:3]]
        coverage['synthetic_target_context_only_top10']+=target in [x['canonical_id']for x in r['evidence_only_shortlist'][:10]]
        for flag in ('other_units_complete_verified','no_trait_modifiers_verified'):
            changed=e|{'team_trait_counts':e['team_trait_counts']|{flag:False}}
            run('incomplete_or_modified_counts_ignored',changed,lambda r:(r['canonical_id'] is None and r['candidate_pool_size']==len(raw))or(_ for _ in ()).throw(AssertionError()))
        e={'patch':'19.2','patch_verified':True,'visual_candidates':raw,'shop_bench_trace':{'printed_name':name,'printed_name_verified':True,'event_continuity_verified':True,'body_association_verified':True}}
        run('source_trace_only_never_identity',e,lambda r:r['canonical_id'] is None or(_ for _ in ()).throw(AssertionError()))
        e={'patch':'19.2','patch_verified':True,'visual_candidates':raw,'unit_panel':{'visible':False,'association_verified':False,'printed_name':name,'printed_name_verified':True,'observed_traits':[{'trait_key':t,'verified':True}for t in c.units[target]['traits']]}}
        run('hidden_panel_ignored',e,lambda r:(r['canonical_id'] is None and r['candidate_pool_size']==len(raw))or(_ for _ in ()).throw(AssertionError()))
    # Explicit ambiguous Akali both forms, even named traits don't grant identity.
    e={'patch':'19.2','patch_verified':True,'visual_candidates':vis('DA_AkaliKDA19','DA_Akali_TrueDamage19'),'unit_panel':{'visible':True,'association_verified':True,'printed_name_verified':True,'printed_name':'Akali','observed_traits':[{'trait_key':'kda','verified':True}]}}
    run('duplicate_visible_name_variant_ambiguity',e,lambda r:(r['canonical_id'] is None and r['identity_status']=='observed_name_variant_ambiguous')or(_ for _ in ()).throw(AssertionError()))
    e={'patch':'19.2','patch_verified':True,'unit_panel':{'visible':True,'association_verified':True,'printed_name_verified':True,'printed_name':'Ahri'},'shop_bench_trace':{'printed_name':'Sett','printed_name_verified':True,'event_continuity_verified':True,'body_association_verified':True}}
    run('conflicting_visible_name_and_trace',e,lambda r:(r['canonical_id'] is None and r['identity_status']=='conflicting_visible_identity_evidence')or(_ for _ in ()).throw(AssertionError()))
    e={'patch':'19.2','patch_verified':True,'unit_panel':{'visible':True,'association_verified':True,'observed_traits':[{'trait_key':'collab','verified':True},{'trait_key':'sona_uniquetrait','verified':True}]}}
    run('variable_trait_ignored',e,lambda r:(r['canonical_id'] is None and r['candidate_pool_size']==0)or(_ for _ in ()).throw(AssertionError()))
    e={'patch':'19.2','patch_verified':True,'visual_candidates':[{'canonical_id':'OLD_SET_ID','similarity':.98}]}
    run('noncurrent_visual_id_preserved_but_not_promoted',e,lambda r:(r['canonical_id'] is None and r['candidate_pool_size']==0 and len(r['raw_visual_candidates'])==1)or(_ for _ in ()).throw(AssertionError()))
    e={'patch':'19.2','patch_verified':True,'visual_candidates':vis('DA_Sett19','DA_Sett19'),'unit_panel':{'visible':True,'association_verified':True,'observed_traits':[{'trait_key':'kda','verified':True},{'trait_key':'kda','verified':True}]}}
    run('duplicate_traits_do_not_amplify',e,lambda r: (r['canonical_id'] is None and all(x['utility_not_probability']==.12 for x in r['evidence_only_shortlist']))or(_ for _ in ()).throw(AssertionError()))
    e={'patch':'19.2','patch_verified':True,'team_trait_counts':{'visible':True,'count_basis_verified':'unique_units','other_units_complete_verified':True,'no_trait_modifiers_verified':True,'other_verified_canonical_ids':[],'observations':[{'trait_key':'kda','exact_count':1,'verified':True},{'trait_key':'kda','exact_count':2,'verified':True}]}}
    run('conflicting_exact_counts_ignored',e,lambda r:(r['canonical_id'] is None and not r['candidate_shortlist'])or(_ for _ in ()).throw(AssertionError()))
    raw_missing=c.rank({'patch':'19.2','patch_verified':True,'unit_panel':{'visible':True,'association_verified':True,'printed_name_verified':True,'printed_name':'Ahri'}});assert raw_missing['canonical_id'] is None;checks['verified_flags_without_provenance_fail_closed']+=1
    report={'scope':'Deterministic synthetic evidence-contract tests using factual static patch roster, NOT vision accuracy. Synthetic team counts constructed from known identities and do not verify actual in-client count semantics. Candidate reranking is advisory, not automatic identity.','total_assertion_cases':sum(checks.values()),'all_passed':True,'scenarios':dict(checks),'synthetic_team_scenarios':150,'synthetic_candidate_coverage_only':dict(coverage),'trait_catalog_rows':len(c.traits),'current_unit_ids':len(c.units),'trusted_visual_identity_assertions':0}
    (ROOT/'PUBLIC-EVIDENCE-CONTRACT-AGGREGATE.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
