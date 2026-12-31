"""Source-free transformed plates, current route diagnostic only."""
import collections,json,time,os
from PIL import Image
import numpy as np
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import route1024 as r
from fixtures import plate,receipt
def stats(v):return {'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(float(sorted(v)[int(np.ceil(.95*len(v)))-1]),3)}
def sig(z):return {k:v for k,v in z.items() if k!='elapsed_ms'}
def main():
    r.configure();cases=[];counts=collections.defaultdict(collections.Counter);times=[];frozen=[]
    for token,style,truth in [('3-2','visible','3-2'),('2-2','visible','2-2'),('1-1','visible','1-1'),('7-3','visible','7-3'),('3-2','hidden',None),('3-2','fake_world',None),('3/2','visible',None),('3.2','visible',None)]:
        for offset in ((0,0),(31,17)):
            im,b=plate(token,style,offset);rec=receipt(im,b);cases.append((im,rec,truth,'positive' if truth is not None else ('malformed' if style=='visible' else style)))
    for im,rec,truth,k in cases:
        z=r.predict(im,rec,r.digest(rec));frozen.append(sig(z));q=z['fields'][r.F];c=counts[k];c['cases']+=1;c['candidate_attempts']+=len(q['attempts'])
        v=q['value'];c[('correct' if v==truth else 'withheld' if v is None else 'wrong') if truth is not None else ('hidden_withheld' if v is None else 'hidden_false_candidate')]+=1
        c['other_fields_explicitly_withheld']+=int(z['fields']['lobby.level']['value'] is None)+int(z['fields']['economy.gold']['value'] is None)
    for i in range(0,len(cases),2):
        # Same original player viewport content, shifted outer raster only.
        a=frozen[i]['fields'][r.F];b=frozen[i+1]['fields'][r.F]
        assert a['value']==b['value']
        assert len(a['attempts'])==len(b['attempts'])
        for x,y in zip(a['attempts'],b['attempts']):
            assert x['viewport_local_roi']==y['viewport_local_roi'];assert y['roi']==[x['roi'][0]+31,x['roi'][1]+17,x['roi'][2]+31,x['roi'][3]+17];assert x['readback']==y['readback']
    for _ in range(6):
        for j,(im,rec,truth,k) in enumerate(cases):
            t=time.perf_counter_ns();z=r.predict(im,rec,r.digest(rec));times.append((time.perf_counter_ns()-t)/1e6);assert sig(z)==frozen[j]
    print(json.dumps({'scope':'16 purely generated transformed source plates, eight exact displaced pairs; source stage geometry and original-pixel local OCR only, no real input labels/held-out/qualification or level/gold support.','counts':dict(counts),'displaced_case_pairs_exact':8,'decoded_stage_only_route_warm_ms':stats(times)},indent=2))
if __name__=='__main__':main()
