"""Exact high-raster viewport route parity on generated old-source variants."""
import collections,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from eval_stage_crosscheck import datasets,sha,stat
from eval_native720_viewport_dev import variants
import native720_viewport_router as old
import native720_viewport_exact as new
import native720_stage_track_fallback as track

def sig(z):return{k:v for k,v in z.items() if k!='elapsed_ms'}
def main():
    new.configure();frames=[];audit=collections.Counter();times=collections.defaultdict(list);remote=collections.defaultdict(list)
    for group,ss in datasets().items():
        for im,r in ss:
            for n,x,d in variants(im):frames.append((group,n,x,d))
    rng=np.random.default_rng(8812)
    for i in range(6):
        im=Image.fromarray(rng.integers(0,256,(720,1280,3),dtype=np.uint8));a=Image.new('RGB',(1600,960),(12,12,12));a.paste(im,(160,120));frames.append(('generated','random_matte',a,None));b=a.copy();ImageDraw.Draw(b).rectangle((1,10,20,40),fill=(99,50,13));frames.append(('generated','random_matte_with_nonuniform_edge',b,None))
    for group,n,im,d in frames:
        r=old.route(im,d);s=new.route(im,d);assert r==s,(group,n,r,s);audit['route_dicts_exact']+=1
        if r['eligible']:
            a=sig(old.predict_with(im,track.predict,d));b=sig(new.predict_with(im,track.predict,d));assert a==b,(group,n,'source_field_outputs');audit['whole_source_outputs_exact']+=1
        else:
            fail=lambda _:(_ for _ in ()).throw(RuntimeError('unexpected inference on refused viewport'))
            assert sig(old.predict_with(im,fail,d))==sig(new.predict_with(im,fail,d));audit['refused_without_model_exact']+=1
    for cycle in range(6):
        for j,(group,n,im,d) in enumerate(frames):
            for k,fn in list({'old':old.route,'exact':new.route}.items())[::-1] if (j+cycle)%2 else {'old':old.route,'exact':new.route}.items():
                t=time.perf_counter_ns();fn(im,d);times[group,n,k].append((time.perf_counter_ns()-t)/1e6)
    for cycle in range(4):
        for j,(group,n,im,d) in enumerate(x for x in frames if x[1] in ('native_direct','scale1920','centered_exact_pixel_matte')):
            fns={'old':lambda x,d:old.predict_with(x,track.predict,d),'exact':lambda x,d:new.predict_with(x,track.predict,d)}
            for k,fn in list(fns.items())[::-1] if (j+cycle)%2 else fns.items():
                t=time.perf_counter_ns();fn(im,d);remote[group,n,k].append((time.perf_counter_ns()-t)/1e6)
    print(json.dumps(dict(scope='Prior nine live-development and sixteen staged known 1280 sources, generated larger-raster/aspect/matte/desktop/declared and low-raster variants; 12 generated random matte controls. No new source/label access. Original V2 route decisions and source-coordinate outputs identical including complete normalized model output except timing. Same frozen stage-track backend. Separate paired route-only and full warmed decoded-frame timing.',pins={n:sha(Path(__file__).with_name(n)) for n in ['native720_viewport_exact.py','native720_viewport_router.py','native720_stage_track_fallback.py']},audit=dict(audit),route_only_ms={'/'.join(k):stat(v) for k,v in times.items()},full_frame_ms={'/'.join(k):stat(v) for k,v in remote.items()}),indent=2))
if __name__=='__main__':main()
