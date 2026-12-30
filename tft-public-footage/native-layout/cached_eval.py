from evaluate import *
from cached_fft import CachedLocator

def main():
    f=json.loads((PRIV/'freeze.json').read_text());assert sha(PRIV/'anchors.joblib')==f['sha256'];model=joblib.load(PRIV/'anchors.joblib');locator=CachedLocator(model);old=json.loads((PRIV/'test-label-free.json').read_text());old_l={(r['name'],r['mode']):r['predictions'] for r in old};eq=collections.Counter();rows=[];ims=[]
    for i,e in enumerate(src('test')):
        im=load(RF/'private'/e['local_name'],e['image_sha256_from_lfs'])
        for j,mode in enumerate(['identity','bottom','top','occluded']):
            v,m=transform(im,900000+i*10+j,mode);placement='historical-top-shop' if mode=='top' else 'historical-bottom';ims.append((v,placement));p=locator.predict(v,placement);rows.append({'name':e['local_name'],'source_sha256':e['image_sha256_from_lfs'],'mode':mode,'transform':m,'predictions':p})
            for fld,q in p.items():
                z=old_l[e['local_name'],mode][fld];eq['opportunities']+=1;eq['same_acceptance']+=(q['roi'] is None)==(z['roi'] is None);eq['same_exact_diagnostic_roi']+=q['diagnostic_roi']==z['diagnostic_roi'];eq['same_accepted_roi']+=q['roi']==z['roi']
    dump(PRIV/'cached-test-label-free.json',rows);result=score(rows,labels('test'));t=[];slow=[]
    # Warm filters before timing, exact full-res locator only; no scene or OCR in these timings.
    for im,mode in ims:locator.predict(im,mode)
    for im,mode in ims:
        st=time.perf_counter();locator.predict(im,mode);t.append((time.perf_counter()-st)*1000);st=time.perf_counter();candidates(model,im,mode);slow.append((time.perf_counter()-st)*1000)
    r=json.loads((P/'aggregate-results.json').read_text());r['cached_fft_replay']={'scope':'same heldout source and transformations already evaluated; implementation equivalence only','equivalence':dict(eq),'test':result,'timing_ms':{k:{'p50':round(float(np.percentile(a,50)),3),'p95':round(float(np.percentile(a,95)),3),'max':round(float(max(a)),3)} for k,a in [('reference',slow),('cached_exact',t)]}};dump(P/'aggregate-results.json',r);print(json.dumps({'equivalence':dict(eq),'timing_ms':r['cached_fft_replay']['timing_ms']},indent=2))
if __name__=='__main__':main()
