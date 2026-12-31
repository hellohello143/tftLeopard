"""Source-owner-supervised visible-body detector. No live state or semantic identities."""
import argparse,hashlib,io,json,math,os,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
from prepare import load_split,sha,dump
from metrics import at_threshold,ap,choose
P=Path(__file__).resolve().parent
def backend():
 # Support a user's explicitly prepared compatible venv or the locally installed private dependency dir.
 if (P/'private/torch-deps').is_dir():sys.path.append(str(P/'private/torch-deps'))
 import torch,torchvision
 if torch.__version__.split('+')[0]!='2.6.0' or torchvision.__version__.split('+')[0]!='0.21.0':raise ValueError('pin torch 2.6.0 and torchvision 0.21.0')
 return torch,torchvision
def build(cfg,classes=2):
 torch,tv=backend()
 if not 96<=cfg['min_size']<=cfg['max_size']<=2048:raise ValueError('model raster bounds')
 if not 10<=cfg['rpn_post']<=cfg['rpn_pre']<=4000 or not 1<=cfg['max_detections']<=300:raise ValueError('proposal budget out of range')
 m=tv.models.detection.fasterrcnn_mobilenet_v3_large_fpn(weights=None,weights_backbone=None,num_classes=classes,min_size=cfg['min_size'],max_size=cfg['max_size'],rpn_pre_nms_top_n_train=cfg['rpn_pre'],rpn_post_nms_top_n_train=cfg['rpn_post'],rpn_pre_nms_top_n_test=cfg['rpn_pre'],rpn_post_nms_top_n_test=cfg['rpn_post'],box_detections_per_img=cfg['max_detections'],box_score_thresh=.001)
 return m
def configure(seed,device,threads):
 torch,_=backend();torch.manual_seed(seed)
 if not 1<=threads<=32:raise ValueError('threads must be in [1,32]')
 torch.set_num_threads(threads)
 if device=='cuda' and not torch.cuda.is_available():raise ValueError('CUDA unavailable')
 if device not in ('cpu','cuda'):raise ValueError('device must be cpu or cuda')
 if device=='cuda':torch.cuda.manual_seed_all(seed);torch.backends.cudnn.benchmark=False
 return torch
def read_tensor(path,expected,torch):
 raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
 if digest!=expected:raise ValueError('source file changed')
 with Image.open(io.BytesIO(raw)) as im:
    rgb=np.asarray(im.convert('RGB'),dtype=np.float32)/255
 return torch.from_numpy(rgb).permute(2,0,1).contiguous(),[rgb.shape[1],rgb.shape[0]],digest
def state_from_file(path,digest,torch):
 if sha(path)!=digest:raise ValueError('checkpoint bytes mismatch')
 v=torch.load(path,map_location='cpu',weights_only=True)
 if type(v) not in (dict,) and not hasattr(v,'items'):raise ValueError('plain tensor state dict required')
 if not all(isinstance(k,str) and torch.is_tensor(t) for k,t in v.items()):raise ValueError('tensor-only checkpoint required')
 return v
def save_state(model,path,torch):
 if path.exists():raise FileExistsError(path)
 tmp=path.with_suffix(path.suffix+'.tmp')
 if tmp.exists():raise FileExistsError(tmp)
 torch.save(model.state_dict(),tmp);os.replace(tmp,path);return sha(path)
