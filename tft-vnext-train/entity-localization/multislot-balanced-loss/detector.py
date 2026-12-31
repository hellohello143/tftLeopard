"""Source-owner-supervised visible-body detector. No live state or semantic identities."""
import argparse,hashlib,io,json,math,os,platform,sys,time
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'supervised-body-detector-v2'))
sys.path.insert(0,str(P.parent/'supervised-center-multislot'))
from prepare import load_split,sha,dump,read_json,read_bounded,file_under,source_image
from metrics import at_threshold,ap,choose
def backend():
 # Support a user's explicitly prepared compatible venv or the locally installed private dependency dir.
 for q in (P/'private/torch-deps',P.parent/'supervised-body-detector/private/torch-deps'):
    if q.is_dir():sys.path.append(str(q))
 import torch,torchvision
 if torch.__version__.split('+')[0]!='2.6.0' or torchvision.__version__.split('+')[0]!='0.21.0':raise ValueError('pin torch 2.6.0 and torchvision 0.21.0')
 return torch,torchvision
ARCH='tft-center-fusion-stride8-4slot-balanced-negative/1.0'
def descriptor():
 return dict(name=ARCH,stride=8,channels=dict(s2=16,s4=24,s8=48,s16=64,projection=32,fusion=48),output_channels=dict(center_logits=4,offset_logits=8,log_size=8),slots_per_cell=4,slot_order='center_y_x_then_bbox',source_raster='native_pad16_no_resize',collision_policy='reject_duplicate_or_overflow_entire_source',training_loss_profile='negative_slot_focal_weight_1_over_4',loss_code_sha256=sha(P/'slot_loss.py'),source_code_sha256=sha(P.parent/'supervised-center-multislot'/'multislot_head.py'),shared_feature_source_sha256=sha(P.parent/'supervised-center-head'/'center_head.py'))
def profile_sha():
 return hashlib.sha256(json.dumps(descriptor(),sort_keys=True,separators=(',',':')).encode()).hexdigest()
def verify_metadata(meta):
 if meta.get('version')!='tft-body-supervised-center-multislot-balanced-loss/1.0' or meta.get('architecture')!=ARCH or meta.get('head_descriptor')!=descriptor() or meta.get('head_descriptor_sha256')!=profile_sha():raise ValueError('detector architecture metadata incompatible')
 if meta.get('dataset_scope')!='generated_only' or meta.get('scope')!='generated_smoke_only':raise ValueError('multislot prototype generated-only')
 if meta.get('initialization')!='random_no_download' or meta.get('initialization_sha256') is not None or meta.get('initialization_license_reference') is not None:raise ValueError('external initialization forbidden')
def build(cfg,classes=2):
 torch,_=backend()
 from multislot_head import MultiSlotHead
 if classes!=2 or set(cfg)!={'max_source_side','max_detections'} or type(cfg['max_source_side']) is not int or not 64<=cfg['max_source_side']<=2048 or type(cfg['max_detections']) is not int or not 1<=cfg['max_detections']<=300:raise ValueError('invalid native model config')
 m=MultiSlotHead();m.max_source_side=cfg['max_source_side'];m.max_detections=cfg['max_detections'];return m
def input_tensor(m,x):
 from multislot_head import pad_input
 if max(x.shape[1:])>m.max_source_side:raise ValueError('source native raster exceeds configured side limit')
 return pad_input(x)
def configure(seed,device,threads):
 torch,_=backend();torch.manual_seed(seed)
 if not 1<=threads<=32:raise ValueError('threads must be in [1,32]')
 torch.set_num_threads(threads)
 if device=='cuda' and not torch.cuda.is_available():raise ValueError('CUDA unavailable')
 if device not in ('cpu','cuda'):raise ValueError('device must be cpu or cuda')
 if device=='cuda':torch.cuda.manual_seed_all(seed);torch.backends.cudnn.benchmark=False
 return torch
def hardware(torch,device,threads):
 h=dict(platform=platform.system(),machine=platform.machine(),python=platform.python_version(),torch=torch.__version__,threads=threads,device=device,logical_cpu_count=os.cpu_count())
 if device=='cuda':
    x=torch.cuda.get_device_properties(torch.cuda.current_device());h.update(accelerator=x.name,accelerator_memory_bytes=x.total_memory)
 else:
    try:
       p=Path('/proc/cpuinfo')
       if p.is_file():
          v=next((line.split(':',1)[1].strip() for line in p.read_text().splitlines() if line.startswith('model name') and ':' in line),None)
          if v:h['cpu_model']=v
    except OSError:pass
 return h
