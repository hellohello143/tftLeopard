"""Stage-only dynamic anchor hypothesis on seen native samples; no readback or gameplay-state assertion."""
from evaluate import *
from cached_fft import CachedLocator
from fast import fast_candidates,compile_templates

def main():
    f=json.loads((PRIV/'freeze.json').read_text());assert sha(PRIV/'anchors.joblib')==f['sha256'];model=joblib.load(PRIV/'anchors.joblib');locator=CachedLocator(model);compiled=compile_templates(model);vp=W/'tft-vnext-train/visual-acquisition';native=[];frames=[];old=json.loads((PRIV/'native-label-free.json').read_text());lookup={r['name']:r['predictions']['phase.round_raw'] for r in old}
    for r in json.loads((vp/'copilot-example-manifest.json').read_text()):
        im=load(vp/'private'/r['local_name'],r['sha256']);can,v=content_viewport(im,None,'explicit-native-16x9-diagnostic');frames.append((im,can,v,r['local_name']));p=locator.predict(can,'broad-diagnostic',fields=('phase.round_raw',))['phase.round_raw'];q=fast_candidates(model,compiled,can,'broad-diagnostic',fields=('phase.round_raw',))['phase.round_raw'];native.append({'name':r['local_name'],'exact_box':source_box(p['roi'],v),'fast_box':source_box(q['roi'],v),'matches_prior_reference':source_box(p['roi'],v)==lookup[r['local_name']]['roi'],'fast_matches_exact':p['roi']==q['roi'],'status':'diagnostic_geometry_only'})
    dump(PRIV/'native-stage-only-label-free.json',native)
    t={k:[] for k in ('normalization','cached_exact_stage_only','coarse_refine_stage_only','normalize_plus_cached','normalize_plus_coarse')}
    for _ in range(8):
        for im,can,v,name in frames:
            a=time.perf_counter();c,_=content_viewport(im,None,'explicit-native-16x9-diagnostic');b=time.perf_counter();locator.predict(c,'broad-diagnostic',fields=('phase.round_raw',));d=time.perf_counter();fast_candidates(model,compiled,c,'broad-diagnostic',fields=('phase.round_raw',));e=time.perf_counter();t['normalization'].append((b-a)*1000);t['cached_exact_stage_only'].append((d-b)*1000);t['coarse_refine_stage_only'].append((e-d)*1000);t['normalize_plus_cached'].append((d-a)*1000);t['normalize_plus_coarse'].append(((b-a)+(e-d))*1000)
    timing={k:{'p50_ms':round(float(np.percentile(x,50)),3),'p95_ms':round(float(np.percentile(x,95)),3),'max_ms':round(float(max(x)),3)} for k,x in t.items()};res=json.loads((P/'aggregate-results.json').read_text());res['stage_only_seen_native']={'source_count':len(native),'matches_exact_prior':sum(x['matches_prior_reference'] for x in native),'fast_matches_exact':sum(x['fast_matches_exact'] for x in native),'timing':timing,'repeated_samples':24,'scope':'one field localization only, no OCR or stage visibility on native or scene; 3 already inspected engineering examples; not full HUD timing'};dump(P/'aggregate-results.json',res);print(json.dumps(res['stage_only_seen_native'],indent=2))
if __name__=='__main__':main()
