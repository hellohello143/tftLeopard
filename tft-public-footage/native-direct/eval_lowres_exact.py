"""Exact lowres speed refactor parity on prior dev/staged and generated data."""
import collections,json,time,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageEnhance
from eval_stage_crosscheck import datasets,stat,sha
from eval_lowres_dev import down
import lowres_source_v31 as old,lowres_source_v32_exact as new
import lowres_exact_geometry as g
from geometry import candidate_boxes
from roi_panel_guarded_predictor import panel_candidates_roi
import native_direct_predictor as shared

def signature(z):return {k:v for k,v in z.items() if k not in ['elapsed_ms','source_profile']}

def main():
    new.configure();p,policy=shared.load();rows=[];audit=collections.Counter();timing=collections.defaultdict(list);fns={'v31':old.predict,'v32_exact':new.predict}
    for group,ss in datasets().items():
        for im,r in ss:
            for typ in ('down','jpeg73','brightness70'):
                lo=down(im,typ=='jpeg73');lo=ImageEnhance.Brightness(lo).enhance(.7) if typ=='brightness70' else lo;rows.append((group,typ,lo))
    rng=np.random.default_rng(24612)
    for i in range(6):
        a=rng.integers(0,256,(360,640,3),dtype=np.uint8);rows.append(('generated','random',Image.fromarray(a)))
    for group,typ,im in rows:
        norm=im.resize((1280,720),Image.Resampling.BILINEAR)
        for x in (im,norm):
            a=panel_candidates_roi(x);b=g.panel_candidates_roi_fast(x);assert a==b,(group,typ,'panel');audit['panel_candidate_lists_exact']+=1
        for f in shared.FIELDS:
            if f==shared.FIELDS[0]:hints=p['glyph_hypotheses'][f];search=None
            else:pan=panel_candidates_roi(im)[0];hints=shared.hints_shift(p,pan,f);search=shared.region_shift(pan,f)
            a=candidate_boxes(norm,f,hints,search);b=g.candidate_boxes_fast(norm,f,hints,search)
            assert a==b,(group,typ,f,a,b);audit['proposal_lists_exact']+=1
        a=signature(fns['v31'](im));b=signature(fns['v32_exact'](im));assert a==b,(group,typ,'full output');audit['full_frame_outputs_exact']+=1
    for cycle in range(6):
        for j,(group,typ,im) in enumerate(x for x in rows if x[1] in ('down','jpeg73')):
            for k in list(fns)[::-1] if (j+cycle)%2 else fns:
                t=time.perf_counter_ns();fns[k](im);timing[group,typ,k].append((time.perf_counter_ns()-t)/1e6)
    print(json.dumps(dict(scope='Prior nine known live dev and 16 staged images downsampled in three correlated encodings plus six generated random frames; no 13/8 source heldout reread. Exact panel candidate dicts, proposal list dicts, and full source-field output except timing/profile ID. Repeated paired timing includes all normal stage/level/gold attempts and guards, no disk decode.',pins={n:sha(Path(__file__).with_name(n)) for n in ['lowres_exact_geometry.py','lowres_source_v32_exact.py','lowres_source_v31.py']},audit=dict(audit),warm_full_frame_ms={'/'.join(k):stat(v) for k,v in timing.items()}),indent=2))
if __name__=='__main__':main()