def read_tensor(path,expected,torch):
 raw,im,digest=source_image(path,expected);rgb=np.asarray(im,dtype=np.float32)/255
 return torch.from_numpy(rgb).permute(2,0,1).contiguous(),[rgb.shape[1],rgb.shape[0]],digest
def state_from_file(path,digest,torch):
 raw=read_bounded(path,512*1024*1024)
 if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('checkpoint bytes mismatch')
 v=torch.load(io.BytesIO(raw),map_location='cpu',weights_only=True)
 if type(v) not in (dict,) and not hasattr(v,'items'):raise ValueError('plain tensor state dict required')
 if not v or len(v)>10000 or not all(isinstance(k,str) and torch.is_tensor(t) for k,t in v.items()):raise ValueError('tensor-only checkpoint required')
 if sum(t.numel()*t.element_size() for t in v.values())>512*1024*1024:raise ValueError('checkpoint tensor payload too large')
 return v
def save_state(model,path,torch):
 if path.exists():raise FileExistsError(path)
 tmp=path.with_suffix(path.suffix+'.tmp')
 if tmp.exists():raise FileExistsError(tmp)
 torch.save(model.state_dict(),tmp);os.replace(tmp,path);return sha(path)
def train(split,receipt,source_root,out,cfg,*,receipt_sha,epochs=10,batch_size=2,device='cpu',threads=2,seed=20261230,lr=.001,max_steps=None,init_checkpoint=None,init_sha=None,init_license=None):
 if init_checkpoint is not None or init_sha is not None or init_license is not None:raise ValueError('center-head requires new random initialization')
 if out.exists():raise FileExistsError(out)
 if not 1<=epochs<=1000 or not 1<=batch_size<=16 or not 0<lr<=.1:raise ValueError('training config out of range')
 if max_steps is not None and max_steps<1:raise ValueError('max steps must be positive')
 gate,_=read_json(receipt,receipt_sha)
 if gate.get('dataset_scope')!='generated_only':raise ValueError('multislot prototype generated-only; real training forbidden')
 doc,co,rec,receipt_digest,split_digest=load_split(split,receipt,source_root,'train',receipt_sha);torch=configure(seed,device,threads);_,tv=backend()
 from multislot_head import targets as encode
 from slot_loss import loss_for
 m=build(cfg,2)
 m=m.to(device);m.train();opt=torch.optim.AdamW(m.parameters(),lr=lr,weight_decay=.0001);rng=np.random.default_rng(seed)
 ann={i['id']:[] for i in co['images']}
 for z in co['annotations']:
    if z.get('iscrowd') or z.get('ignore'):raise ValueError('training backend does not support ignored regions')
    l,t,w,h=z['bbox'];ann[z['image_id']].append([l,t,l+w,t+h])
 if not any(ann.values()):raise ValueError('training requires visible body positives')
 # Collision/source-size preflight for the whole authorized sealed training split, before creating artifacts.
 for im in co['images']:
    w,h=im['width'],im['height']
    if max(w,h)>m.max_source_side:raise ValueError('training source exceeds native side limit')
    encode(ann[im['id']],h,w,(h+15)//16*2,(w+15)//16*2)
 out.mkdir(parents=True);losses=[];st=time.perf_counter()
 for ep in range(epochs):
    order=rng.permutation(len(co['images'])).tolist()
    for k in range(0,len(order),batch_size):
       x=[];targets=[]
       for ix in order[k:k+batch_size]:
          im=co['images'][ix];tensor,size,digest=read_tensor(file_under(source_root,im['file_name']),im['source_sha256'],torch)
          if size!=[im['width'],im['height']]:raise ValueError('source dimensions changed')
          x.append(tensor.to(device));targets.append(ann[im['id']])
       opt.zero_grad(set_to_none=True);losses_step=[]
       for tensor,boxes in zip(x,targets):
          parts=m(input_tensor(m,tensor));h,w=tensor.shape[1:];fh,fw=parts['center_logits'].shape[-2:]
          tar=encode(boxes,h,w,fh,fw,device);losses_step.append(sum(loss_for(parts,tar).values()))
       loss=sum(losses_step)/len(losses_step)
       if not bool(torch.isfinite(loss)):raise ValueError('nonfinite loss, stop')
       loss.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),10.0);opt.step();losses.append(float(loss.detach().cpu()))
       if max_steps is not None and len(losses)>=max_steps:break
    if max_steps is not None and len(losses)>=max_steps:break
 elapsed=time.perf_counter()-st;ck=out/'detector-state.pt';digest=save_state(m,ck,torch)
 meta=dict(version='tft-body-supervised-center-multislot-balanced-loss/1.0',architecture=ARCH,head_descriptor=descriptor(),head_descriptor_sha256=profile_sha(),config=cfg,checkpoint_sha256=digest,train_split_sha256=split_digest,dataset_manifest_sha256=rec['dataset_manifest_sha256'],split_receipt_sha256=receipt_digest,split_policy=rec['split_policy'],dataset_scope=rec['dataset_scope'],scope='generated_smoke_only' if all(z['rights']['basis']=='generated_original' for z in doc['sources']) else 'private_authorized_supervised_training',train_frames=len(co['images']),training_steps=len(losses),finite_losses=True,last_loss=losses[-1],train_seconds=round(elapsed,2),seed=seed,epochs_requested=epochs,lr=lr,batch_size=batch_size,device=device,threads=threads,hardware=hardware(torch,device,threads),seed_scope='torch and NumPy fixed seeds; CPU repeated smoke exact; CUDA nondeterminism not excluded',initialization='random_no_download' if init_checkpoint is None else 'local_license_reviewed_91_class_detector',initialization_sha256=init_sha,initialization_license_reference=init_license)
 dump(out/'metadata.json',meta);return meta
