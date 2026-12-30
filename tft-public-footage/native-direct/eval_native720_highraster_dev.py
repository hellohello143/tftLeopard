"""Prior known native-size sources, generated high-raster correlation and hidden controls."""
import collections,json,time
from pathlib import Path
from PIL import Image,ImageDraw
from eval_stage_crosscheck import datasets,sha,stat
from eval_lowres_dev import truth,status
import native720_highraster_token_router as candidate
import native720_viewport_router as vp
import native720_stage_track_fallback as track
F=candidate.F

def variants(im):
    yield 'scale1600',im.resize((1600,900),Image.Resampling.LANCZOS),None
    yield 'scale1920',im.resize((1920,1080),Image.Resampling.LANCZOS),None
    a=Image.new('RGB',(1640,980),(12,12,12));a.paste(im.resize((1600,900),Image.Resampling.LANCZOS),(20,40));yield 'centered_matte1600',a,None
    b=Image.new('RGB',(1920,1080),(12,12,12));b.paste(im.resize((1600,900),Image.Resampling.LANCZOS),(100,40));yield 'explicit_displaced1600',b,[100,40,1700,940]

def main():
    candidate.configure();refs=truth();scores=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);audit=collections.Counter();fns={'viewport_base':lambda im,d:vp.predict_with(im,track.predict,d),'source_native_tokens':candidate.predict};roi={}
    # Old dev/staged source references only, not previously scored prospective cohorts.
    from eval_stage_crosscheck import D
    for k,n in [('live_dev','highres-live-consensus-reference.json'),('staged','official-consensus-reference.json')]:
        for r in json.loads((D/n).read_text())['rows']:roi[k,r['source_sha256'],r['field']]=r
    def test(k,n,im,d,gt):
        results={}
        for m,fn in fns.items():
            t=time.perf_counter_ns();z=fn(im,d);times[k,n,m].append((time.perf_counter_ns()-t)/1e6);results[m]=z
            for f,q in gt.items():scores[k,n,m][status(z['fields'][f]['value'],q)]+=1;scores[k,n,m,f][status(z['fields'][f]['value'],q)]+=1
        a,b=results.values()
        for f in F:
            if a['fields'][f]['value'] is not None:assert a['fields'][f]['value']==b['fields'][f]['value'];audit['existing_value_preserved']+=1
            elif b['fields'][f]['value'] is not None:audit['new_source_readback_candidate']+=1
    for k,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            for n,hi,d in variants(im):test(k,n,hi,d,refs[k,i])
            if k!='live_dev':continue
            for f in F:
                q=roi[k,r['source_sha256'],f]
                if q['status']!='agreed_readable':continue
                x,y,X,Y=q['rater1_tight_roi_xyxy'];e=im.copy();e.paste(im.crop((X+2,y,X+4,Y)).resize((X-x,Y-y)),(x,y));test(k,'generated_field_erased',e.resize((1920,1080),Image.Resampling.LANCZOS),None,{f:('agreed_hidden',None)})
    print(json.dumps(dict(scope='Prior nine known live native-size dev and sixteen staged sources only. Generated high-raster upscales and centered/displaced matte transforms, not actual naturally higher-res footage; correlated generated erased fields. Source-local reread only on unavailable normalized candidates. No prospective source reuse. First-call timings include routing, stage/economy full pipeline and source-local fallback.',pins={n:sha(Path(__file__).with_name(n)) for n in ['native720_highraster_token_router.py','native720_viewport_router.py','native720_stage_track_fallback.py']},audit=dict(audit),counts={'/'.join(k):dict(v) for k,v in scores.items()},full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
