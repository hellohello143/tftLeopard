"""Opt-in local source-scoped recipe index; no live mechanic or default query change."""
from collections import Counter
from pathlib import Path
from types import MappingProxyType
import hashlib,importlib.util,json,sys
BASE=Path(__file__).resolve().parent
AUDIT=BASE.parent/'recipe-graph-audit'
AUDIT_PINS={'audit.py':'f3e7500a70a45bc647e502a897efd3d00c61b55f1721174c9809dafb978dc762',
            'PUBLIC-FILES.json':'7d8b3d157efc6b27d530b1cec1ac3966306ad24c43073346c5561d2afc87d406',
            'LOCAL-AGGREGATE.json':'52bb8770bdfc0e4397982c6f5c5eccd99d102f71ea765f0e44d98ca6c2acfa11'}
SCOPE='external_static_recipe_candidate';SOURCE='cd:16.24'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pairs(items):
    out={}
    for k,v in items:need(k not in out,'duplicate JSON key');out[k]=v
    return out
def parse(s):return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def audit_module():
    for n,h in AUDIT_PINS.items():
        p=AUDIT/n;need(p.is_file() and not p.is_symlink() and sha(p)==h,'audited prerequisite pin mismatch')
    m=parse((AUDIT/'PUBLIC-FILES.json').read_text())
    for x in m['files']:
        p=AUDIT/x['path'];need(p.stat().st_size==x['bytes'] and sha(p)==x['sha256'],'audit payload changed')
    baseline=parse((AUDIT/'LOCAL-AGGREGATE.json').read_text())
    need(baseline['actual_query_comparison']['exhaustive_query_key_count']==1896 and baseline['actual_query_comparison']['outputs_mismatched']==0,'prior exact parity not established')
    spec=importlib.util.spec_from_file_location('pinned_recipe_graph_audit',AUDIT/'audit.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
class RecipeIndex:
    """Private resident index; callers must explicitly supply archive-only scope and locale."""
    def __init__(self,data,validator):
        defs,rows,mut=data
        audit,idx=validator.audit(*data)
        zero=('duplicate_output_keys','cross_namespace_ref_occurrences','dangling_ref_occurrences','invalid_recipe_shape_rows','mutator_listing_mismatches','definition_count_mutator_metadata_mismatches','missing_or_malformed_evidence_rows','mutators_with_cycle','multirow_query_keys','multioutput_query_keys','set19_listing_count')
        need(not audit['global_cycle'] and all(audit[k]==0 for k in zero),'unsafe/ambiguous archive graph; index not built')
        self.audit=MappingProxyType(dict(audit))
        self.mutators=frozenset(r['mutator'] for r in mut)
        self.definitions=frozenset(r['ref'] for r in defs)
        # immutable projection: no raw definition rows or cross-provider ID inference retained
        self.index=MappingProxyType({k:tuple((r['output_ref'],tuple(sorted(r['input_refs']))) for r in v) for k,v in idx.items()})
    @classmethod
    def build(cls):
        v=audit_module();return cls(v.load(),v)
    def query(self,q):
        base={'status':'unknown','scope':SCOPE,'source_id':SOURCE,'candidate_rows':[],
              'verified_live_recipe':False,'publisher_recipe_link':None,'exact_set19_proof':False}
        if type(q) is not dict:return base|{'reason':'invalid_query'}
        if set(q)!={'scope','provider','version','locale','mutator','component_refs'}:return base|{'reason':'invalid_query_fields'}
        if (q['scope'],q['provider'],q['version'],q['locale'])!=(SCOPE,'CommunityDragon','16.24','en_US'):
            return base|{'reason':'exact_archive_scope_unavailable'}
        m=q['mutator'];refs=q['component_refs']
        if type(m) is not str or not m.strip() or type(refs) is not list or len(refs)!=2 or any(type(r) is not str or not r.strip() for r in refs):
            return base|{'reason':'exact_two_component_refs_required'}
        if m not in self.mutators:return base|{'reason':'exact_archived_mutator_unavailable'}
        if any(not r.startswith(SOURCE+'/') for r in refs):return base|{'reason':'wrong_component_namespace'}
        if any(r not in self.definitions for r in refs):return base|{'reason':'exact_archived_component_ref_unavailable'}
        result=self.index.get((m,tuple(sorted(refs))),())
        if not result:return base|{'status':'no_archived_candidate','reason':'no_listed_compatible_recipe_in_archive'}
        # Index construction refuses multiple rows. Return a fresh limited record, not caller-mutable backing state.
        need(len(result)==1,'index invariant violation')
        out,components=result[0]
        return base|{'status':'archived_candidate_only','reason':'retained_source_listing_not_live_mechanics',
                 'candidate_rows':[{'output_ref':out,'component_refs':list(components),'mutator':m,'source_id':SOURCE}]}
def request(mutator,refs):
    return dict(scope=SCOPE,provider='CommunityDragon',version='16.24',locale='en_US',mutator=mutator,component_refs=list(refs))
if __name__=='__main__':
    # Keep one index in memory for a stream of typed private requests. No files or network written/read per query.
    idx=RecipeIndex.build()
    for line in sys.stdin:
        if not line.strip():continue
        try:answer=idx.query(parse(line))
        except (ValueError,TypeError,RecursionError):answer=dict(status='unknown',reason='invalid_json_request',candidate_rows=[],verified_live_recipe=False,publisher_recipe_link=None,exact_set19_proof=False)
        print(json.dumps(answer,ensure_ascii=False),flush=True)