def train(split,receipt,source_root,out,cfg,*,epochs=10,batch_size=2,device='cpu',threads=2,seed=20261230,lr=.001,max_steps=None,init_checkpoint=None,init_sha=None,init_license=None):
 if out.exists():raise FileExistsError(out)
 if not 1<=epochs<=1000 or not 1<=batch_size<=16 or not 0<lr<=.1:raise ValueError('training config out of range')
 if max_steps is not None and max_steps<1:raise ValueError('max steps must be positive')
 doc,co,rec=load_split(split,receipt,source_root,'train');torch=configure(seed,device,threads);_,tv=backend()
 if init_checkpoint is not None:
    if not init_sha or not init_license:raise ValueError('local initialization needs exact hash and reviewed license/provenance')
    m=build(cfg,91);m.load_state_dict(state_from_file(init_checkpoint,init_sha,torch),strict=True)
    # Known COCO-layout detector initialization only; replace semantic classifier with visible geometry class.
    dim=m.roi_heads.box_predictor.cls_score.in_features;m.roi_heads.box_predictor=tv.models.detection.faster_rcnn.FastRCNNPredictor(dim,2)
 else:m=build(cfg,2)
 m=m.to(device);m.train();opt=torch.optim.AdamW(m.parameters(),lr=lr,weight_decay=.0001);rng=np.random.default_rng(seed)
 ann={i['id']:[] for i in co['images']}
 for z in co['annotations']:
    if z.get('iscrowd') or z.get('ignore'):raise ValueError('training backend does not support ignored regions')
    l,t,w,h=z['bbox'];ann[z['image_id']].append([l,t,l+w,t+h])
 if not any(ann.values()):raise ValueError('training requires visible body positives')
 out.mkdir(parents=True);losses=[];st=time.perf_counter()
 for ep in range(epochs):
    order=rng.permutation(len(co['images'])).tolist()
    for k in range(0,len(order),batch_size):
       x=[];targets=[]
       for ix in order[k:k+batch_size]:
          im=co['images'][ix];tensor,size,digest=read_tensor(source_root/im['file_name'],im['source_sha256'],torch)
          if size!=[im['width'],im['height']]:raise ValueError('source dimensions changed')
          boxes=torch.tensor(ann[im['id']],dtype=torch.float32).reshape(-1,4).to(device);labels=torch.ones(len(boxes),dtype=torch.int64,device=device)
          x.append(tensor.to(device));targets.append(dict(boxes=boxes,labels=labels))
       opt.zero_grad(set_to_none=True);parts=m(x,targets);loss=sum(parts.values())
       if not bool(torch.isfinite(loss)):raise ValueError('nonfinite loss, stop')
       loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),10.0);opt.step();losses.append(float(loss.detach().cpu()))
       if max_steps is not None and len(losses)>=max_steps:break
    if max_steps is not None and len(losses)>=max_steps:break
 elapsed=time.perf_counter()-st;ck=out/'detector-state.pt';digest=save_state(m,ck,torch)
 meta=dict(version='tft-body-supervised/1.0',architecture='torchvision_fasterrcnn_mobilenet_v3_large_fpn',config=cfg,checkpoint_sha256=digest,train_split_sha256=sha(split),dataset_manifest_sha256=rec['dataset_manifest_sha256'],split_receipt_sha256=sha(receipt),split_policy=rec['split_policy'],scope='generated_smoke_only' if all(z['rights']['basis']=='generated_original' for z in doc['sources']) else 'private_authorized_supervised_training',train_frames=len(co['images']),training_steps=len(losses),finite_losses=True,last_loss=losses[-1],train_seconds=round(elapsed,2),seed=seed,epochs_requested=epochs,lr=lr,batch_size=batch_size,device=device,threads=threads,initialization='random_no_download' if init_checkpoint is None else 'local_license_reviewed_91_class_detector',initialization_sha256=init_sha,initialization_license_reference=init_license)
 dump(out/'metadata.json',meta);return meta
def load_model(folder,device,threads):
 meta=json.loads((folder/'metadata.json').read_text())
 if meta.get('version')!='tft-body-supervised/1.0' or meta.get('architecture')!='torchvision_fasterrcnn_mobilenet_v3_large_fpn':raise ValueError('detector metadata incompatible')
 torch=configure(meta['seed'],device,threads);m=build(meta['config'],2);m.load_state_dict(state_from_file(folder/'detector-state.pt',meta['checkpoint_sha256'],torch),strict=True);m.to(device).eval();return torch,m,meta
def prediction(torch,m,tensor,size,device):
 with torch.inference_mode():z=m([tensor.to(device)])[0]
 if device=='cuda':torch.cuda.synchronize()
 w,h=size;out=[]
 for box,score,label in zip(z['boxes'].detach().cpu().tolist(),z['scores'].detach().cpu().tolist(),z['labels'].detach().cpu().tolist()):
    if label!=1 or not 0<=score<=1 or not math.isfinite(score) or not all(math.isfinite(x) for x in box):continue
    l,t,r,b=box;bb=[max(0,int(math.floor(l))),max(0,int(math.floor(t))),min(w,int(math.ceil(r))),min(h,int(math.ceil(b)))]
    if bb[0]>=bb[2] or bb[1]>=bb[3]:continue
    out.append(dict(bbox=bb,score=round(float(score),8)))
 return out
