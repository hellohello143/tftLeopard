"""Source-sealed three-arm supervised comparison orchestration, default generated-only dry plan."""
import argparse, hashlib, json, math, subprocess, sys
from pathlib import Path
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'supervised-body-detector-v2'))
from prepare import read_json,sha,dump,load_split
ARMS={
 'original_anchor':('supervised-body-anchor-ablation','original'),
 'compact_anchor':('supervised-body-anchor-ablation','compact_level_half_octave'),
 'center_stride8':('supervised-center-head',None)
}
PARTS=('train','calibration','locked_test')
FILES=('supervised-body-anchor-ablation/detector.py','supervised-body-anchor-ablation/anchor_profile.py','supervised-center-head/detector.py','supervised-center-head/center_head.py','supervised-body-detector-v2/detector.py','supervised-body-detector-v2/prepare.py','supervised-body-detector-v2/metrics.py','body-training-contract-v2/contract.py')
def require(x,msg):
    if not x:raise ValueError(msg)
def code_hashes():
    return {name:sha(E/name) for name in FILES}
def receipt(path,digest):
    require(digest,'independent steward receipt digest required')
    r,rd=read_json(path,digest)
    require(r.get('version')=='tft-body-sealed-split/2.0' and r.get('training_backend')=='torchvision_fasterrcnn_no_ignored_regions','invalid source-seal receipt')
    require(r.get('dataset_scope') in ('generated_only','authorized_real_evaluation'),'invalid dataset scope')
    require(r.get('split_policy') in ('creator_disjoint','within_creator_match_disjoint'),'invalid split policy')
    for part in PARTS:
        s=r.get('splits',{}).get(part,{});require(all(type(s.get(k)) is int and s[k]>=0 for k in ('frames','bodies','negative_frames','generated_frames','authorized_real_frames')),'invalid sealed counts')
        require(s['frames']>0 and s['bodies']>0 and s['negative_frames']>0 and s['frames']==s['generated_frames']+s['authorized_real_frames'],'split lacks positives or explicit negatives')
        require(isinstance(s.get('sha256'),str) and len(s['sha256'])==64,'split digest missing')
        if r['dataset_scope']=='generated_only':require(s['authorized_real_frames']==0,'generated seal mismatch')
        else:require(s['authorized_real_frames']>0 and (part=='train' or s['generated_frames']==0),'real split constraints fail')
    return r,rd
def fixed_setup(scope):
    if scope=='generated_only':return dict(seeds=[20261231],updates=1,batch_size=2,lr=.001,anchor_min_size=128,anchor_max_size=192,center_max_source_side=192,rpn_pre=100,rpn_post=40,max_detections=30)
    return dict(seeds=[20261231,20270101,20270102],updates=1000,batch_size=2,lr=.001,anchor_min_size=640,anchor_max_size=1280,center_max_source_side=1280,rpn_pre=1000,rpn_post=300,max_detections=100)
def freeze(split_dir,source_root,receipt_sha,run_root,output,device='cpu',threads=2,allow_real=False):
    split_dir=split_dir.resolve();source_root=source_root.resolve();run_root=run_root.resolve()
    require(device in ('cpu','cuda') and type(threads) is int and 1<=threads<=32,'invalid hardware')
    require(not run_root.exists(),'fresh comparison output required')
    r,rd=receipt(split_dir/'receipt.json',receipt_sha);scope=r['dataset_scope']
    require(scope=='generated_only' or allow_real,'authorized real comparison requires explicit opt-in at freeze')
    setup=fixed_setup(scope);setup['epochs']=math.ceil(setup['updates']/math.ceil(r['splits']['train']['frames']/setup['batch_size']))
    # Locked labels/pixels intentionally unopened; steward receipt binds their digest.
    d=dict(version='tft-three-arm-protocol/1.0',split_dir=str(split_dir),source_root=str(source_root),run_root=str(run_root),receipt_sha256=rd,dataset_manifest_sha256=r['dataset_manifest_sha256'],split_policy=r['split_policy'],dataset_scope=scope,split_sha256={k:r['splits'][k]['sha256'] for k in PARTS},split_counts=r['splits'],code_sha256=code_hashes(),orchestrator_sha256=sha(Path(__file__)),hardware=dict(device=device,threads=threads),setup=setup,arms={k:{'folder':f,'anchor_profile':p} for k,(f,p) in ARMS.items()},locked_policy='all predeclared arms and seeds only after full calibration barrier; if any authorized-real arm has no valid threshold, preserve entire lock; no model selection/tuning on locked results',resource_policy='measure timing separately from accuracy; architecture resampling differs; equal updates and detection caps, not equal FLOPs')
    dump(output,d);return d