def load_model(folder,device,threads,metadata_sha):
 if not metadata_sha:raise ValueError('pinned model metadata SHA required')
 meta,md=read_json(folder/'metadata.json',metadata_sha)
 verify_metadata(meta)
 torch=configure(meta['seed'],device,threads);m=build(meta['config'],2);m.load_state_dict(state_from_file(folder/'detector-state.pt',meta['checkpoint_sha256'],torch),strict=True);m.to(device).eval();return torch,m,meta
def prediction(torch,m,tensor,size,device):
 from multislot_head import decode
 with torch.inference_mode():z=m(input_tensor(m,tensor.to(device)));out=decode(z,size[1],size[0],m.max_detections)
 if device=='cuda':torch.cuda.synchronize()
 return out
def verify_model_split(meta,rec,receipt_digest):
 if meta['dataset_manifest_sha256']!=rec['dataset_manifest_sha256'] or meta['split_receipt_sha256']!=receipt_digest or meta['train_split_sha256']!=rec['splits']['train']['sha256']:raise ValueError('model/split receipt mismatch')
def evaluate_rows(split,receipt,root,part,folder,device,threads,metadata_sha):
 meta,_=read_json(folder/'metadata.json',metadata_sha);verify_metadata(meta);rd=meta['split_receipt_sha256'];doc,co,rec,receipt_digest,split_digest=load_split(split,receipt,root,part,rd);torch,m,meta=load_model(folder,device,threads,metadata_sha);verify_model_split(meta,rec,receipt_digest);rows=[];times=[]
 # Warm using first source but do not include it in timing; count each source only once.
 src=doc['sources'][0];x,size,digest=read_tensor(file_under(root,src['file']),src['sha256'],torch);prediction(torch,m,x,size,device)
 for r in doc['sources']:
    st=time.perf_counter();x,size,digest=read_tensor(file_under(root,r['file']),r['sha256'],torch);pp=prediction(torch,m,x,size,device);json.dumps(pp,allow_nan=False);times.append((time.perf_counter()-st)*1000)
    gt=[dict(bbox=v['bbox_xyxy_px'],zone=v['zone_hint'],kind=v['kind'],visibility=v['visibility']) for v in r['bodies']]
    rows.append(dict(scene=r['scene'],predictions=pp,targets=gt))
 timing=dict(warmed_frames=len(rows),warmup_calls=1,hardware=hardware(torch,device,threads),batch_size=1,p50_ms=round(float(np.median(times)),2),p95_ms=round(float(np.percentile(times,95)),2),scope='file read, SHA, decode, tensor, model preprocess/infer/postprocess, candidate JSON serialization; excludes model initialization')
 return rows,timing,rec,meta,receipt_digest,split_digest
