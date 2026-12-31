"""Frozen MobileNet feature crop objectness verifier. Candidate-only; no detector facts."""
import hashlib,io,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'silhouette-proposals'));from silhouette import iou
from combine import candidates
MODEL=E.parent/'current-set19-identity/private/pretrained/mnv3s_feat_fp16.onnx'
MODEL_SHA='6808afe3c911792569f84cd40e958ab2d2e4f2c87cbd0bbefd0315a410c2ea8e'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Embedder:
 def __init__(self):
    sys.path.insert(0,str(E.parent/'pretrained-ocr/private_deps'));import onnxruntime as ort
    if sha(MODEL)!=MODEL_SHA:raise ValueError('pretrained backbone hash mismatch')
    opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1;opt.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL;opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    self.session=ort.InferenceSession(str(MODEL),sess_options=opt,providers=['CPUExecutionProvider']);self.input=self.session.get_inputs()[0].name
 def embed(self,rgb,b):
    crop=rgb.crop(b).convert('RGB')
    # Preserve aspect and visible original pixels, no synthetic foreground reconstruction.
    crop.thumbnail((196,196),Image.Resampling.BILINEAR) if max(crop.size)>196 else None
    s=196/max(crop.size);cw,ch=[max(1,round(z*s)) for z in crop.size]
    crop=crop.resize((cw,ch),Image.Resampling.BILINEAR)
    canvas=Image.new('RGB',(224,224),(114,114,114));canvas.paste(crop,((224-cw)//2,(224-ch)//2))
    a=np.asarray(canvas,np.float32)/255;a=(a-np.array([.485,.456,.406],np.float32))/np.array([.229,.224,.225],np.float32)
    z=self.session.run(None,{self.input:a.transpose(2,0,1)[None]})[0][0].astype(np.float32)
    if z.shape!=(1024,) or not np.isfinite(z).all():raise ValueError('invalid feature')
    return z/max(1e-8,float(np.linalg.norm(z)))
def pool(im):
 # Prioritize retained ridge entries then independent silhouette; use fixed IoU dedup.
 rr=candidates(im,'ridge24','board_verified')+candidates(im,'silhouette24','board_verified');out=[]
 for r in rr:
    b=r['bbox_xyxy_px']
    if all(iou(b,v['bbox_xyxy_px'])<.65 for v in out):out.append(r)
 return out
def load(path):
 with np.load(path,allow_pickle=False) as z:
    w=z['coef'];b=float(z['intercept']);threshold=float(z['threshold'])
 if w.shape!=(1024,) or not np.isfinite(w).all() or not np.isfinite(b) or not np.isfinite(threshold):raise ValueError('invalid verifier artifact')
 return w,b,threshold
def rank(im,embedder,params,scene='unknown'):
 if scene!='board_verified':return []
 w,b,_=params;rgb=im.convert('RGB');rr=pool(rgb);out=[]
 for v in rr:
    x=embedder.embed(rgb,v['bbox_xyxy_px']);score=float(np.dot(x,w)+b)
    out.append(dict(v,verifier_rank_score=round(score,7),score_semantics='synthetic_trained_uncalibrated_margin',identity=None,owner=None,cell=None,occupancy='unknown'))
 return sorted(out,key=lambda q:-q['verifier_rank_score'])
def run(data,embedder,params,scene='unknown',cap=16,thresholded=False):
 if type(cap) is not int or not 1<=cap<=24:raise ValueError('cap required')
 with Image.open(io.BytesIO(data)) as im:
    size=list(im.size);rr=rank(im,embedder,params,scene)
 if thresholded:rr=[v for v in rr if v['verifier_rank_score']>=params[2]]
 return dict(source_sha256=hashlib.sha256(data).hexdigest(),frame_size=size,scene_argument=scene,candidates=rr[:cap],canonical_state=None,state_write=False)
