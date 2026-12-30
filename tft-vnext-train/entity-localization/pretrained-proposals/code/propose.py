"""Exploratory unsupervised DINOv2 patch graph region proposals (not a class detector).
TokenCut-inspired local affinity/PCA/normalized-cut components; original implementation.
Source assets never train model; no identity or accepted state output.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,hashlib,json,time,math
from pathlib import Path
import numpy as np
from scipy import ndimage,linalg
from PIL import Image
P=Path(__file__).resolve().parent;ROOT=P.parent;T=ROOT.parents[1];E=ROOT.parent
MODEL=T/'current-set19-identity/private/pretrained/model_quantized.onnx'
MODEL_SHA='43d7519c3706c5453f1e616923f34f5b7ecba2f97eb2111d7d0bac73b276f333'
S=16
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def iou(a,b):
 a=np.asarray(a);b=np.asarray(b)
 z=np.maximum(0,np.minimum(a[...,2:],b[...,2:])-np.maximum(a[...,:2],b[...,:2]))
 return (z[...,0]*z[...,1])/np.maximum(1,np.prod(a[...,2:]-a[...,:2],axis=-1)+np.prod(b[...,2:]-b[...,:2],axis=-1)-z[...,0]*z[...,1])
def coords(n,tile,step):
 y=list(range(0,n-tile+1,step))
 if not y or y[-1]!=n-tile:y.append(n-tile)
 return y
def connected(mask):
 lab,n=ndimage.label(mask,structure=np.ones((3,3),int))
 for j,s in enumerate(ndimage.find_objects(lab),1):
  if s is not None:
   a=np.zeros_like(mask);a[s]=lab[s]==j
   yield a
def union_components(z,cut):
 parent=list(range(S*S))
 def root(k):
  while parent[k]!=k:parent[k]=parent[parent[k]];k=parent[k]
  return k
 flat=z.reshape(-1,z.shape[-1])
 for y in range(S):
  for x in range(S):
   i=y*S+x
   for j in ((i+1,) if x+1<S else ())+((i+S,) if y+1<S else ()):
    if flat[i]@flat[j]>=cut:
     a,b=root(i),root(j)
     if a!=b:parent[b]=a
 labels=np.array([root(i) for i in range(S*S)]).reshape(S,S)
 for k in np.unique(labels):yield labels==k
def regions(z):
 z=norm(z.astype(np.float32));flat=z.reshape(S*S,-1)
 # Connected components with multiple adjacent-affinity cuts, no category prediction.
 for cut in (.58,.72,.84,.91):
  for a in union_components(z,cut):yield a,'local_affinity'
 # Border-relative semantic novelty. Different thresholds produce multi-part candidates.
 border=np.concatenate((z[0],z[-1],z[1:-1,0],z[1:-1,-1]),axis=0);mu=norm(border.mean(0));dist=1-z@mu
 for q in (.62,.75,.86):
  for a in connected(dist>=np.quantile(dist,q)):yield a,'border_novelty'
 # TokenCut-inspired global affinity, signed masks and connected subregions. No copy of external code.
 affinity=flat@flat.T;G=np.where(affinity>=.28,1.,1e-5).astype(np.float64);np.fill_diagonal(G,0)
 d=np.maximum(1e-8,G.sum(1));N=(G/np.sqrt(d[:,None]*d[None,:]))
 try:
  _,v=linalg.eigh(N,subset_by_index=(S*S-3,S*S-1),check_finite=False)
  for col in (0,1):
   q=v[:,col].reshape(S,S)/np.sqrt(d.reshape(S,S));mid=np.median(q)
   for a in connected(q>mid):yield a,'normalized_cut'
   for a in connected(q<=mid):yield a,'normalized_cut'
 except linalg.LinAlgError:pass
 # Principal semantic axis separation, both signs instead of assuming fg polarity.
 centered=flat-flat.mean(0);gram=centered@centered.T
 try:
  _,v=linalg.eigh(gram,subset_by_index=(S*S-2,S*S-1),check_finite=False)
  for col in (0,1):
   q=v[:,col].reshape(S,S)
   for mask in (q>=np.quantile(q,.72),q<=np.quantile(q,.28)):
    for a in connected(mask):yield a,'patch_pca'
 except linalg.LinAlgError:pass
def candidate(z,a,method,tile,ox,oy,W,H):
 n=int(a.sum())
 if not 2<=n<=48:return None
 yy,xx=np.nonzero(a);x0,x1=xx.min(),xx.max()+1;y0,y1=yy.min(),yy.max()+1
 bw=x1-x0;bh=y1-y0
 if not 1<=bw<=11 or not 2<=bh<=13 or bw/bh>2.15 or bh/bw>4.5:return None
 compact=n/(bw*bh)
 if compact<.26:return None
 ring=ndimage.binary_dilation(a,np.ones((3,3),bool))&~a
 if not ring.any():return None
 mu=norm(z[a].mean(0));other=norm(z[ring].mean(0));contrast=float(1-mu@other);coh=float((z[a]@mu).mean())
 edge_count=int(x0==0)+int(y0==0)+int(x1==S)+int(y1==S)
 score=.8*contrast+.35*coh+.25*compact-.08*edge_count
 sz=tile/S;pad=sz*.18
 b=[max(0,round(ox+x0*sz-pad)),max(0,round(oy+y0*sz-pad)),min(W,round(ox+x1*sz+pad)),min(H,round(oy+y1*sz+pad))]
 if b[2]-b[0]<20 or b[3]-b[1]<24 or b[2]-b[0]>260 or b[3]-b[1]>310:return None
 return dict(source_body_xyxy=b,score=score,method='dino_patch_'+method,identity=None,occupancy='unknown',entity_kind='unknown',evidence_status='unreviewed_candidate')
class DINO:
 def __init__(self):
  sys.path.insert(0,str(T/'pretrained-ocr/private_deps'));import onnxruntime as ort
  assert sha(MODEL)==MODEL_SHA
  opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1;opt.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL;opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
  self.s=ort.InferenceSession(str(MODEL),sess_options=opt,providers=['CPUExecutionProvider']);self.name=self.s.get_inputs()[0].name
 def patch(self,im):
  a=np.asarray(im.resize((224,224),Image.Resampling.LANCZOS),np.float32)/255
  a=(a-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)
  z=self.s.run(None,{self.name:a.transpose(2,0,1)[None]})[0]
  assert z.shape==(1,257,384)
  return norm(z[0,1:].reshape(S,S,384).astype(np.float32))
def dedup(rows,cap=160):
 rows=sorted(rows,key=lambda x:-x['score']);out=[];b=np.array([r['source_body_xyxy'] for r in rows]) if rows else np.empty((0,4),int)
 order=np.arange(len(rows))
 while len(order) and len(out)<cap:
  i=order[0];out.append(rows[i]);order=order[1:];order=order[iou(b[order],b[i])<.50]
 return out
def predict(dino,im,tile=320,step=256,cap=160):
 W,H=im.size;assert W>=tile and H>=tile;rows=[];timing={'tiles':0,'encoder_ms':0.,'regions_ms':0.}
 for oy in coords(H,tile,step):
  for ox in coords(W,tile,step):
   t=time.perf_counter_ns();z=dino.patch(im.crop((ox,oy,ox+tile,oy+tile)));t1=time.perf_counter_ns()
   for a,method in regions(z):
    c=candidate(z,a,method,tile,ox,oy,W,H)
    if c:rows.append(c)
   timing['tiles']+=1;timing['encoder_ms']+=(t1-t)/1e6;timing['regions_ms']+=(time.perf_counter_ns()-t1)/1e6
 out=dedup(rows,cap);return out,timing
