"""Exact-compute experiment: prior 9 live native-size dev and 16 staged only."""
from pathlib import Path
import collections,json,time
from PIL import Image,ImageEnhance,ImageFilter
import numpy as np
from eval_stage_crosscheck import datasets,jpeg,sha,stat
import native720_exact_speed as exact
import stage_crosscheck_predictor as old
from geometry import candidate_boxes
from roi_panel_guarded_predictor import panel_candidates_roi
from lowres_exact_geometry import candidate_boxes_fast,panel_candidates_roi_fast
from native_direct_predictor import FIELDS,load,region_shift,hints_shift

def sig(z):return{k:v for k,v in z.items() if k not in ['elapsed_ms','phase_ms']}
def main():
    exact.configure();p,policy=load();audit=collections.Counter();frames=[];times=collections.defaultdict(list);fns={'v37':old.predict,'v38_exact':exact.predict}
    for k,rows in datasets().items():
        for im,r in rows:
            for n,z in [('ordinary',im),('jpeg44',jpeg(im)),('brightness70',ImageEnhance.Brightness(im).enhance(.7))]:frames.append((k,n,z))
    rng=np.random.default_rng(8221)
    for i in range(3):frames.append(('generated','random',Image.fromarray(rng.integers(0,256,(720,1280,3),dtype=np.uint8))))
    for k,n,im in frames:
        pan=panel_candidates_roi(im);p2=panel_candidates_roi_fast(im);assert pan==p2;audit['panel_candidate_lists_exact']+=1
        for f in FIELDS:
            if f==FIELDS[0]:h=p['glyph_hypotheses'][f];s=None
            else:h=hints_shift(p,pan[0],f);s=region_shift(pan[0],f)
            a=candidate_boxes(im,f,h,s);b=candidate_boxes_fast(im,f,h,s);assert a==b,(k,n,f);audit['geometry_lists_exact']+=1
        a=sig(old.predict(im));b=sig(exact.predict(im));assert a==b,(k,n,'full output');audit['full_frame_outputs_exact']+=1
    for cycle in range(6):
        for j,(k,n,im) in enumerate(x for x in frames if x[1] in ('ordinary','jpeg44')):
            for m in list(fns)[::-1] if (j+cycle)%2 else fns:
                t=time.perf_counter_ns();fns[m](im);times[k,n,m].append((time.perf_counter_ns()-t)/1e6)
    print(json.dumps(dict(scope='Prior nine native-size known live-development and sixteen official staged frames, three correlated encodings/brightness variants and three generated random frames. No new six-source or other holdouts accessed. Exact dict parity all source fields/attempts and panel/geometry candidates, excluding time. Same compact PP in a dedicated worker. Full decoded warm timing excludes disk/video decode.',pins={n:sha(Path(__file__).with_name(n)) for n in ['native720_exact_speed.py','lowres_exact_geometry.py','stage_crosscheck_predictor.py','compact_pp_worker.py']},audit=dict(audit),full_frame_ms={'/'.join(k):stat(v) for k,v in times.items()}),indent=2))
if __name__=='__main__':main()