def calibrate(split,receipt,root,folder,out,metadata_sha,device='cpu',threads=2):
 if out.exists():raise FileExistsError(out)
 rows,timing,rec,meta,receipt_digest,split_digest=evaluate_rows(split,receipt,root,'calibration',folder,device,threads,metadata_sha);cut,measure=choose(rows)
 status='calibrated_candidate_threshold' if measure['tp']>0 else 'no_valid_detection_threshold'
 doc=dict(version='tft-body-center-multislot-balanced-loss-calibration/1.0',head_descriptor_sha256=meta['head_descriptor_sha256'],checkpoint_sha256=meta['checkpoint_sha256'],dataset_manifest_sha256=rec['dataset_manifest_sha256'],receipt_sha256=receipt_digest,calibration_split_sha256=split_digest,model_metadata_sha256=metadata_sha,operating_status=status,selected_threshold=cut,scope=meta['scope'],evaluation_source_counts={k:rec['splits']['calibration'][k] for k in ('generated_frames','authorized_real_frames')},metrics=measure,timing=timing,note='Threshold selected on calibration only, score not calibrated probability; no locked test seen.')
 dump(out,doc);return doc
def calibration(folder,calib,meta,metadata_sha,calibration_sha):
 if not metadata_sha or not calibration_sha:raise ValueError('pinned model metadata and calibration SHA required')
 verify_metadata(meta);q,qd=read_json(calib,calibration_sha);cut=q.get('selected_threshold')
 if q.get('version')!='tft-body-center-multislot-balanced-loss-calibration/1.0' or q.get('head_descriptor_sha256')!=meta['head_descriptor_sha256'] or q.get('checkpoint_sha256')!=meta['checkpoint_sha256'] or q.get('dataset_manifest_sha256')!=meta['dataset_manifest_sha256'] or q.get('receipt_sha256')!=meta['split_receipt_sha256'] or q.get('model_metadata_sha256')!=metadata_sha or q.get('operating_status') not in ('calibrated_candidate_threshold','no_valid_detection_threshold') or type(cut) not in (float,int) or not 0<=cut<=1:raise ValueError('calibration/model mismatch')
 return q
def locked(split,receipt,root,folder,calib,out,metadata_sha,calibration_sha,device='cpu',threads=2):
 if out.exists():raise FileExistsError(out)
 # Verify calibration receipt before model sees any locked pixels/labels.
 meta,_=read_json(folder/'metadata.json',metadata_sha);q=calibration(folder,calib,meta,metadata_sha,calibration_sha);rec,receipt_digest=read_json(receipt,meta['split_receipt_sha256'])
 if q['operating_status']=='no_valid_detection_threshold' and not (meta['scope']=='generated_smoke_only' and rec.get('dataset_scope')=='generated_only'):raise ValueError('calibration found no true detection; preserve locked test until improved on train/calibration')
 if q['receipt_sha256']!=receipt_digest or q['calibration_split_sha256']!=rec['splits']['calibration']['sha256']:raise ValueError('calibration split seal mismatch')
 rows,timing,rec,meta,receipt_digest,split_digest=evaluate_rows(split,receipt,root,'locked_test',folder,device,threads,metadata_sha)
 doc=dict(version='tft-body-center-multislot-balanced-loss-locked-eval/1.0',head_descriptor_sha256=meta['head_descriptor_sha256'],checkpoint_sha256=meta['checkpoint_sha256'],calibration_sha256=calibration_sha,model_metadata_sha256=metadata_sha,locked_split_sha256=split_digest,dataset_manifest_sha256=rec['dataset_manifest_sha256'],split_policy=rec['split_policy'],dataset_scope=rec['dataset_scope'],scope=meta['scope'],evaluation_source_counts={k:rec['splits']['locked_test'][k] for k in ('generated_frames','authorized_real_frames')},threshold=q['selected_threshold'],metrics=at_threshold(rows,q['selected_threshold']),ap50=ap(rows,.5),ap75=ap(rows,.75),timing=timing,note='Exhaustive source-reviewed geometry only, no identity, deployment or complete gameplay accuracy. Source groups sealed. Do not tune using locked results.')
 dump(out,doc);return doc