def verify_model_split(meta,rec,receipt):
 if meta['dataset_manifest_sha256']!=rec['dataset_manifest_sha256'] or meta['split_receipt_sha256']!=sha(receipt) or meta['train_split_sha256']!=rec['splits']['train']['sha256']:raise ValueError('model/split receipt mismatch')
def evaluate_rows(split,receipt,root,part,folder,device,threads):
 doc,co,rec=load_split(split,receipt,root,part);torch,m,meta=load_model(folder,device,threads);verify_model_split(meta,rec,receipt);rows=[];times=[]
 # Warm using first source but do not include it in timing; count each source only once.
 src=doc['sources'][0];x,size,digest=read_tensor(root/src['file'],src['sha256'],torch);prediction(torch,m,x,size,device)
 for r in doc['sources']:
    st=time.perf_counter();x,size,digest=read_tensor(root/r['file'],r['sha256'],torch);pp=prediction(torch,m,x,size,device);json.dumps(pp,allow_nan=False);times.append((time.perf_counter()-st)*1000)
    gt=[dict(bbox=v['bbox_xyxy_px'],zone=v['zone_hint'],kind=v['kind'],visibility=v['visibility']) for v in r['bodies']]
    rows.append(dict(scene=r['scene'],predictions=pp,targets=gt))
 timing=dict(warmed_frames=len(rows),p50_ms=round(float(np.median(times)),2),p95_ms=round(float(np.percentile(times,95)),2),scope='file read, SHA, decode, tensor, model preprocess/infer/postprocess, candidate JSON serialization; excludes model initialization')
 return rows,timing,rec,meta
def calibrate(split,receipt,root,folder,out,device='cpu',threads=2):
 if out.exists():raise FileExistsError(out)
 rows,timing,rec,meta=evaluate_rows(split,receipt,root,'calibration',folder,device,threads);cut,measure=choose(rows)
 doc=dict(version='tft-body-calibration/1.0',checkpoint_sha256=meta['checkpoint_sha256'],dataset_manifest_sha256=rec['dataset_manifest_sha256'],receipt_sha256=sha(receipt),calibration_split_sha256=sha(split),selected_threshold=cut,scope=meta['scope'],evaluation_source_counts={k:rec['splits']['calibration'][k] for k in ('generated_frames','authorized_real_frames')},metrics=measure,timing=timing,note='Threshold selected on calibration only, score not calibrated probability; no locked test seen.')
 dump(out,doc);return doc
def calibration(folder,calib,meta):
 q=json.loads(calib.read_text());cut=q.get('selected_threshold')
 if q.get('version')!='tft-body-calibration/1.0' or q.get('checkpoint_sha256')!=meta['checkpoint_sha256'] or q.get('dataset_manifest_sha256')!=meta['dataset_manifest_sha256'] or q.get('receipt_sha256')!=meta['split_receipt_sha256'] or type(cut) not in (float,int) or not 0<=cut<=1:raise ValueError('calibration/model mismatch')
 return q
def locked(split,receipt,root,folder,calib,out,device='cpu',threads=2):
 if out.exists():raise FileExistsError(out)
 # Verify calibration receipt before model sees any locked pixels/labels.
 meta=json.loads((folder/'metadata.json').read_text());q=calibration(folder,calib,meta);rec=json.loads(receipt.read_text())
 if q['receipt_sha256']!=sha(receipt) or q['calibration_split_sha256']!=rec['splits']['calibration']['sha256']:raise ValueError('calibration split seal mismatch')
 rows,timing,rec,meta=evaluate_rows(split,receipt,root,'locked_test',folder,device,threads)
 doc=dict(version='tft-body-locked-eval/1.0',checkpoint_sha256=meta['checkpoint_sha256'],calibration_sha256=sha(calib),locked_split_sha256=sha(split),dataset_manifest_sha256=rec['dataset_manifest_sha256'],split_policy=rec['split_policy'],scope=meta['scope'],evaluation_source_counts={k:rec['splits']['locked_test'][k] for k in ('generated_frames','authorized_real_frames')},threshold=q['selected_threshold'],metrics=at_threshold(rows,q['selected_threshold']),ap50=ap(rows,.5),ap75=ap(rows,.75),timing=timing,note='Exhaustive source-reviewed geometry only, no identity, deployment or complete gameplay accuracy. Source groups sealed. Do not tune using locked results.')
 dump(out,doc);return doc
