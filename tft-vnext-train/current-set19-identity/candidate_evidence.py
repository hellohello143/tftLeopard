"""Offline patch-aware evidence-assisted identity shortlist.
Never infer a unique identity from visual or trait compatibility alone.
No live game ingestion/gameplay guidance. All accepted direct names require
explicit verified source-visible label, exact patch, and crop association.
"""
import argparse,json,math,re,unicodedata,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def normalize(x): 
    return ' '.join(unicodedata.normalize('NFKC',str(x)).replace('’',"'").casefold().split())
class Catalog:
    def __init__(self,root=ROOT):
        self.catalog=json.loads((root/'3D-REFERENCE-CATALOG.json').read_text());self.units={r['canonical_id']:r for r in self.catalog['rows']}
        self.aliases=json.loads((root/'PATCH-LANGUAGE-ALIASES.json').read_text())['rows']
        self.traits={r['trait_key']:r for r in json.loads((root/'TRAIT-CATALOG.json').read_text())['rows']}
        assert len(self.units)==94
    def lookup_name(self,printed):
        if not printed:return set()
        q=normalize(printed);return {cid for cid,aliases in self.aliases.items() if any(normalize(x)==q for x in aliases.values())}
    def trait_members(self,key):
        return set(self.traits.get(key,{}).get('canonically_associated_ids',[]))
    def rank(self,evidence,limit=10):
        """Observations must be verified by caller; this does not validate pixels.
        Allowed evidence flags deliberately default false. Raw visual candidates
        are retained even if they contradict static membership."""
        def evidence_id(obj,key):return isinstance(obj.get(key),str) and bool(obj[key].strip())
        patch_ok=evidence.get('patch')=='19.2' and evidence.get('patch_verified') is True and evidence_id(evidence,'patch_evidence_id')
        raw=[]
        for r in (evidence.get('visual_candidates') or []):
            if not isinstance(r,dict) or not isinstance(r.get('canonical_id'),str):continue
            s=r.get('similarity')
            if s is not None and (not isinstance(s,(float,int)) or not math.isfinite(s)):continue
            raw.append({'canonical_id':r['canonical_id'],'similarity':s})
        raw=raw[:100];valid_visual=list(dict.fromkeys(r['canonical_id'] for r in raw if r['canonical_id'] in self.units))
        # Rank-derived utility is not a probability and never a confidence for promotion.
        score={cid:1/(i+1) for i,cid in enumerate(valid_visual)};context_score=collections.defaultdict(float);why=collections.defaultdict(list);notes=[]
        for i,cid in enumerate(valid_visual):why[cid].append('visual_rank_'+str(i+1))
        out={'patch_reference':'19.2','patch_verified':patch_ok,'canonical_id':None,'identity_status':'unknown','raw_visual_candidates':raw,'candidate_shortlist':[],'observed_names':[],'notes':notes,'trusted_visual_identity':False}
        def add(cid,delta,reason):
            score[cid]=score.get(cid,0)+delta;context_score[cid]+=delta;why[cid].append(reason)
        if not patch_ok:
            notes.append('patch_not_verified; static trait/variant/name constraints disabled')
        else:
            panel=evidence.get('unit_panel') or {}; panel=panel if isinstance(panel,dict) else {}
            direct=set();tracked=set()
            if panel.get('visible') is True and panel.get('association_verified') is True and panel.get('printed_name_verified') is True and evidence_id(panel,'name_evidence_id') and evidence_id(panel,'association_evidence_id'):
                name=panel.get('printed_name');out['observed_names'].append({'source':'associated_unit_panel','printed_name':name,'verified':True,'evidence_id':panel['name_evidence_id']});direct=self.lookup_name(name)
                if not direct:notes.append('direct_name_unmapped')
                for cid in direct:add(cid,2.0,'source_visible_unit_panel_name')
            else:
                if panel.get('printed_name'):notes.append('unit_panel_name_unverified_or_unassociated')
            track=evidence.get('shop_bench_trace') or {};track=track if isinstance(track,dict) else {}
            if track.get('printed_name_verified') is True and track.get('event_continuity_verified') is True and track.get('body_association_verified') is True and evidence_id(track,'trace_evidence_id'):
                name=track.get('printed_name');out['observed_names'].append({'source':'verified_shop_bench_name_trace','printed_name':name,'verified':True,'evidence_id':track['trace_evidence_id']});tracked=self.lookup_name(name)
                for cid in tracked:add(cid,.27,'verified_source_visible_shop_bench_trace_candidate')
                notes.append('shop_bench_trace_is_corroboration_not_direct_body_identity')
            elif track.get('printed_name'):notes.append('trace_unverified_or_unassociated')
            # An exact, directly printed, associated unique name is an identity OBSERVATION,
            # not a machine visual classification; conflict and ambiguity remain null.
            if len(direct)==1 and (not tracked or bool(direct&tracked)):
                out['canonical_id']=next(iter(direct));out['identity_status']='source_visible_unique_name_observation'
            elif len(direct)>1:out['identity_status']='observed_name_variant_ambiguous';notes.append('variant_ambiguity_never_resolved_by_static_traits')
            elif direct and tracked and not (direct&tracked):out['identity_status']='conflicting_visible_identity_evidence'
            # Direct unit-panel traits can extend candidates if recognized and associated,
            # but mismatches never eliminate a unit (emblems/dynamic states).
            ut=panel.get('observed_traits') or []
            if panel.get('visible') is True and panel.get('association_verified') is True and evidence_id(panel,'association_evidence_id'):
                seen_traits=set()
                for t in ut:
                    if not isinstance(t,dict):continue
                    key=t.get('trait_key')
                    if t.get('verified') is not True or key not in self.traits or key in seen_traits or not evidence_id(t,'source_evidence_id'):continue
                    seen_traits.add(key)
                    if self.traits[key]['context_variable_or_progression']:
                        notes.append('variable_or_progression_trait_not_used:'+key);continue
                    for cid in self.trait_members(key):add(cid,.12,'visible_associated_trait:'+key)
            elif ut:notes.append('unassociated_unit_traits_ignored')
            team=evidence.get('team_trait_counts') or {};team=team if isinstance(team,dict) else {}
            # Team traits are not target unit traits. Only soft residual evidence when
            # exact distinct-unit counts and every other known unit are verified, with
            # no emblems/augments/dynamic influences. Caller must establish these facts.
            if team.get('visible') is True and team.get('count_basis_verified')=='unique_units' and team.get('other_units_complete_verified') is True and team.get('no_trait_modifiers_verified') is True and evidence_id(team,'team_context_evidence_id'):
                others=team.get('other_verified_canonical_ids') or []
                if not all(k in self.units for k in others):
                    notes.append('invalid_other_unit_id_ignored_team_residual')
                else:
                    counts=collections.defaultdict(set)
                    for obs in (team.get('observations') or []):
                        if not isinstance(obs,dict):continue
                        key=obs.get('trait_key');n=obs.get('exact_count')
                        if obs.get('verified') is not True or not evidence_id(obs,'source_evidence_id') or key not in self.traits or not isinstance(n,int) or isinstance(n,bool) or n<0:continue
                        counts[key].add(n)
                    for key,values in counts.items():
                        if len(values)!=1:
                            notes.append('conflicting_exact_counts_ignored:'+key);continue
                        if self.traits[key]['context_variable_or_progression']:continue
                        n=next(iter(values));k=sum(key in self.units[c]['traits'] for c in set(others));res=n-k
                        if res==1:
                            for cid in self.trait_members(key)-set(others):add(cid,.06,'compatible_team_residual:'+key)
                        elif res not in (0,1):notes.append('team_residual_inconsistent_or_extra:'+key)
            elif team.get('observations'):notes.append('incomplete_hidden_or_modified_team_counts_ignored')
        # Candidate non-admission is never treated as a negative identity label.
        ordered=sorted(score,key=lambda cid:(-score[cid],cid))
        out['candidate_shortlist']=[{'canonical_id':cid,'utility_not_probability':round(score[cid],4),'evidence_reasons':why[cid]}for cid in ordered[:limit]]
        context_order=sorted(context_score,key=lambda cid:(-context_score[cid],cid))
        out['evidence_only_shortlist']=[{'canonical_id':cid,'utility_not_probability':round(context_score[cid],4),'evidence_reasons':[q for q in why[cid] if not q.startswith('visual_rank_')]} for cid in context_order[:limit]]
        out['evidence_candidate_pool_size']=len(context_order)
        out['candidate_pool_size']=len(ordered);out['unknown_preserved']=out['canonical_id'] is None
        return out

def main():
    p=argparse.ArgumentParser();p.add_argument('observation_json',type=Path);args=p.parse_args()
    print(json.dumps(Catalog().rank(json.loads(args.observation_json.read_text())),indent=2))
if __name__=='__main__':main()
