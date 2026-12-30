"""Generated viewport variants of earlier native dev/staged only; no fresh source replays."""
import collections,json,time
from pathlib import Path
from PIL import Image,ImageDraw
from eval_stage_crosscheck import datasets,stat,sha
from eval_lowres_dev import truth,status
import native720_viewport_router as vp
import stage_crosscheck_predictor as baseline
F=vp.F

def variants(im):
    yield 'native_direct',im,None
    yield 'scale1600',im.resize((1600,900),Image.Resampling.LANCZOS),None
    yield 'scale1920',im.resize((1920,1080),Image.Resampling.LANCZOS),None
    a=Image.new('RGB',(1600,960),(12,12,12));a.paste(im,(160,120));yield 'centered_exact_pixel_matte',a,None
    b=Image.new('RGB',(1440,900),(8,8,8));b.paste(im.resize((1440,810),Image.Resampling.LANCZOS),(0,45));yield 'vertical_matte_scaled',b,None
    c=Image.new('RGB',(1600,900),(12,12,12));c.paste(im,(0,0));yield 'asymmetric_window',c,None;yield 'explicit_window',c,[0,0,1280,720]
    d=Image.new('RGB',(1280,750),(10,10,10));d.paste(im,(0,30));yield 'one_sided_padding',d,None
    e=Image.new('RGB',(1600,900),(12,12,12));e.paste(im,(160,90));ImageDraw.Draw(e).rectangle((44,10,130,45),fill=(20,85,130));yield 'variable_desktop_surround',e,None
    yield 'unsupported_low_quality',im.resize((960,540),Image.Resampling.LANCZOS),None

def main():
    fn=vp.configure();refs=truth();counts=collections.defaultdict(collections.Counter);routes=collections.defaultdict(collections.Counter);times=collections.defaultdict(list);parity=collections.Counter();pin='dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca';assert sha(Path(__file__).with_name('compact_pp_worker.py'))==pin
    for group,rows in datasets().items():
        for i,(im,r) in enumerate(rows):
            b=baseline.predict(im);base={k:v for k,v in b.items() if k not in ('elapsed_ms','phase_ms')}
            for name,src,declared in variants(im):
                t=time.perf_counter_ns();z=fn(src,declared);times[group,name].append((time.perf_counter_ns()-t)/1e6);routes[group,name][z['source_route']['reason']]+=1
                if name in ('native_direct','centered_exact_pixel_matte','explicit_window') and z['status']=='research_candidate_only':
                    same=z['normalized_model_output']==base;parity[name+'_exact' if same else name+'_different']+=1
                    assert same,(group,i,name)
                for f,gt in refs[group,i].items():counts[group,name][status(z['fields'][f]['value'],gt)]+=1
    print(json.dumps(dict(scope='Nine previous known live dev and sixteen official staged 1280 sources, each with generated scale/centered matte/irregular desktop/padding or explicit ROI transforms. Not actual larger/native footage or fresh holdout. Timing is first full call inclusive routing+normalization+all fields (not representative warm p95). Native1280 model code unchanged; no arbitrary inferred viewport resize.',code_sha256=sha(Path(vp.__file__)),counts={'/'.join(k):dict(v) for k,v in counts.items()},routes={'/'.join(k):dict(v) for k,v in routes.items()},exact_parity=dict(parity),full_call_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