def infer(frame,expected,folder,calib,scene,device='cpu',threads=2):
 raw=frame.read_bytes();digest=hashlib.sha256(raw).hexdigest()
 if digest!=expected:raise ValueError('caller source hash mismatch')
 with Image.open(io.BytesIO(raw)) as im:size=list(im.size)
 out=dict(source_sha256=digest,frame_size=size,coordinates='source_pixel_xyxy_half_open',scene_argument=scene,candidates=[],canonical_state=None,state_write=False,row_or_inventory_count=None)
 if scene!='board_verified':return out
 torch,m,meta=load_model(folder,device,threads);q=calibration(folder,calib,meta);x,size,digest=read_tensor(frame,expected,torch)
 for v in prediction(torch,m,x,size,device):
    if v['score']>=q['selected_threshold']:
       out['candidates'].append(dict(bbox_xyxy_px=v['bbox'],rank_score=v['score'],score_semantics='model_score_calibration_threshold_not_probability',status='unreviewed_candidate',identity=None,owner=None,cell=None,occupancy='unknown',foot_contact_observed=False))
 return out
def cli():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='op',required=True)
 for op in ('train','calibrate','locked'):
    z=sub.add_parser(op);z.add_argument('split',type=Path);z.add_argument('receipt',type=Path);z.add_argument('source_root',type=Path);z.add_argument('model_folder',type=Path);z.add_argument('--device',default='cpu',choices=['cpu','cuda']);z.add_argument('--threads',type=int,default=2)
    if op=='train':
       z.add_argument('--epochs',type=int,default=10);z.add_argument('--batch-size',type=int,default=2);z.add_argument('--lr',type=float,default=.001);z.add_argument('--seed',type=int,default=20261230);z.add_argument('--min-size',type=int,default=640);z.add_argument('--max-size',type=int,default=1280);z.add_argument('--rpn-pre',type=int,default=1000);z.add_argument('--rpn-post',type=int,default=300);z.add_argument('--max-detections',type=int,default=100);z.add_argument('--max-steps',type=int);z.add_argument('--init-checkpoint',type=Path);z.add_argument('--init-sha');z.add_argument('--init-license')
    else:z.add_argument('out',type=Path)
    if op=='locked':z.add_argument('--calibration',type=Path,required=True)
 z=sub.add_parser('infer');z.add_argument('frame',type=Path);z.add_argument('source_sha256');z.add_argument('model_folder',type=Path);z.add_argument('calibration',type=Path);z.add_argument('--scene',choices=['unknown','board_verified'],default='unknown');z.add_argument('--device',default='cpu',choices=['cpu','cuda']);z.add_argument('--threads',type=int,default=2);z.add_argument('--allow-private-output',action='store_true')
 a=p.parse_args()
 if a.op=='train':
    cfg=dict(min_size=a.min_size,max_size=a.max_size,rpn_pre=a.rpn_pre,rpn_post=a.rpn_post,max_detections=a.max_detections)
    q=train(a.split,a.receipt,a.source_root,a.model_folder,cfg,epochs=a.epochs,batch_size=a.batch_size,device=a.device,threads=a.threads,seed=a.seed,lr=a.lr,max_steps=a.max_steps,init_checkpoint=a.init_checkpoint,init_sha=a.init_sha,init_license=a.init_license)
 elif a.op=='calibrate':q=calibrate(a.split,a.receipt,a.source_root,a.model_folder,a.out,a.device,a.threads)
 elif a.op=='locked':q=locked(a.split,a.receipt,a.source_root,a.model_folder,a.calibration,a.out,a.device,a.threads)
 else:
    if not a.allow_private_output:p.error('real source candidate output is private')
    q=infer(a.frame,a.source_sha256,a.model_folder,a.calibration,a.scene,a.device,a.threads)
 print(json.dumps(q,indent=2,allow_nan=False))
if __name__=='__main__':cli()
