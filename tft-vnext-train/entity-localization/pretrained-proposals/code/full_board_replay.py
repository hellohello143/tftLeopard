"""Full-board offline demonstration: actual candidate boxes then frozen identity shortlist.
Prediction phase has no manual references/labels. All identities unconfirmed, no live capture.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from propose import DINO,predict,iou,T,E,ROOT,sha
I=T/'current-set19-identity';S=T/'modern-global-acquisition/private'
sys.path.insert(0,str(T/'pretrained-ocr/private_deps'));sys.path.insert(0,str(I))
from dense_feature_eval import Embedder,MobileEmbedder
from query_dense_offline_reference import square,probabilities
from candidate_evidence import Catalog
sys.path.insert(0,str(E/'v2'));from weights import load
sys.path.insert(0,str(E/'optimization/code'));from optimized_proposals_v2 import detect_hybrid
def combine(m,p):
 out=[]
 for q in m:
  out.append(dict(source_body_xyxy=[float(v) for v in q['estimated_body_xyxy']],proposal_kind='marker',proposal_score=q['marker_score']))
 for q in p[:40]:
  b=q['source_body_xyxy']
  if out and np.any(iou(np.array([x['source_body_xyxy'] for x in out]),np.asarray(b))>=.55):continue
  out.append(dict(source_body_xyxy=[float(v) for v in b],proposal_kind='dino_patch',proposal_score=q['score']))
 return out
class Rank:
 def __init__(self,backbone):
  self.backbone=backbone;self.emb=Embedder() if backbone=='dino' else MobileEmbedder()
  with np.load(I/'private'/('dense-'+backbone+'-linear-classifier.npz'),allow_pickle=False) as z:self.coef,self.int,self.cls=z['coef'],z['intercept'],z['classes']
  with np.load(I/'private'/('dense-feature-cache-'+backbone)/'gallery.npz',allow_pickle=False) as z:self.gal,self.glabels=z['dino'],z['labels']
  self.ids=np.array(sorted(set(self.glabels)));self.group=[self.glabels==x for x in self.ids]
  a=json.loads((I/('PUBLIC-DENSE-3D-AGGREGATE.json' if backbone=='dino' else 'PUBLIC-DENSE-MOBILE-AGGREGATE.json')).read_text())['experiments']
  self.th={q['mode']:q['threshold'] for q in a if not q['open_set_id_disjoint']}
 def one(self,crop):
  rgb=square(crop);f,_=self.emb.batch([rgb]);f=f[0]
  logits=probabilities(self.coef@f+self.int)
  raw=self.gal@f;nearest=np.array([raw[ix].max() for ix in self.group])
  out={}
  for mode,ids,s,score_type in [('logistic',self.cls,logits,'uncalibrated_generated_reference_softmax'),(self.backbone,self.ids,nearest,'generated_reference_cosine')]:
   ix=np.argsort(-s,kind='stable')[:3];th=self.th[mode]
   out[mode]={'top3':[{'canonical_id':str(ids[j]),'score':float(s[j])} for j in ix],'score_type':score_type,'synthetic_gate_would_admit':bool(s[ix[0]]>=th[0] and s[ix[0]]-s[ix[1]]>=th[1]),'trusted_visual_canonical_id':None,'candidate_only':True}
  return out
def main():
 F=ROOT/'overlay-private/selection-freeze.json';d=json.loads(F.read_text());start=time.perf_counter_ns()
 for p,h in d['identity_files'].items():assert sha(I/p)==h
 for p,h in d['proposal_digests'].items():assert sha(ROOT/p)==h
 dino=DINO();dr=Rank('dino');mr=Rank('mobilenet');model,cut=load(E/'v2/weights.npz')
 # Warm all neural sessions with generated plain fixture, not selected test frames.
 warm=Image.new('RGB',(320,320),(100,130,150));dino.patch(warm);dr.one(warm);mr.one(warm)
 init=(time.perf_counter_ns()-start)/1e6
 frozen_d={q['source_sha256']:q['candidates'] for q in json.loads((ROOT/'private/dino-18-development-predictions.json').read_text())['rows']};frozen_m={q['source_sha256']:q['candidates'] for q in json.loads((E/'native-body-v3/private/baseline-18-predictions.json').read_text())['rows']}
 rows=[]
 for q in d['selection']:
  f=S/q['source_file'];assert sha(f)==q['source_sha256'];im=Image.open(f).convert('RGB');assert list(im.size)==q['source_dimensions']
  t=time.perf_counter_ns();markers=detect_hybrid(np.asarray(im),model,cut);t1=time.perf_counter_ns();patches,metrics=predict(dino,im);t2=time.perf_counter_ns()
  prop=combine(markers,patches);prior=combine(frozen_m[q['source_sha256']],frozen_d[q['source_sha256']])
  assert len(prop)==len(prior) and [x['source_body_xyxy'] for x in prop]==[x['source_body_xyxy'] for x in prior],'proposal geometry differed'
  dino_ms=mobile_ms=0
  for j,c in enumerate(prop):
   b=[max(0,round(x)) for x in c['source_body_xyxy']];assert b[2]>b[0] and b[3]>b[1]
   crop=im.crop(b);z=time.perf_counter_ns();a=dr.one(crop);r=time.perf_counter_ns();bb=mr.one(crop);end=time.perf_counter_ns()
   dino_ms+=(r-z)/1e6;mobile_ms+=(end-r)/1e6
   c.update(candidate_id=f'P{j+1:02d}',source_crop_xyxy=b,crop_rgb_sha256=hashlib.sha256(crop.tobytes()).hexdigest(),dino=a,mobilenet=bb,identity_status='unknown_needs_review',trusted_visual_canonical_id=None)
  final=time.perf_counter_ns()
  rows.append(q|{'candidates':prop,'timing_ms':{'marker':(t1-t)/1e6,'dino_patch':(t2-t1)/1e6,'identity_dino':dino_ms,'identity_mobilenet':mobile_ms,'pipeline_warm_full_board':(final-t)/1e6},'patch_timing_detail':metrics,'candidate_only':True,'game_state':None})
  print(q['selection_order'],len(prop),rows[-1]['timing_ms'],flush=True)
 for p,h in d['identity_files'].items():assert sha(I/p)==h
 for p,h in d['proposal_digests'].items():assert sha(ROOT/p)==h
 out=ROOT/'overlay-private/full-board-predictions.json';out.write_text(json.dumps(dict(scope='private selected two development screenshots, actual candidate-first neural shortlists, no truth read, no trusted identity',selection_sha256=sha(F),model_initialization_ms=init,rows=rows),indent=2)+'\n')
if __name__=='__main__':main()
