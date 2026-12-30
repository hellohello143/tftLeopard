"""Replay frozen genuine learned level weights after the first metrics write hit NumPy int serialization.
No model refitting, calibration or threshold changes. Exact planned synthetic seeds.
"""
import json,pathlib,numpy as np
from train_level import HERE,rr,o,OSI,augment_features,gen,raw,truths,dump
with np.load(HERE/'level-closedset-synthetic.npz',allow_pickle=False) as f:
 p=[f[f'p{i}'] for i in range(6)];temp=float(f['temp']);th=float(f['threshold']);strict=float(f['strict_threshold']);mx=f['map_x'];my=f['map_y']
p0,t0,th0=rr.prior('level')[1:]
with np.load(HERE.parent/'ocr-resolution-robust'/'level-weights.npz',allow_pickle=False) as f:p1=[f[f'p{i}'] for i in range(6)];t1=float(f['temp']);th1=float(f['threshold']);sth1=float(f['strict_threshold']);mx1=f['map_x'];my1=f['map_y']
seeds={'train':188901,'monitor':288907,'map':399019,'threshold':499021,'osi_fresh':599033,'latin_fresh':699037,'noto_fresh':799049,'weights':899087}
counts={'train':45000,'monitor':2500,'map':4000,'threshold':5000,'osi_fresh':6000,'latin_fresh':6000,'noto_fresh':4000}
res={}
for name,fonts in [('osi_fresh',OSI),('latin_fresh',rr.LM),('noto_fresh',o.TEST_FONTS)]:
 x,y,meta=gen(counts[name],seeds[name],fonts,'stress');tt=truths(y);a,s=raw(p,augment_features(x),temp);cs=np.where([v is not None for v in a],np.interp(s,mx,my),0.);b,sb=rr.decoded(p0,x,'level',t0);c,sc=rr.decoded(p1,x,'level',t1);mc=np.where([v is not None for v in c],np.interp(sc,mx1,my1),0.)
 res[name]={'prior':o.metrics(b,sb,tt,th0),'resolution_default':o.metrics(c,mc,tt,th1),'resolution_strict':o.metrics(c,mc,tt,sth1),'closed_raw_candidate':o.metrics(a,cs,tt,0.),'closed_default':o.metrics(a,cs,tt,th),'closed_strict':o.metrics(a,cs,tt,strict),'raw_calibration':rr.calib_stats(a,s,tt),'mapped_calibration':rr.calib_stats(a,cs,tt),'class_exact_visible':{}}
 for cls in range(1,11):
  idx=np.flatnonzero(y==cls);res[name]['class_exact_visible'][str(cls)]={'count':int(len(idx)),'closed_default_correct':int(sum(a[i]==tt[i] and cs[i]>=th for i in idx)),'prior_correct':int(sum(b[i]==tt[i] and sb[i]>=th0 for i in idx))}
 print(name,res[name]['closed_default'],flush=True)
# Recover actual epoch loss trace from execution log, not synthetic reconstruction.
import ast
log=[]
for line in (HERE/'train.log').read_text().splitlines():
 if line.startswith("{'epoch':"):
  log.append(ast.literal_eval(line))
report={'scope':'Actual synthetic-only closed-set level weights frozen after 22 epochs; metrics regenerated from exact independent heldout seeds following NumPy scalar serialization failure; no retraining or recalibration.','seed_manifest':seeds,'counts':counts,'fit_log':log,'temperature':temp,'default_threshold':th,'strict_threshold':strict,'tests':res}
dump(HERE/'level-closedset-synthetic-metrics.json',report)
