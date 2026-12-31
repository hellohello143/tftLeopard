"""Audit exact external archived recipe graph and existing query, not live mechanics."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,importlib.util,json,statistics,sys,time
ROOT=Path(__file__).resolve().parents[2]/'tft-intelligence/workstreams/items'
VERSION='cd:16.24'
PINS={'items_manifest.json':'9c539091b8b5995c1737abe31a24e06ceca290ea58886e95459f002f4c7d31be','item_events.py':'74287d587a3bb83d9a35f5ea70cb0bf253ee7b3e81b255b4026516ecae08434c','community_item_definitions.jsonl':'e6a469f6a3aaba6ffb766e0d15e7ba8dc773a5478d9f355ed75c755fe86e1e90','item_recipes.jsonl':'3255274f17a2b4331f8227b853a5e2f77834c04982f365197f8a5217976f19cb','mutator_index.jsonl':'8e1908b5cc446826de9e446ab01c7228cf1d035ed26814ca356959988f1889fa'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pairs(items):
    x={}
    for k,v in items:need(k not in x,'duplicate JSON key');x[k]=v
    return x
def parse(b):return json.loads(b,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def load(root=ROOT):
    parsed={}
    for p,h in PINS.items():
        f=root/p;need(f.is_file() and not f.is_symlink(),'missing source file')
        b=f.read_bytes();need(hashlib.sha256(b).hexdigest()==h,'pinned source changed')
        if p.endswith('.jsonl'):parsed[p]=[parse(l) for l in b.splitlines()]
        elif p.endswith('.json'):parsed[p]=parse(b)
    m=parsed['items_manifest.json'];s=[r for r in m['sources'] if r['source_id']==VERSION]
    need(len(s)==1 and s[0]['locale']=='en_US' and s[0]['version_path']=='16.24' and s[0]['source_version_field'] is None,'external source scope mismatch')
    for n,r in parsed.items():
        if not n.endswith('.jsonl'):continue
        matches=[x for x in m['tables'] if x['file']==n]
        need(len(matches)==1 and matches[0]['sha256']==PINS[n] and matches[0]['rows']==len(r) and matches[0]['bytes']==(root/n).stat().st_size,'derived table pin mismatch')
    return tuple([r for r in parsed[n] if r['source_id']==VERSION] for n in ('community_item_definitions.jsonl','item_recipes.jsonl','mutator_index.jsonl'))
def cycles_depth(graph):
    """Strict DFS over recipe output -> ingredients; depth null with cycle."""
    memo={};visiting=set();cycle=False
    def dfs(k):
        nonlocal cycle
        if k in visiting:cycle=True;return 0
        if k in memo:return memo[k]
        visiting.add(k);depth=0
        if k in graph:depth=1+max((dfs(x) for x in graph[k]),default=0)
        visiting.remove(k);memo[k]=depth
        return depth
    for k in graph:dfs(k)
    return cycle,None if cycle else max(memo.values(),default=0)
def audit(defs,rows,mutators):
    d={x['ref']:x for x in defs};m={x['mutator']:x for x in mutators}
    need(len(d)==len(defs) and len(m)==len(mutators),'duplicate definition/mutator keys')
    prefix=VERSION+'/'
    bad_namespace=0;dangling=0;bad_shape=0;bad_listing=0;bad_evidence=0;mutator_count_mismatch=0
    for x in defs:
        need(x['source_id']==VERSION and x['ref'].startswith(prefix),'mixed item definition namespace')
        ms=x['source_mutators'];need(type(ms) is list and all(type(v) is str for v in ms) and len(ms)==len(set(ms)),'invalid definition mutator listing')
        bad_listing+=sum(v not in m for v in ms)
    counts=Counter(v for x in defs for v in x['source_mutators'])
    for k,v in m.items():mutator_count_mismatch+=counts[k]!=v['n_unique_ids']
    index=defaultdict(list);g=defaultdict(set);out_counts=Counter();component_counts=Counter();repeated=0;evidence=set()
    for r in rows:
        need(r['source_id']==VERSION,'mixed recipe source namespace')
        ins=r.get('input_refs');out=r.get('output_ref');listing=r.get('compatible_listing_mutators');ev=r.get('evidence')
        if not (type(ins) is list and len(ins)==2 and all(type(x) is str for x in ins) and type(out) is str and type(listing) is list and all(type(x) is str for x in listing) and len(listing)==len(set(listing))):
            bad_shape+=1;continue
        if type(ev) is not str or not ev.strip():bad_evidence+=1
        else:evidence.add(ev)
        refs=[out]+ins
        bad_namespace+=sum(not x.startswith(prefix) for x in refs)
        dangling+=sum(x not in d for x in refs)
        if any(x not in d for x in refs):continue
        intersection=set.intersection(*(set(d[x]['source_mutators']) for x in refs))
        bad_listing+=set(listing)!=intersection
        out_counts[out]+=1;component_counts.update(ins);repeated+=ins[0]==ins[1]
        g[out].update(ins)
        for k in listing:
            if k not in m:bad_listing+=1
            index[k,tuple(sorted(ins))].append(r)
    cycle,depth=cycles_depth(g)
    cycle_mutators=0
    for k in m:
        q=defaultdict(set)
        for (mu,ins),rr in index.items():
            if mu==k:
                for r in rr:q[r['output_ref']].update(ins)
        cycle_mutators+=cycles_depth(q)[0]
    result={'scope':'archived external CommunityDragon16.24 en_US graph; listing compatibility only, not live playable recipe proof',
      'definitions':len(defs),'recipe_rows':len(rows),'mutators':len(mutators),
      'distinct_outputs':len(out_counts),'duplicate_output_keys':sum(n>1 for n in out_counts.values()),
      'distinct_components':len(component_counts),'component_occurrences':sum(component_counts.values()),
      'components_also_recipe_outputs':len(set(out_counts)&set(component_counts)),'identical_input_multiset_rows':repeated,
      'cross_namespace_ref_occurrences':bad_namespace,'dangling_ref_occurrences':dangling,'invalid_recipe_shape_rows':bad_shape,
      'mutator_listing_mismatches':bad_listing,'definition_count_mutator_metadata_mismatches':mutator_count_mismatch,
      'missing_or_malformed_evidence_rows':bad_evidence,'distinct_nonempty_evidence_descriptors':len(evidence),
      'global_cycle':cycle,'maximum_dependency_edge_depth':depth,'mutators_with_cycle':cycle_mutators,
      'exact_multiset_mutator_keys':len(index),'multirow_query_keys':sum(len(v)>1 for v in index.values()),
      'multioutput_query_keys':sum(len({r['output_ref'] for r in v})>1 for v in index.values()),
      'set19_listing_count':sum(x.get('set_number')==19 or x['mutator']=='TFTSet19' for x in mutators),
      'verified_live_recipe_bridge':False,'scope_warning':'uniform evidence is one retained source-derived provenance category, not independent validations'}
    return result,index
def timings(root,idx):
    spec=importlib.util.spec_from_file_location('existing_item_events',root/'item_events.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    existing=[];indexed=[];mismatches=0
    # Compare every exact source-derived query key once, order fixed. Candidate index is only a research comparator.
    for (m,refs),expected in sorted(idx.items()):
        t=time.perf_counter_ns(); observed=mod.reverse_recipes(list(refs),m);existing.append((time.perf_counter_ns()-t)/1e6)
        t=time.perf_counter_ns();res=idx.get((m,tuple(sorted(refs))),[]);indexed.append((time.perf_counter_ns()-t)/1e6)
        mismatches+=sorted(observed,key=lambda r:r['output_ref'])!=sorted(expected,key=lambda r:r['output_ref']) or res!=expected
    def summary(xs):
        return {'median_ms':statistics.median(xs),'p95_ms':sorted(xs)[int(.95*(len(xs)-1))],'total_ms':sum(xs)}
    m,refs=next(iter(idx));negative={
      'wrong_mutator':len(mod.reverse_recipes(list(refs),'TFTSet19')),
      'one_ingredient_only':len(mod.reverse_recipes([refs[0]],m)),
      'wrong_namespace':len(mod.reverse_recipes(['dd:16.24.1/'+r.split('/',1)[-1] for r in refs],m))}
    return {'exhaustive_query_key_count':len(idx),'outputs_mismatched':mismatches,
      'existing_full_file_parse_and_scan':summary(existing),'private_prebuilt_index_lookup_only':summary(indexed),
      'negative_existing_query_row_counts':negative,'scope':'one local runtime; existing parsing I/O vs already materialized index, excludes startup and index build; no gameplay/model latency'}
def run(root=ROOT):
    data=load(root);t=time.perf_counter_ns();r,idx=audit(*data);ms=(time.perf_counter_ns()-t)/1e6
    r['audit_and_index_build_ms']=ms;r['actual_query_comparison']=timings(root,idx)
    return r
if __name__=='__main__':print(json.dumps(run(),indent=2))
