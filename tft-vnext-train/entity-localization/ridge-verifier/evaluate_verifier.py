import os
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:os.environ[k]='1'
from pathlib import Path
import time,sys,json,hashlib,joblib
from PIL import Image
import numpy as np
from verifier import rescore
P=Path(__file__).resolve().parent;E=P.parent;sys.path.insert(0,str(E/'thumbnail-ridges'));sys.path.insert(0,str(E/'fast-region-proposals'))
from ridges import locate
from evaluate import pairs
def go():
    fs={'next_4_different_vods':P/'private/frozen-reference.json','earlier_3_board_vods_plus_carousel':E/'thumbnail-ridges/private/frozen-reference.json','earlier_3':E/'lowres-board-scale/private/frozen-reference.json','earlier_4':E/'sparse-rail-cascade/private/frozen-reference.json'};agg={}
    df=json.loads(fs['next_4_different_vods'].read_text());modelp=P/'private/verify.joblib';assert hashlib.sha256(modelp.read_bytes()).hexdigest()==df['private_model_sha256'];a=joblib.load(modelp)
    for p,k in [(P/'verifier.py','verifier_source_sha'),(P/'train.py','generator_source_sha'),(E/'thumbnail-ridges/ridges.py','ridge_source_sha')]:assert hashlib.sha256(p.read_bytes()).hexdigest()==df[k]
    for name,fp in fs.items():
        st={k:dict(frames=0,boards=0,refs=0,props=0,matched=0,times=[]) for k in ('ridge8','verified8')};rows=json.loads(fp.read_text())['rows']
        for i,r in enumerate(rows):
            src=E.parents[1]/r['file'];assert hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
            with Image.open(src) as im:
                rgb=im.convert('RGB');assert all(hashlib.sha256(rgb.crop(t['xyxy']).tobytes()).hexdigest()==t['crop_sha256'] for t in r['refs'])
            bb=[t['xyxy'] for t in r['refs']];board=r.get('board',True)
            for rep in range(3):
                for k in list(st)[::1 if (rep+i)%2 else -1]:
                    t=time.perf_counter()
                    with Image.open(src) as im:
                        if not board:c=[]
                        elif k=='ridge8':c=locate(im,8)
                        else:c=rescore(im,locate(im,32),a['model'],a['threshold'],8)
                    ts=(time.perf_counter()-t)*1000;q=st[k]
                    if rep and board:q['times'].append(ts)
                    if not rep:q['frames']+=1;q['boards']+=board;q['refs']+=len(bb);q['props']+=len(c);q['matched']+=pairs([x['body_xyxy'] for x in c],bb)
        for q in st.values():
            ts=q.pop('times');q.update(missed=q['refs']-q['matched'],unmatched=q['props']-q['matched'],p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1))
        agg[name]=st
    return dict(scope='Body proposal one-to-one IoU >=0.5 vs selected visible references in 640x360 stills. New four are separate VOD files, not new creators; two neutral rounds deliberately exclude PvE monsters. Zero training on source screenshots. Compare frozen top8 spectral ridge to generated-data verifier reranking top32 and abstaining below synthetic threshold, up to 8. Timing is shared CPU decode + proposals, excludes explicit nonboard control. Full-board precision and identity not measured.',sets=agg)
if __name__=='__main__':print(json.dumps(go(),indent=2))
