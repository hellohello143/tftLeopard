from evaluate import *
from fast import *
def main():
    f=json.loads((PRIV/'freeze.json').read_text());assert sha(PRIV/'anchors.joblib')==f['sha256'];model=joblib.load(PRIV/'anchors.joblib');compiled=compile_templates(model);rows=[];times=[];old_times=[];old=json.loads((PRIV/'test-label-free.json').read_text());old_l={(r['name'],r['mode']):r['predictions'] for r in old};eq=collections.Counter()
    for i,e in enumerate(src('test')):
        im=load(RF/'private'/e['local_name'],e['image_sha256_from_lfs'])
        for j,mode in enumerate(['identity','bottom','top','occluded']):
            v,m=transform(im,900000+i*10+j,mode);placement='historical-top-shop' if mode=='top' else 'historical-bottom';t=time.perf_counter();p=fast_candidates(model,compiled,v,placement);times.append((time.perf_counter()-t)*1000);rows.append({'name':e['local_name'],'source_sha256':e['image_sha256_from_lfs'],'mode':mode,'transform':m,'predictions':p})
            for fld,q in p.items():
                z=old_l[e['local_name'],mode][fld];eq['opportunities']+=1;eq['same_acceptance']+=(q['roi'] is None)==(z['roi'] is None);eq['same_exact_diagnostic_roi']+=q['diagnostic_roi']==z['diagnostic_roi'];eq['same_accepted_roi']+=q['roi']==z['roi']
            t=time.perf_counter();candidates(model,v,placement);old_times.append((time.perf_counter()-t)*1000)
    dump(PRIV/'fast-test-label-free.json',rows);result=score(rows,labels('test'));r=json.loads((P/'aggregate-results.json').read_text());r['coarse_to_fine_replay']={'scope':'same heldout source and transformations already evaluated by full search; implementation equivalence, not fresh quality','frozen_thresholds_reused':True,'equivalence':dict(eq),'test':result,'timing_ms':{k:{'p50':round(float(np.percentile(a,50)),3),'p95':round(float(np.percentile(a,95)),3),'max':round(float(max(a)),3)} for k,a in [('full_search',old_times),('fast_search',times)]}};dump(P/'aggregate-results.json',r);print(json.dumps({'test':{k:v['all'] for k,v in result.items()},'equivalence':dict(eq),'timing_ms':r['coarse_to_fine_replay']['timing_ms']},indent=2))
if __name__=='__main__':main()
