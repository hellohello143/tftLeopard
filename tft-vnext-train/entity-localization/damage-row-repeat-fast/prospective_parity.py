"""Same already scored five source files: engineering parity and timing only."""
import os
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import argparse,hashlib,json,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
import io
from fast_repeat import locate as fast
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'damage-row-repeat'));from repeat_rows import locate as old
sys.path.insert(0,str(E/'damage-trait-evidence'));from damage import read_number
sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader
def go(ref,root,digest):
 assert hashlib.sha256(ref.read_bytes()).hexdigest()==digest;d=json.loads(ref.read_text());freeze=json.loads((P/'private/freeze.json').read_text());assert all(hashlib.sha256((P/k).read_bytes()).hexdigest()==v for k,v in freeze['code_sha256'].items())
 t=time.perf_counter();reader=Reader();init=(time.perf_counter()-t)*1000;times={k:{'geometry':[],'full':[]} for k in ['original','cached']};cnt=0;textcount=0
 for i,q in enumerate(d):
    src=root/(q['source_group']+'.jpg');assert hashlib.sha256(src.read_bytes()).hexdigest()==q['source_sha256'];first={}
    for rep in range(4):
        for k in (['original','cached'] if (i+rep)%2==0 else ['cached','original']):
            t=time.perf_counter();data=src.read_bytes();sha=hashlib.sha256(data).hexdigest()
            with Image.open(io.BytesIO(data)) as im:
                rr=(old if k=='original' else fast)(im,scene='damage_panel_visible',viewport=[0,0,*im.size]);gtime=(time.perf_counter()-t)*1000
                rr=[dict(v,candidate_numeric_literal=read_number(im,v['number_bbox_candidate'],reader),admission='unreviewed_machine_candidate',source_sha256=sha,state_write=False) for v in rr]
            s=json.dumps(rr,allow_nan=False);ft=(time.perf_counter()-t)*1000
            if rep:
                assert s==first[k];times[k]['geometry'].append(gtime);times[k]['full'].append(ft)
            else:first[k]=s
    assert first['original']==first['cached'];a=json.loads(first['cached']);cnt+=len(a);textcount+=sum(v['candidate_numeric_literal'] is not None for v in a)
 return dict(scope='Exact engineering parity only across same already scored five prospective 1280 source files (includes one wrong-scene forced negative solely to exercise code). No new independent recognition evidence, no tuning or change in frozen model/gate. Every output geometry and candidate numeric literal serialized dictionary compared exactly, all remain unreviewed; full path includes source read/hash, decode, repeated rows, both-view numeric OCR on every proposal, JSON serialization. One-time reader init separate. 3 postwarm per arm/source, interleaved, shared CPU. No source labels or media.',frames=len(d),identical_complete_candidate_records=cnt,nonempty_unadmitted_literal_candidates=textcount,reader_init_ms=round(init,1),arms={k:{n:[round(float(v),1) for v in np.percentile(ts,[50,95])] for n,ts in p.items()} for k,p in times.items()})
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ref',type=Path);p.add_argument('source_dir',type=Path);p.add_argument('--sha256',required=True);a=p.parse_args();print(json.dumps(go(a.ref,a.source_dir,a.sha256),indent=2))