def infer(frame,expected,folder,calib,scene,metadata_sha=None,calibration_sha=None,device='cpu',threads=2):
 raw,im,digest=source_image(frame,expected);size=list(im.size)
 out=dict(source_sha256=digest,frame_size=size,coordinates='source_pixel_xyxy_half_open',scene_argument=scene,candidates=[],canonical_state=None,state_write=False,row_or_inventory_count=None)
 if scene!='board_verified':return out
 if not metadata_sha or not calibration_sha:raise ValueError('pinned model metadata and calibration digests required')
 meta,_=read_json(folder/'metadata.json',metadata_sha);q=calibration(folder,calib,meta,metadata_sha,calibration_sha)
 if q['operating_status']=='no_valid_detection_threshold':out['reason']='calibration_no_valid_threshold';return out
 torch,m,meta=load_model(folder,device,threads,metadata_sha);x=torch.from_numpy(np.asarray(im,dtype=np.float32)/255).permute(2,0,1).contiguous()
 for v in prediction(torch,m,x,size,device):
    if v['score']>=q['selected_threshold']:
       out['candidates'].append(dict(bbox_xyxy_px=v['bbox'],rank_score=v['score'],score_semantics='model_score_calibration_threshold_not_probability',status='unreviewed_candidate',identity=None,owner=None,cell=None,occupancy='unknown',foot_contact_observed=False))
 return out
def cli():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='op',required=True)
 for op in ('train','calibrate','locked'):
    z=sub.add_parser(op);z.add_argument('split',type=Path);z.add_argument('receipt',type=Path);z.add_argument('source_root',type=Path);z.add_argument('model_folder',type=Path);z.add_argument('--device',default='cpu',choices=['cpu','cuda']);z.add_argument('--threads',type=int,default=2)
    if op=='train':
       z.add_argument('--receipt-sha256',required=True);z.add_argument('--epochs',type=int,default=10);z.add_argument('--batch-size',type=int,default=2);z.add_argument('--lr',type=float,default=.001);z.add_argument('--seed',type=int,default=20261230);z.add_argument('--max-source-side',type=int,default=1280);z.add_argument('--max-detections',type=int,default=100);z.add_argument('--max-steps',type=int);z.add_argument('--init-checkpoint',type=Path);z.add_argument('--init-sha');z.add_argument('--init-license')
    else:z.add_argument('out',type=Path);z.add_argument('--model-metadata-sha256',required=True)
    if op=='locked':z.add_argument('--calibration',type=Path,required=True);z.add_argument('--calibration-sha256',required=True)
 z=sub.add_parser('infer');z.add_argument('frame',type=Path);z.add_argument('source_sha256');z.add_argument('model_folder',type=Path);z.add_argument('calibration',type=Path);z.add_argument('--scene',choices=['unknown','board_verified'],default='unknown');z.add_argument('--device',default='cpu',choices=['cpu','cuda']);z.add_argument('--threads',type=int,default=2);z.add_argument('--allow-private-output',action='store_true');z.add_argument('--model-metadata-sha256');z.add_argument('--calibration-sha256')
 a=p.parse_args()
 if a.op=='train':
    cfg=dict(max_source_side=a.max_source_side,max_detections=a.max_detections)
    q=train(a.split,a.receipt,a.source_root,a.model_folder,cfg,receipt_sha=a.receipt_sha256,epochs=a.epochs,batch_size=a.batch_size,device=a.device,threads=a.threads,seed=a.seed,lr=a.lr,max_steps=a.max_steps,init_checkpoint=a.init_checkpoint,init_sha=a.init_sha,init_license=a.init_license)
 elif a.op=='calibrate':q=calibrate(a.split,a.receipt,a.source_root,a.model_folder,a.out,a.model_metadata_sha256,a.device,a.threads)
 elif a.op=='locked':q=locked(a.split,a.receipt,a.source_root,a.model_folder,a.calibration,a.out,a.model_metadata_sha256,a.calibration_sha256,a.device,a.threads)
 else:
    if not a.allow_private_output:p.error('real source candidate output is private')
    q=infer(a.frame,a.source_sha256,a.model_folder,a.calibration,a.scene,a.model_metadata_sha256,a.calibration_sha256,a.device,a.threads)
 print(json.dumps(q,indent=2,allow_nan=False))
if __name__=='__main__':cli()
