import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
import hashlib,json,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
from ridges import locate
P=Path(__file__).resolve().parent;E=P.parent;F=E/'fast-region-proposals';V=E/'native-marker-v2'
for x in (F,V):sys.path.insert(0,str(x))
from evaluate import load,pairs
from backend import load_v2
def go():
    m,c=load(E/'v2/weights.npz');mod=load_v2(F/'private/region_stats.so',V/'private/marker_parts.so');agg={}
    for name,fp in [('fresh_4_vods_3_boards_1_carousel',P/'private/frozen-reference.json'),('prior_3_vods',E/'lowres-board-scale/private/frozen-reference.json'),('prior_4_vods',E/'sparse-rail-cascade/private/frozen-reference.json')]:
        d=json.loads(fp.read_text());st={k:dict(frames=0,boards=0,refs=0,props=0,tp=0,times=[]) for k in ('original','native_ridges_8','native_ridges_16')}
        for i,r in enumerate(d['rows']):
            src=E.parents[1]/r['file'];assert hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
            if name.startswith('fresh'):assert hashlib.sha256((P/'ridges.py').read_bytes()).hexdigest()==d['rule_sha256']
            with Image.open(src) as im:rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(t['xyxy']).tobytes()).hexdigest()==t['crop_sha256'] for t in r['refs'])
            bb=[t['xyxy'] for t in r['refs']];board=r.get('board',True)
            for rep in range(4):
                order=list(st);order=order[(i+rep)%3:]+order[:(i+rep)%3]
                for k in order:
                    t=time.perf_counter()
                    with Image.open(src) as im:
                        if not board:out=[]
                        elif k=='original':out=[q['estimated_body_xyxy'] for q in mod.detect_hybrid(np.array(im.convert('RGB')),m,c)]
                        else:out=[q['body_xyxy'] for q in locate(im,8 if k.endswith('_8') else 16)]
                    dt=(time.perf_counter()-t)*1000;a=st[k]
                    if board and rep:a['times'].append(dt)
                    if rep==0:a['frames']+=1;a['boards']+=board;a['refs']+=len(bb);a['props']+=len(out);a['tp']+=pairs(out,bb)
        for a in st.values():
            ts=a.pop('times');a.update(missed=a['refs']-a['tp'],unmatched_to_review=a['props']-a['tp'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1))
        agg[name]=st
    return dict(scope='One-to-one body localization, IoU >=.5, partial selected references. Source phase supplied: no processing for hand-reviewed carousel control; timing excludes that control. Fresh groups refer to distinct videos, not distinct creators relative to previous cohorts. Prior and new complete still decode and detector timed with direct reduced resolution. Captures 640x360, no exact identities/equips/occupancy; data not a representative population.',results=agg)
if __name__=='__main__': print(json.dumps(go(),indent=2))
