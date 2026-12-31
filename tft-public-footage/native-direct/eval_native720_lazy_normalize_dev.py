"""Exact normalization-band parity and speed on generated old-source higher rasters."""
import collections,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from eval_stage_crosscheck import datasets,sha,stat
import native720_viewport_exact as old
import native720_lazy_normalize_router as new
import native720_stage_track_fallback as track

def sig(z):return{k:v for k,v in z.items() if k not in ('elapsed_ms','normalization_audit')}
def main():
    new.configure();frames=[];audit=collections.Counter();times=collections.defaultdict(list)
    for group,rows in datasets().items():
        for im,r in rows:
            for n,sz in [('generated1920',(1920,1080)),('generated2560',(2560,1440)),('generated1600_full_fallback',(1600,900))]:frames.append((group,n,im.resize(sz,Image.Resampling.LANCZOS),None))
    # Test actual same source-strip pixel equality on hard random data,
    # integer+half-integer proven ratios, not merely easy gameplay backgrounds.
    rng=np.random.default_rng(7766)
    for sz in sorted(new.SUPPORTED):
        im=Image.fromarray(rng.integers(0,256,(sz[1],sz[0],3),dtype=np.uint8));full=im.resize((1280,720),Image.Resampling.LANCZOS);lazy=new.LazyNormalized(im)
        for lo,hi in new.BANDS:assert np.array_equal(np.asarray(lazy.band(lo,hi)),np.asarray(full.crop((0,lo,1280,hi))));audit['random_bands_pixel_exact']+=1
        assert np.array_equal(np.asarray(lazy.resize((640,73),Image.Resampling.BILINEAR,box=(0,574,1280,720))),np.asarray(full.resize((640,73),Image.Resampling.BILINEAR,box=(0,574,1280,720))));audit['random_panel_resize_exact']+=1
        # Any unexpected middle access returns the full real source resize.
        assert np.array_equal(np.asarray(lazy.crop((100,250,220,280))),np.asarray(full.crop((100,250,220,280))));assert lazy.audit()['full_normalization_materialized'];audit['unexpected_middle_fallback_exact']+=1
    for group,n,im,d in frames:
        a=sig(old.predict_with(im,track.predict,d));z=new.predict(im,d);b=sig(z);assert a==b,(group,n,'model output mismatch');audit['whole_source_output_exact']+=1
        aa=z['normalization_audit'];audit[aa['mode']]+=1
        if aa['mode']=='exact_source_lanczos_bands':
            assert not aa['full_normalization_materialized'],aa
            audit['lazy_frames_without_full_materialization']+=1
    for cycle in range(4):
        for j,(group,n,im,d) in enumerate(x for x in frames if x[1] in ('generated1920','generated2560')):
            fns={'full_normalization':lambda i,d:old.predict_with(i,track.predict,d),'lazy_exact':new.predict}
            for k,fn in list(fns.items())[::-1] if (j+cycle)%2 else fns.items():
                t=time.perf_counter_ns();fn(im,d);times[group,n,k].append((time.perf_counter_ns()-t)/1e6)
    print(json.dumps(dict(scope='Prior nine known 1280 live development and sixteen staged sources generated to 1920/2560/1600; not actual higher-raster gameplay. Random hard pixel band equality at explicitly supported 1920,2560,3840 and unexpected crop fallback. Same exact viewport route and frozen stage-track backend. Output parity includes all source fields/attempts and normalized model output except timing/normalization audit. Full paired warmed CPU excludes file decode; no previously scored genuine2560 or other holdouts used.',pins={n:sha(Path(__file__).with_name(n)) for n in ['native720_lazy_normalize_router.py','native720_viewport_exact.py','native720_stage_track_fallback.py']},audit=dict(audit),full_frame_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