def checked_plan(path,expected,allow_real=False):
    require(expected,'pinned comparison-plan digest required');p,pd=read_json(path,expected)
    require(p.get('version')=='tft-three-arm-protocol/1.0' and p.get('code_sha256')==code_hashes() and p.get('orchestrator_sha256')==sha(Path(__file__)),'comparison code/plan mismatch')
    sp=Path(p['split_dir']);r,rd=receipt(sp/'receipt.json',p['receipt_sha256']);scope=r['dataset_scope']
    require(scope=='generated_only' or allow_real,'authorized real execution requires explicit opt-in')
    require(p['dataset_manifest_sha256']==r['dataset_manifest_sha256'] and p['dataset_scope']==scope and p['split_policy']==r['split_policy'] and p['split_sha256']=={k:r['splits'][k]['sha256'] for k in PARTS} and p['split_counts']==r['splits'],'data receipt/plan mismatch')
    setup=fixed_setup(scope);setup['epochs']=math.ceil(setup['updates']/math.ceil(r['splits']['train']['frames']/setup['batch_size']))
    require(p['setup']==setup and p['arms']=={k:{'folder':f,'anchor_profile':q} for k,(f,q) in ARMS.items()},'comparison setup not frozen')
    hw=p['hardware'];require(hw['device'] in ('cpu','cuda') and type(hw['threads']) is int and 1<=hw['threads']<=32,'invalid hardware')
    return p,pd
def run_dir(p,arm,seed):return Path(p['run_root'])/f'{arm}-{seed}'
def command(p,arm,seed,op,md=None,cd=None):
    folder,profile=ARMS[arm];sp=Path(p['split_dir']);root=p['source_root'];out=run_dir(p,arm,seed);hw=p['hardware'];c=p['setup']
    split='train' if op=='train' else 'calibration' if op=='calibrate' else 'locked_test'
    cmd=[sys.executable,str(E/folder/'detector.py'),op,str(sp/(split+'.json')),str(sp/'receipt.json'),root,str(out/'model'),'--device',hw['device'],'--threads',str(hw['threads'])]
    if op=='train':
        cmd+=['--receipt-sha256',p['receipt_sha256'],'--epochs',str(c['epochs']),'--batch-size',str(c['batch_size']),'--max-steps',str(c['updates']),'--seed',str(seed),'--lr',str(c['lr']),'--max-detections',str(c['max_detections'])]
        if profile is None:cmd+=['--max-source-side',str(c['center_max_source_side'])]
        else:cmd+=['--anchor-profile',profile,'--min-size',str(c['anchor_min_size']),'--max-size',str(c['anchor_max_size']),'--rpn-pre',str(c['rpn_pre']),'--rpn-post',str(c['rpn_post'])]
    elif op=='calibrate':cmd+=[str(out/'calibration.json'),'--model-metadata-sha256',md]
    elif op=='locked':cmd+=[str(out/'locked.json'),'--model-metadata-sha256',md,'--calibration',str(out/'calibration.json'),'--calibration-sha256',cd]
    else:raise ValueError('invalid operation')
    return cmd
def call(cmd,log):
    with log.open('x') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def arms_in_order(p):
    arms=list(ARMS)
    for i,seed in enumerate(p['setup']['seeds']):
        for arm in arms[i%3:]+arms[:i%3]:yield arm,seed
