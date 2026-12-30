"""Unseen crop/viewport stress and warmed CPU latency; no source pixels persisted."""
from extra_eval import *

def cropped_stress(g,loc,scene,ims):
    out=collections.defaultdict(collections.Counter)
    for im in ims:
        variants={
            'center_crop':im.crop((90,100,550,560)),
            'bottom_square':im.crop((100,220,520,640)),
            'shifted_square':im.crop((0,70,570,640)),
            'non_square_crop':im.crop((0,110,640,640)),
            'undersized_square':im.resize((256,256)),
        }
        for tag,img in variants.items():
            r=predict_frame(g,loc,scene,img);p=r.get('fields',{}).get(FIELD,{});a=out[tag];a['n']+=1;a['stage_eligible']+=bool(p.get('eligible'));a['stage_value_false_accept']+=p.get('ocr',{}).get('value') is not None;a['withheld']+=not p.get('eligible',False)
    # For undersized source stage remains visually present, but resolution policy withholds by contract.
    return {k:dict(v) for k,v in out.items()}

def timing(g,loc,sc,ims):
    def run(im,profile=None):
        t=time.perf_counter_ns();img=normalize_frame(im,profile);t0=time.perf_counter_ns();r=route(sc['real'],sc['synthetic'],img,include_probe=False);t1=time.perf_counter_ns();l=raw_candidates(loc,img);t2=time.perf_counter_ns();v=score(g,img,l[FIELD]['roi']);t3=time.perf_counter_ns();attempt=0
        for f,p in l.items():
            if f not in r['allowed_fields'] or p['roi'] is None or (f==FIELD and not v['accepted']):continue
            predict_crop(img.crop(p['roi']),f);attempt+=1
        t4=time.perf_counter_ns();return [(t0-t)/1e6,(t1-t0)/1e6,(t2-t1)/1e6,(t3-t2)/1e6,(t4-t3)/1e6,(t4-t)/1e6],attempt
    def collect(ims,profile):
        for im in ims:run(im,profile)
        a=[];cnt=collections.Counter()
        for _ in range(8):
            for im in ims:
                vals,n=run(im,profile);a.append(vals);cnt[n]+=1
        a=np.array(a);return {'samples':len(a),'fields_attempted_per_frame':dict(cnt),'metrics':{k:{'p50_ms':round(float(np.percentile(a[:,j],50)),3),'p95_ms':round(float(np.percentile(a[:,j],95)),3),'max_ms':round(float(a[:,j].max()),3)} for j,k in enumerate(['normalize','scene','localizer','stage_visibility','ocr','total'])}}
    vp=W/'tft-vnext-train/visual-acquisition';native=[read(vp/'private'/r['local_name'],r['sha256']) for r in json.loads((vp/'copilot-example-manifest.json').read_text())]
    return {'historical_warm_full_frame':collect(ims,None),'native_diagnostic_warm_reject_path':collect(native,NATIVE_PROFILE['name']),'scope':'already-seen historical 7 test images; native 3 examples profile all fields withheld, so native timing is not full 3-field throughput. Warm decoded PIL RGB CPU, no video decoding/entities, no new accuracy claim.'}
def main():
    g=load_gate();loc,scene=prior_models();ims=[read(RF/'private'/r['local_name'],r['image_sha256_from_lfs']) for r in source_entries('test')];m=json.loads((P/'aggregate-results.json').read_text());m['cropped_viewport_stress']=cropped_stress(g,loc,scene,ims);dump(P/'aggregate-results.json',m);t=timing(g,loc,scene,ims);dump(P/'timing.json',t);print(json.dumps({'cropped_stress':m['cropped_viewport_stress'],'timing':t},indent=2),flush=True)
if __name__=='__main__':main()
