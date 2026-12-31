"""Actual generated-only fixed loss comparison; unchanged decoder and equal learning budget."""
import argparse,hashlib,importlib.util,json,subprocess,sys,time
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'supervised-body-detector-v2'))
from prepare import sha,read_json,dump
from fixtures import create
ARMS={'original':E/'supervised-center-multislot','weighted':P}
SEED=20270102
def module(arm):
    q=ARMS[arm];sys.path.insert(0,str(q));rows=importlib.util.spec_from_file_location('loss_'+arm,q/'detector.py');m=importlib.util.module_from_spec(rows);rows.loader.exec_module(m);return m
def call(cmd,log):
    with log.open('x') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def train_calibrate(src,sp,folder,arm):
    folder.mkdir();root=folder/'model';base=[sys.executable,str(ARMS[arm]/'detector.py')];receipt=sp/'receipt.json';opts=['--threads','2','--device','cpu']
    call(base+['train',str(sp/'train.json'),str(receipt),str(src),str(root),'--receipt-sha256',sha(receipt),'--epochs','10','--batch-size','2','--max-steps','160','--lr','.001','--seed',str(SEED),'--max-source-side','1280','--max-detections','100']+opts,folder/'train.log')
    meta,md=read_json(root/'metadata.json');assert meta['training_steps']==160 and meta['seed']==SEED and meta['batch_size']==2 and meta['dataset_scope']=='generated_only' and meta['train_split_sha256']==sha(sp/'train.json') and meta['split_receipt_sha256']==sha(receipt)
    c=folder/'calibration.json';call(base+['calibrate',str(sp/'calibration.json'),str(receipt),str(src),str(root),str(c),'--model-metadata-sha256',md]+opts,folder/'calibrate.log')
    a,cd=read_json(c);assert a['model_metadata_sha256']==md and a['calibration_split_sha256']==sha(sp/'calibration.json') and a['head_descriptor_sha256']==meta['head_descriptor_sha256']
    return dict(metadata_sha256=md,calibration_sha256=cd,threshold=a['selected_threshold'],status=a['operating_status'],train_seconds=meta['train_seconds'])
def locked(src,sp,folder,arm,b):
    root=folder/'model';cal=folder/'calibration.json';assert sha(root/'metadata.json')==b['metadata_sha256'] and sha(cal)==b['calibration_sha256']
    res=folder/'locked.json'
    call([sys.executable,str(ARMS[arm]/'detector.py'),'locked',str(sp/'locked_test.json'),str(sp/'receipt.json'),str(src),str(root),str(res),'--model-metadata-sha256',b['metadata_sha256'],'--calibration',str(cal),'--calibration-sha256',b['calibration_sha256'],'--device','cpu','--threads','2'],folder/'locked.log')
    d,_=read_json(res);assert d['locked_split_sha256']==sha(sp/'locked_test.json') and d['threshold']==b['threshold'] and d['dataset_scope']=='generated_only'
    m=d['metrics'];return dict(threshold=b['threshold'],status=b['status'],train_seconds=b['train_seconds'],metrics=m,threshold_candidates=m['tp']+m['fp'],ap50=d['ap50'],ap75=d['ap75'])
def resource(base):
    models={}
    for arm in ARMS:
        m=module(arm);root=base/'common'/arm/'model';t,model,_=m.load_model(root,'cpu',2,sha(root/'metadata.json'));models[arm]=(m,t,model)
    result={}
    for w,h in ((1152,640),(1280,720)):
        t=models['original'][1];x=t.rand(3,h,w,generator=t.Generator().manual_seed(w+h+SEED));times={k:[] for k in ARMS};expected={}
        for k,(m,t,model) in models.items():assert tuple(m.input_tensor(model,x).shape[-2:])==(h,w)
        for rep in range(12):
            for arm in ('original','weighted') if rep%2==0 else ('weighted','original'):
                m,t,model=models[arm];start=time.perf_counter();q=m.prediction(t,model,x,[w,h],'cpu');dt=(time.perf_counter()-start)*1000
                if arm in expected:assert expected[arm]==q
                else:expected[arm]=q
                if rep>=2:times[arm].append(dt)
        result[f'{w}x{h}']={k:dict(p50_ms=round(float(np.median(v)),3),p95_ms=round(float(np.percentile(v,95)),3),timed_calls=len(v),candidates=len(expected[k])) for k,v in times.items()}
    return result
def run(base):
    for line in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=line.split(maxsplit=1);assert hashlib.sha256((P/path).read_bytes()).hexdigest()==h
    base.mkdir(parents=True,exist_ok=False);report={}
    for i,cohort in enumerate(('common','crowd')):
        d=base/cohort;src,sp,r=create(d,cohort=='crowd');bar={}
        for arm in tuple(ARMS) if i==0 else tuple(ARMS)[::-1]:bar[arm]=train_calibrate(src,sp,d/arm,arm)
        dump(d/'calibration-barrier.json',bar)
        assert set(bar)==set(ARMS)
        report[cohort]=dict(same_sealed_source=True,common_seed=SEED,updates=160,split_counts={k:{x:y for x,y in z.items() if x!='sha256'} for k,z in r['splits'].items()},arms={a:locked(src,sp,d/a,a,bar[a]) for a in ARMS})
    return dict(scope='Fresh entirely generated-only abstract geometry common/crowd cohorts, same architecture and raw decoder, 160 updates and same seed. Original vs fixed negative-slot focal weight1/4. No previous locked source access, no gameplay accuracy or default change.',cohorts=report,resource_common=resource(base))
def recover_completed(base):
    report={}
    for cohort in ('common','crowd'):
        d=base/cohort;sp=d/'splits';r,_=read_json(sp/'receipt.json');bar,_=read_json(d/'calibration-barrier.json')
        assert set(bar)==set(ARMS);arms={}
        for a,b in bar.items():
            folder=d/a;m,md=read_json(folder/'model/metadata.json',b['metadata_sha256']);cal,cd=read_json(folder/'calibration.json',b['calibration_sha256']);q,_=read_json(folder/'locked.json')
            assert m['training_steps']==160 and m['seed']==SEED and m['dataset_scope']=='generated_only' and m['train_split_sha256']==sha(sp/'train.json')
            assert q['model_metadata_sha256']==md and q['calibration_sha256']==cd and q['locked_split_sha256']==sha(sp/'locked_test.json') and q['threshold']==cal['selected_threshold']==b['threshold']
            metrics=q['metrics'];arms[a]=dict(threshold=b['threshold'],status=b['status'],train_seconds=b['train_seconds'],metrics=metrics,threshold_candidates=metrics['tp']+metrics['fp'],ap50=q['ap50'],ap75=q['ap75'])
        report[cohort]=dict(same_sealed_source=True,common_seed=SEED,updates=160,split_counts={k:{x:y for x,y in z.items() if x!='sha256'} for k,z in r['splits'].items()},arms=arms)
    return dict(scope='Fresh entirely generated-only abstract geometry common/crowd cohorts, same architecture and raw decoder, 160 updates and same seed. Original vs fixed negative-slot focal weight1/4. No previous locked source access, no gameplay accuracy or default change.',cohorts=report,resource_common=resource(base))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('private_root',type=Path);p.add_argument('--recover-completed',action='store_true');q=p.parse_args();print(json.dumps((recover_completed if q.recover_completed else run)(q.private_root.resolve()),indent=2))
