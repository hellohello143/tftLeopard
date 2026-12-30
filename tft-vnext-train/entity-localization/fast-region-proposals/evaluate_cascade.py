"""One-shot private source-disjoint benchmark for frozen synthetic body verifier."""
from __future__ import annotations
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,hashlib,json,time
from pathlib import Path
import joblib
import numpy as np
from PIL import Image
from evaluate import E,A,load,detect_hybrid,pairs,pct,sha
from body_verifier import filter_markers
P=Path(__file__).resolve().parent
def main(weight,cal,refs,out,rep):
    meta=json.loads(cal.read_text());assert sha(weight)==meta['model_sha256']
    artifact=joblib.load(weight);assert artifact['keep_threshold']==meta['threshold']
    m,cut=load(E/'v2/weights.npz')
    fresh=json.loads(refs.read_text())['rows'];assert len(fresh)==4
    dev=json.loads((A/'PRIVATE-body-item-sprint-firstreview-frozen.json').read_text())
    assert not {x['sha256'] for x in fresh}&{x['source_sha256'] for x in dev}
    assert not {x['group'] for x in fresh}&{x['source_group'] for x in dev}
    allrows=[('new_four',[((A/'private')/r['file'],r['sha256'],r['manual_boxes']) for r in fresh]),
        ('seen_18',[(A/'private'/r['source_file'],r['source_sha256'],r['boxes']) for r in dev])]
    result={}
    for cohort,rows in allrows:
        stats={arm:dict(refs=0,proposals=0,matches=0,times=[]) for arm in ('prior','cascade')}
        for fi,(f,digest,gts) in enumerate(rows):
            assert sha(f)==digest
            with Image.open(f) as im:
                im=im.convert('RGB')
                gt=[]
                for entry in gts:
                    box=entry.get('xyxy',entry.get('bbox_xyxy_half_open'))
                    assert entry['crop_rgb_sha256']==hashlib.sha256(im.crop(box).tobytes()).hexdigest()
                    gt.append(box)
            def run(cascade):
                with Image.open(f) as image:
                    rgb=image.convert('RGB');marker=detect_hybrid(np.asarray(rgb),m,cut)
                    output=filter_markers(rgb,marker,artifact) if cascade else marker
                    return [v['estimated_body_xyxy'] for v in output]
            for arm in stats:
                bb=run(arm=='cascade');s=stats[arm];s['refs']+=len(gt);s['matches']+=pairs(bb,gt);s['proposals']+=len(bb)
            for ri in range(rep):
                for arm in (('prior','cascade') if (fi+ri)%2==0 else ('cascade','prior')):
                    t=time.perf_counter();run(arm=='cascade');stats[arm]['times'].append(1000*(time.perf_counter()-t))
        for arm,s in stats.items():
            n=s['matches'];num=s['proposals'];g=s['refs'];ts=s.pop('times')
            s.update(frames=len(rows),misses=g-n,unmatched=num-n,label_relative_precision=n/max(1,num),label_relative_recall=n/max(1,g),label_relative_f1=2*n/max(1,num+g),warmed_calls=len(ts),p50_ms=pct(ts,.5),p95_ms=pct(ts,.95))
        result[cohort]=stats
    report={'scope':'Synthetic-only fit/calibration; 4 source-disjoint newly manually annotated screenshots before inference, and separately 18 seen development screenshots. Body boxes only, incompletely annotated, no identities/occupancy. No use of reserved Penguin holdout. New four are not a representative current patch benchmark: only one visible 19.2 broadcast caption; exact underlying capture date not verified. New four source/creator/video distinct from 18 reviewed boards (underlying game independence unverified). Timings include source decode + proposal + optional verifier, exclude model load and all identification; alternating arm order, same hardware.',
       'source_sha256':sha(P/'body_verifier.py'),'model_sha256':sha(weight),'predeclared_source_list_sha256':sha(refs.parent/'fresh-4-selection.json'),'preinference_reference_sha256':sha(refs),'keep_threshold':meta['threshold'],'results':result}
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ('weight','cal','refs','out'):a.add_argument('--'+k,type=Path,required=True)
    a.add_argument('--repeat',type=int,default=5);v=a.parse_args();main(v.weight,v.cal,v.refs,v.out,v.repeat)
