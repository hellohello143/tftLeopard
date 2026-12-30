"""Third independent lane: no segmentation, learned PCA token retrieval prototypes + gate."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
from pathlib import Path
import json,time,hashlib,math
import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
import synthetic as syn
import retrieval as r

ROOT=r.ROOT
def vocab(field):
 if field=='phase.round_raw':return [f'{a}-{b}' for a in range(1,10) for b in range(1,10)],34
 if field=='lobby.level':return list(map(str,range(1,11))),110
 return list(map(str,range(1000))),12
def generate(field,seed,n,paths):
 rng=np.random.default_rng(seed)
 for i in range(n):
  if i%4==0:text=str(rng.choice(["","O","IO","X","Lv","$","?","-","II","S","A","1/2","??","--","O0","3S","lO"]));truth=None
  elif field=='phase.round_raw':text=f'{rng.integers(1,10)}-{rng.integers(1,10)}';truth=text
  elif field=='lobby.level':text=str(rng.integers(1,11));truth=int(text)
  else:
   l=int(rng.integers(1,4));text=str(rng.integers(0 if l==1 else 10**(l-1),10**l));truth=int(text)
  yield field,truth,syn.render(rng,text,paths)
def main():
 start=time.monotonic();train=syn.SPLITS['train'][1];cal=syn.SPLITS['sequence_cal'][1];w={};metrics={};calrows=[];testrows=[];counts={}
 for i,f in enumerate(r.FIELDS):
  values,reps=vocab(f);rng=np.random.default_rng(57923+i);X=[];L=[]
  for text in values:
   for k in range(reps):
    im=syn.render(rng,text,train);t=float(rng.choice(r.TH));feat=r.line_feature(im,t)
    if feat is not None:X.append(feat);L.append(text)
  # Explicit reject prototypes. No use of legal-value priors as a replacement for pixels.
  for k in range(max(750,len(X)//7)):
   text=str(rng.choice(["","O","IO","X","Lv","$","?","-","II","S","A","1/2","??","--","O0","3S","lO","B8","I1","I0"]))
   im=syn.render(rng,text,train);feat=r.line_feature(im,float(rng.choice(r.TH)))
   if feat is not None:X.append(feat);L.append(r.UNKNOWN)
  X=np.asarray(X,np.float32);L=np.asarray(L)
  pca=PCA(n_components=56,svd_solver='randomized',random_state=57923+i).fit(X[:,:-2]);scale=np.maximum(np.power(pca.explained_variance_,.22),.18).astype(np.float32)
  m={'mean':pca.mean_.astype(np.float32),'components':pca.components_.astype(np.float32),'scale':scale,'labels':L}
  m['proto']=r._map(X,m);m['norm']=(m['proto']*m['proto']).sum(1);w[f]=m
  counts[f]={'prototype_count':len(L),'unknown_prototypes':int((L==r.UNKNOWN).sum()),'distinct_labels':len(set(L))}
  # Learn correctness gate on independent synthetic sequences, not historical crops.
  FF=[];YY=[]
  for field,truth,im in generate(f,77211+i,500,cal):
   d=r.query_raw(im,f,w)
   if d['raw'] is not None:FF.append(d['raw']);YY.append(int(truth is not None and d['value']==truth))
  if len(set(YY))<2:raise RuntimeError('insufficient correctness positive and negative examples')
  gate=LogisticRegression(C=1.,max_iter=300,random_state=77211+i).fit(np.asarray(FF),YY)
  m['gate_coef']=gate.coef_[0].astype(np.float32);m['gate_intercept']=np.float32(gate.intercept_[0]);counts[f]['gate_samples']=len(YY)
  print(f,counts[f],flush=True)
 for i,f in enumerate(r.FIELDS):
  for _,truth,im in generate(f,88232+i,400,cal):
   d=r.query_raw(im,f,w);d=r.score_raw(d,f,w[f]);calrows.append({'field':f,'truth':truth,'candidate':d['value'],'score':d['score'],'reason':d['reason']})
 bounds={}
 for f in r.FIELDS:
  rr=[a for a in calrows if a['field']==f];ths=sorted({a['score'] for a in rr if a['candidate'] is not None});good=[]
  for t in ths:
   acc=[a for a in rr if a['candidate'] is not None and a['score']>=t];correct=sum(a['candidate']==a['truth'] and a['truth'] is not None for a in acc)
   if len(acc)>=15 and correct/len(acc)>=.98 and not any(a['truth'] is None for a in acc):good.append((correct,len(acc),-t))
  bounds[f]=-max(good)[2] if good else float('inf')
 for f in r.FIELDS:w[f]['threshold']=bounds[f]
 meta={'version':'whole-token-retrieval1','thresholds':{k:(v if math.isfinite(v) else None) for k,v in bounds.items()},'training':'synthetic original rendered generic text only'}
 arrays={'metadata':np.array(json.dumps(meta))}
 for i,f in enumerate(r.FIELDS):
  for k in ['proto','labels','mean','components','scale','norm','gate_coef','gate_intercept']:arrays[f'{i}_{k}']=w[f][k]
 np.savez_compressed(ROOT/'weights.npz',**arrays);print('weights frozen',meta,flush=True)
 # identical untouched heldout synthetic test, read only after freeze
 for f,truth,im in syn.sequence_set('test',320):
  d=r.query_raw(im,f,w);d=r.score_raw(d,f,w[f]);testrows.append({'field':f,'truth':truth,'candidate':d['value'],'score':d['score'],'reason':d['reason']})
 metrics={'description':'whole-token PCA retrieval with prototype nearest class and synthetic correctness gate; no real pixels/labels in training/calibration','prototype_training_counts':counts,'sequence_calibration':syn.score(calrows,bounds),'sequence_holdout':syn.score(testrows,bounds),'thresholds':meta['thresholds'],'elapsed_sec':time.monotonic()-start,'weights_sha256':hashlib.sha256((ROOT/'weights.npz').read_bytes()).hexdigest()}
 (ROOT/'synthetic-metrics.json').write_text(json.dumps(metrics,indent=2,allow_nan=False));(ROOT/'synthetic-calibration-results.json').write_text(json.dumps(calrows,indent=2,allow_nan=False));(ROOT/'synthetic-holdout-results.json').write_text(json.dumps(testrows,indent=2,allow_nan=False));(ROOT/'font-manifest.json').write_text(json.dumps(syn.manifest(),indent=2))
 print(json.dumps(metrics,indent=2),flush=True)
if __name__=='__main__':main()