def verify_model(p,arm,seed):
    root=run_dir(p,arm,seed);meta,md=read_json(root/'model/metadata.json');c=p['setup']
    require(meta.get('seed')==seed and meta.get('training_steps')==c['updates'] and meta.get('batch_size')==c['batch_size'] and meta.get('lr')==c['lr'] and meta.get('finite_losses') is True and meta.get('dataset_manifest_sha256')==p['dataset_manifest_sha256'] and meta.get('split_receipt_sha256')==p['receipt_sha256'] and meta.get('train_split_sha256')==p['split_sha256']['train'] and meta.get('initialization')=='random_no_download','trained arm data/update metadata mismatch')
    require(meta.get('device')==p['hardware']['device'] and meta.get('threads')==p['hardware']['threads'],'training hardware mismatch')
    if arm=='center_stride8':
        require(meta.get('architecture')=='tft-center-fusion-stride8/1.0' and meta.get('config')==dict(max_source_side=c['center_max_source_side'],max_detections=c['max_detections']),'center architecture mismatch')
        profile=meta.get('head_descriptor_sha256')
    else:
        require(meta.get('architecture')=='torchvision_fasterrcnn_mobilenet_v3_large_fpn_anchor_ablation' and meta.get('config')==dict(anchor_profile=ARMS[arm][1],min_size=c['anchor_min_size'],max_size=c['anchor_max_size'],rpn_pre=c['rpn_pre'],rpn_post=c['rpn_post'],max_detections=c['max_detections']) and meta.get('anchor_profile',{}).get('name')==ARMS[arm][1],'anchor architecture mismatch')
        profile=meta.get('anchor_profile_sha256')
    require(profile and sha(root/'model/detector-state.pt')==meta.get('checkpoint_sha256'),'model profile/checkpoint mismatch')
    return meta,md,profile
def verify_calibration(p,arm,seed):
    meta,md,profile=verify_model(p,arm,seed);out=run_dir(p,arm,seed);q,cd=read_json(out/'calibration.json')
    field='head_descriptor_sha256' if arm=='center_stride8' else 'anchor_profile_sha256'
    require(q.get(field)==profile and q.get('checkpoint_sha256')==meta['checkpoint_sha256'] and q.get('dataset_manifest_sha256')==p['dataset_manifest_sha256'] and q.get('receipt_sha256')==p['receipt_sha256'] and q.get('calibration_split_sha256')==p['split_sha256']['calibration'] and q.get('model_metadata_sha256')==md,'calibration binding mismatch')
    status=q.get('operating_status');require(status in ('calibrated_candidate_threshold','no_valid_detection_threshold'),'invalid operating status')
    cut=q.get('selected_threshold');require(type(cut) in (int,float) and 0<=cut<=1,'invalid pinned threshold')
    return dict(arm=arm,seed=seed,model_metadata_sha256=md,checkpoint_sha256=meta['checkpoint_sha256'],profile_sha256=profile,calibration_sha256=cd,status=status,threshold=cut)
def barrier(p,pd,rows):
    require([(z['arm'],z['seed']) for z in rows]==list(arms_in_order(p)),'incomplete predeclared arm set')
    allowed=p['dataset_scope']=='generated_only' or all(z['status']=='calibrated_candidate_threshold' for z in rows)
    return dict(version='tft-three-arm-calibration-barrier/1.0',plan_sha256=pd,receipt_sha256=p['receipt_sha256'],dataset_scope=p['dataset_scope'],arms=rows,locked_allowed=allowed)
