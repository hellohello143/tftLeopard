"""Repeatable private local body geometry evaluation, aggregate-only output."""
from __future__ import annotations
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse,collections,hashlib,json,math,sys,time
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.optimize import linear_sum_assignment
from proposals import proposals,ious
HERE=Path(__file__).resolve().parent; E=HERE.parent; A=E.parent/'modern-global-acquisition'
sys.path.insert(0,str(E/'v2'));from weights import load
sys.path.insert(0,str(E/'optimization/code'));from optimized_proposals_v2 import detect_hybrid
SETS={'development_full':('PRIVATE-body-item-sprint-firstreview-frozen.json','boxes','bbox_xyxy_half_open'),
      'penguin_dev_geometry_only':('PRIVATE-penguin-dev-body-geometry-frozen.json','body_boxes','xyxy'),
      'ggfactory_context_crops':('PRIVATE-ggfactory-body-geometry-frozen.json','body_boxes','xyxy')}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pairs(b,g):
    if not b or not g:return 0
    mat=np.array([ious(x,g) for x in b]);i,j=linear_sum_assignment((mat>=.5)*(max(len(b),len(g))+1+mat),maximize=True)
    return int((mat[i,j]>=.5).sum())
def fused(b,c):
    out=list(b)
    for z in c:
        if not out or np.max(ious(z,out))<.55:out.append(z)
    return out
def pct(x,q):return float(np.quantile(x,q,method='higher'))
def main(out,repeat):
    model,cut=load(E/'v2/weights.npz');sets={};seen=set()
    for n,(name,boxkey,xykey) in SETS.items():
        rows=json.loads((A/name).read_text())
        if isinstance(rows,dict):rows=rows['rows']
        assert len(rows)=={'development_full':18,'penguin_dev_geometry_only':5,'ggfactory_context_crops':4}[n]
        stats=collections.defaultdict(lambda:dict(refs=0,proposals=0,matches=0,frames=0,times=[]))
        for row in rows:
            f=(A/'private' if n=='development_full' else A)/row['source_file']
            assert sha(f)==row['source_sha256'] and row['source_sha256'] not in seen;seen.add(row['source_sha256'])
            def run(arm):
                with Image.open(f) as im:
                    im.load()
                    m=[v['estimated_body_xyxy'] for v in detect_hybrid(np.asarray(im.convert('RGB')),model,cut)] if arm!='fast24' else []
                    c=[v['source_body_xyxy'] for v in proposals(im,24)] if arm!='prior_marker' else []
                    return m if arm=='prior_marker' else c if arm=='fast24' else fused(m,c)
            # Each method gets one warm-up and identical decoded-image path.
            for arm in ('prior_marker','fast24','union'):
                b=run(arm);dt=[]
                for _ in range(repeat):
                    start=time.perf_counter();r=run(arm);dt.append(1000*(time.perf_counter()-start));assert r==b
                # Scoring follows frozen predictions; never fit or adjust thresholds.
                g=[v[xykey] for v in row[boxkey]];st=stats[arm]
                st['refs']+=len(g);st['proposals']+=len(b);st['matches']+=pairs(b,g);st['frames']+=1;st['times'].extend(dt)
        for st in stats.values():
            t=st.pop('times');m=st['matches'];p=st['proposals'];g=st['refs']
            st.update(misses=g-m,unmatched=p-m,precision_relative_to_reference=m/max(1,p),recall_relative_to_reference=m/max(1,g),f1_relative_to_reference=2*m/max(1,g+p),warmed_calls=len(t),p50_ms=pct(t,.5),p95_ms=pct(t,.95))
        sets[n]=dict(stats)
    report=dict(protocol='Frozen algorithm, no fitted parameters, source-hash checked; 24 standalone body proposals per image, and union with prior marker. IoU >= .5 one-to-one. Runtime measured separately for each arm, includes image decode, RGB preprocessing, and proposals only; no identity scoring. Three source cohorts are not pooled. Disjoint stills, not guaranteed independent captures; no locked Penguin sources accessed. Incomplete manual agent references: unmatched is not necessarily false positive. No identity, occupancy, cell, item facts or training on these images.',source_sha256=sha(HERE/'proposals.py'),repeat=repeat,results=sets)
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(sets))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--repeat',type=int,default=3);a=ap.parse_args();main(a.out,a.repeat)
