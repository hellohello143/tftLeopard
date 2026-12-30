import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
import argparse,json,hashlib,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
import joblib
from cascade import expand
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2';R=E/'health-rail-v1'
for x in (E/'scale-stable-marker',F,V,R):sys.path.insert(0,str(x))
from backend import load_v2
from rail import detect
from evaluate import load,pairs
from evaluate_stable import get_sets
def score():
    d=json.loads((P/'private/frozen-reference.json').read_text());assert hashlib.sha256((P/'cascade.py').read_bytes()).hexdigest()==d['cascade_sha256'];sets=get_sets()
    sets['fresh_4_lowres_twitch_boards']=[(E.parents[1]/r['file'],r['sha256'],[(v['xyxy'],v['crop_sha256']) for v in r['refs']]) for r in d['rows']]
    prior=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so');m,cut=load(E/'v2/weights.npz')
    rr=R/'private/research.joblib';prot=json.loads((R/'private/frozen-keane-inputs.json').read_text());assert hashlib.sha256(rr.read_bytes()).hexdigest()==prot['model_sha256'];artifact=joblib.load(rr);agg={}
    for name,rows in sets.items():
        out={k:dict(frames=0,ref=0,proposals=0,matched=0,rail_calls=0,times=[]) for k in ['prior','capped_lazy_fallback']}
        for i,(path,digest,refs) in enumerate(rows):
            if not path.is_absolute():path=E.parents[1]/path
            assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
            with Image.open(path) as im:
                rgb=im.convert('RGB')
                assert all(hashlib.sha256(rgb.crop(bb).tobytes()).hexdigest()==sha for bb,sha in refs)
            for rep in range(2):
                order=['prior','capped_lazy_fallback'][::(-1 if (rep+i)%2 else 1)]
                for k in order:
                    t=time.perf_counter()
                    with Image.open(path) as im:
                        rgb=im.convert('RGB');base=[v['estimated_body_xyxy'] for v in prior.detect_hybrid(np.asarray(rgb),m,cut)]
                        if k=='prior':b,used=base,False
                        else:b,used=expand(base,lambda:[r['body_xyxy'] for r in detect(rgb,artifact)],scene_verified_board=True)
                    dt=(time.perf_counter()-t)*1000; res=out[k];res['times'].append(dt)
                    if rep==0:
                        res['frames']+=1;res['ref']+=len(refs);res['proposals']+=len(b);res['matched']+=pairs(b,[v[0] for v in refs]);res['rail_calls']+=used
        for a in out.values():
            ts=a.pop('times');a.update(misses=a['ref']-a['matched'],unmatched_to_partial_references=a['proposals']-a['matched'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1))
        agg[name]=out
    return dict(scope='Diagnostic bounded fallback on reviewed board frames only. Per-box one-to-one IoU>=0.5 against partial source-local references. Incomplete annotations do not establish precision; fresh test sample four 640x360 same-game previews from separate creators/VODs (unknown capture patch) and old developer sets, not unit identities or overall accuracy. One Keane carousel intentionally excluded. Decode+complete localization calls timed.',protocol_sha=d['cascade_sha256'],reference_sha=hashlib.sha256((P/'private/frozen-reference.json').read_bytes()).hexdigest(),sets=agg)
if __name__=='__main__': print(json.dumps(score(),indent=2))