def train_calibrate(plan,expected,allow_real=False):
    p,pd=checked_plan(plan,expected,allow_real);sp=Path(p['split_dir']);src=Path(p['source_root']);root=Path(p['run_root'])
    # Full authoritative train/calibration admission, never open the locked split here.
    for part in ('train','calibration'):load_split(sp/(part+'.json'),sp/'receipt.json',src,part,p['receipt_sha256'])
    root.mkdir(parents=True,exist_ok=False);rows=[]
    for arm,seed in arms_in_order(p):
        out=run_dir(p,arm,seed);out.mkdir();call(command(p,arm,seed,'train'),out/'train.log');_,md,_=verify_model(p,arm,seed);call(command(p,arm,seed,'calibrate',md),out/'calibrate.log');rows.append(verify_calibration(p,arm,seed))
    b=barrier(p,pd,rows);dump(root/'calibration-barrier.json',b);return b
def locked(plan,expected,barrier_path,barrier_sha,allow_real=False):
    p,pd=checked_plan(plan,expected,allow_real);require(barrier_sha,'independent calibration barrier digest required')
    b,bd=read_json(barrier_path,barrier_sha);actual=barrier(p,pd,[verify_calibration(p,a,s) for a,s in arms_in_order(p)])
    require(actual==b and b['locked_allowed'],'full calibration barrier mismatch or real threshold gate failed; locked set remains unopened')
    for row in b['arms']:require(not (run_dir(p,row['arm'],row['seed'])/'locked.json').exists(),'locked results already exist')
    # Only now call all fixed locked evaluations; no result used to alter any model or threshold.
    results=[]
    for q in b['arms']:
        arm,seed=q['arm'],q['seed'];out=run_dir(p,arm,seed);call(command(p,arm,seed,'locked',q['model_metadata_sha256'],q['calibration_sha256']),out/'locked.log')
        r,rd=read_json(out/'locked.json');field='head_descriptor_sha256' if arm=='center_stride8' else 'anchor_profile_sha256'
        require(r.get(field)==q['profile_sha256'] and r.get('checkpoint_sha256')==q['checkpoint_sha256'] and r.get('model_metadata_sha256')==q['model_metadata_sha256'] and r.get('calibration_sha256')==q['calibration_sha256'] and r.get('locked_split_sha256')==p['split_sha256']['locked_test'] and r.get('threshold')==q['threshold'],'locked output receipt mismatch')
        results.append(dict(arm=arm,seed=seed,locked_receipt_sha256=rd,model_metadata_sha256=q['model_metadata_sha256'],profile_sha256=q['profile_sha256']))
    d=dict(version='tft-three-arm-locked-completion/1.0',plan_sha256=pd,barrier_sha256=bd,receipt_sha256=p['receipt_sha256'],dataset_scope=p['dataset_scope'],results=results,no_model_selection=True)
    dump(Path(p['run_root'])/'locked-completion.json',d);return d
def cli():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest='op',required=True)
    f=sub.add_parser('freeze')
    for k in ('split_dir','source_root','run_root','output'):f.add_argument(k,type=Path)
    f.add_argument('--receipt-sha256',required=True);f.add_argument('--device',choices=['cpu','cuda'],default='cpu');f.add_argument('--threads',type=int,default=2)
    for op in ('train-calibrate','locked'):
        z=sub.add_parser(op);z.add_argument('plan',type=Path);z.add_argument('--plan-sha256',required=True)
        if op=='locked':z.add_argument('barrier',type=Path);z.add_argument('--barrier-sha256',required=True)
    for z in sub.choices.values():z.add_argument('--allow-authorized-real',action='store_true');z.add_argument('--allow-private-output',action='store_true')
    q=a.parse_args()
    if not q.allow_private_output:a.error('private comparison workdir/receipts require explicit consent')
    if q.op=='freeze':d=freeze(q.split_dir,q.source_root,q.receipt_sha256,q.run_root,q.output,q.device,q.threads,q.allow_authorized_real)
    elif q.op=='train-calibrate':d=train_calibrate(q.plan,q.plan_sha256,q.allow_authorized_real)
    else:d=locked(q.plan,q.plan_sha256,q.barrier,q.barrier_sha256,q.allow_authorized_real)
    print(json.dumps({'operation':q.op,'dataset_scope':d['dataset_scope'],'status':'complete','accuracy_claim':False,'no_default_change':True}))
if __name__=='__main__':cli()
