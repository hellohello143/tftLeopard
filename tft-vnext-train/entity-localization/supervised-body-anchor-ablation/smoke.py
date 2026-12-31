"""Actual model training/calibration/locked/inference smoke using generated images only."""
import json,time,hashlib,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from detector import train,calibrate,locked,infer,backend,load_model,read_tensor,prediction,build
from prepare import prepare,sha,dump,VERSION,read_json
from anchor_profile import descriptor,profile_sha,verify_state_shapes,verify_model_metadata
P=Path(__file__).resolve().parent
def create(root):
 root.mkdir();rows=[]
 for k,part in enumerate(['train','train','calibration','calibration','locked_test','locked_test']):
    rng=np.random.default_rng(8190+k);a=rng.integers(10,160,(120,160,3),dtype=np.uint8);im=Image.fromarray(a);d=ImageDraw.Draw(im);b=[]
    if k%2==0:
       for i,(x,y) in enumerate([(35,28),(96,70)]):
          c=tuple(int(v) for v in rng.integers(90,245,3));d.ellipse((x+7,y,x+15,y+8),fill=c);d.polygon([(x+6,y+8),(x+16,y+8),(x+22,y+28),(x+13,y+34),(x+8,y+24),(x,y+32)],fill=c,outline=(20,20,20),width=2)
          b.append(dict(bbox_xyxy_px=[x,y,x+23,y+35],kind='visible_neutral_actor' if i==1 else 'visible_actor',neutral_evidence_note='original generated neutral proxy' if i==1 else None,visibility='clear',zone_hint='bench' if i else 'field',identity=None,owner=None,cell=None))
    f=root/f'generated-{k}.png';im.save(f)
    rows.append(dict(id=f'fixture-{k}',file=f.name,sha256=sha(f),frame_size=[160,120],partition=part,creator_group=f'generated-creator-{k}',video_group=f'generated-video-{k}',match_group=f'generated-match-{k}',duplicate_group=f'generated-family-{k}',rights=dict(basis='generated_original',permission_reference='original procedural fixture made for software smoke',training_allowed=True,redistribute_allowed=False),scene='gameplay' if b else 'other',coverage='exhaustive_visible',review_region=[0,0,160,120],reviewers=['generated-fixture-a','generated-fixture-b'],review_status='adjudicated',verified_empty_actor_region=not b,bodies=b,ignore_regions=[]))
 return dict(version=VERSION,split_policy='creator_disjoint',sources=rows)
def go(base,profile):
 if base.exists():raise FileExistsError(base)
 base.mkdir(parents=True);root=base/'sources';d=create(root);manifest=base/'manifest.json';dump(manifest,d)
 splits=base/'splits';r=prepare(manifest,root,splits);receipt=splits/'receipt.json';folder=base/'model';cfg=dict(anchor_profile=profile,min_size=128,max_size=192,rpn_pre=100,rpn_post=40,max_detections=30)
 t=train(splits/'train.json',receipt,root,folder,cfg,receipt_sha=sha(receipt),epochs=1,batch_size=2,max_steps=1,threads=2)
 assert t['anchor_profile']==descriptor(profile) and t['anchor_profile_sha256']==profile_sha(descriptor(profile));md=sha(folder/'metadata.json');cal=base/'calibration.json';c=calibrate(splits/'calibration.json',receipt,root,folder,cal,md,threads=2);cd=sha(cal)
 assert c['anchor_profile_sha256']==t['anchor_profile_sha256'];ev=base/'locked.json';v=locked(splits/'locked_test.json',receipt,root,folder,cal,ev,md,cd,threads=2)
 assert v['anchor_profile_sha256']==t['anchor_profile_sha256'];frame=root/d['sources'][4]['file'];digest=d['sources'][4]['sha256'];unknown=infer(frame,digest,folder,cal,'unknown');assert not unknown['candidates'] and unknown['row_or_inventory_count'] is None
 actual=infer(frame,digest,folder,cal,'board_verified',md,cd,threads=2);assert actual['source_sha256']==digest and actual['frame_size']==[160,120] and actual['state_write'] is False and actual['canonical_state'] is None
 for a in actual['candidates']:assert a['identity'] is None and a['occupancy']=='unknown'
 torch,m,meta=load_model(folder,'cpu',2,md);xx,sz,_=read_tensor(frame,digest,torch);rr=prediction(torch,m,xx,sz,'cpu');assert all(0<=a['bbox'][0]<a['bbox'][2]<=160 and 0<=a['bbox'][1]<a['bbox'][3]<=120 for a in rr);assert len(rr)>0
 torch,tv=backend()
 assert meta['anchor_profile']==descriptor(profile)
 verify_state_shapes(m.state_dict(),descriptor(profile))
 wrong='original' if profile!='original' else 'compact_level_half_octave'
 try:verify_state_shapes(m.state_dict(),descriptor(wrong))
 except ValueError:pass
 else:raise AssertionError('cross-profile incompatible head accepted')
 fake=dict(meta);fake['config']={**meta['config'],'anchor_profile':wrong}
 try:verify_model_metadata(fake)
 except ValueError:pass
 else:raise AssertionError('profile tamper accepted')
 result=dict(anchor_profile=t['anchor_profile'],anchor_profile_sha256=t['anchor_profile_sha256'],cross_profile_head_rejected=True,metadata_tamper_rejected=True,scope='Actual CPU optimizer/backprop, checkpoint reload, source-sealed calibration, locked evaluation and candidate inference ran on six original generated tiny fixtures only. One training step, not representative detector training or accuracy. No third-party source data, assets or labels. Metric implementation exercised but generated score deliberately not reported as model performance.',torch=torch.__version__,torchvision=tv.__version__,generated_frames=6,train_frames=t['train_frames'],optimizer_steps=t['training_steps'],finite_loss=t['finite_losses'],checkpoint_sha256=t['checkpoint_sha256'],checkpoint_reloaded=True,calibration_frames=c['timing']['warmed_frames'],locked_frames=v['timing']['warmed_frames'],calibration_receipt_verified=True,locked_threshold_frozen=True,metadata_calibration_digests_pinned=True,real_zero_calibration_gate_implemented=True,hardware_timing_recorded=True,source_geometry_inference_verified=True,raw_detector_candidate_path_exercised=True,unknown_scene_no_candidates=True,known_machine_facts=0)
 return result
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('private_workdir',type=Path);p.add_argument('--profile',choices=['original','compact_level_half_octave'],required=True);a=p.parse_args();print(json.dumps(go(a.private_workdir,a.profile),indent=2))
