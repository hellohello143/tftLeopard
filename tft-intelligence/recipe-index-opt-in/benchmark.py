"""Actual exhaustive parity, warm synthetic request scheduling over archived real keys."""
import gc,importlib.util,json,statistics,time,tracemalloc
from index import RecipeIndex,audit_module,request
def summary(xs):
    s=sorted(xs)
    return dict(median_ms=statistics.median(s),p95_ms=s[int(.95*(len(s)-1))],total_ms=sum(s))
def run():
    cold=[];idx=None
    for _ in range(5):
        gc.collect();t=time.perf_counter_ns();idx=RecipeIndex.build();cold.append((time.perf_counter_ns()-t)/1e6)
    gc.collect();tracemalloc.start()
    mem_index=RecipeIndex.build();live,peak=tracemalloc.get_traced_memory();tracemalloc.stop();del mem_index
    v=audit_module();spec=importlib.util.spec_from_file_location('existing_recipe_query',v.ROOT/'item_events.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    queries=sorted(idx.index);mismatch=0
    for m,refs in queries:
        got=idx.query(request(m,refs));want=old.reverse_recipes(list(refs),m)
        observed=[(r['output_ref'],tuple(r['component_refs']),r['mutator'],r['source_id']) for r in got['candidate_rows']]
        expected=[(r['output_ref'],tuple(sorted(r['input_refs'])),m,r['source_id']) for r in want]
        mismatch+=got['status']!='archived_candidate_only' or observed!=expected
    # Representative effect of repeated agent lookups: deterministic cycling 2000 positive exact requests
    # plus 500 deliberately unknown conditions. Actual reference data; request schedule artificial.
    qlist=[]
    for n in range(2500):
        m,refs=queries[(n*97)%len(queries)];q=request(m,refs)
        if n%5==0:q['mutator']='TFTSet19'
        qlist.append(q)
    warm=[];statuses={}
    for q in qlist:
        t=time.perf_counter_ns();z=idx.query(q);warm.append((time.perf_counter_ns()-t)/1e6)
        statuses[z['status']]=statuses.get(z['status'],0)+1
    return dict(scope='private opt-in exact archived external reference index; not model/gameplay benchmark',
      exhaustive_parity_query_keys=len(queries),exhaustive_mismatches=mismatch,
      cold_build_including_input_hashes_and_graph_audit_5_runs_ms=summary(cold),
      python_traced_bytes={'resident_after_build':live,'peak_during_build':peak,'scope':'separate tracemalloc build; Python traced allocations only, not whole-process RSS'},
      warm_repeated_request_workload={'requests':len(qlist),'status_counts':statuses,'latency_ms':summary(warm),'scope':'typed in-process query + returned candidate projection; no subprocess/serialization/network/agent latency; artificial schedule'},
      live_set19=False,publisher_recipe_link_verified=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
