"""Actual generated-only matched budget learning experiment, existing CLIs subprocessed."""
import argparse,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path
from fixtures import create,sha
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E/'supervised-body-detector-v2'))
from prepare import read_json
ARMS={'v1':'supervised-center-head','v2':'supervised-center-multislot'}
def module(name,arm):
    q=E/ARMS[arm];sys.path.insert(0,str(q));spec=importlib.util.spec_from_file_location(name,q/'detector.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def preflight(doc,crowd):
    v=module('v1_fixture_check','v1');v.backend();sys.path.insert(0,str(E/'supervised-center-multislot'))
    from center_head import targets as a
    from multislot_head import targets as b
    n=0;reject=0;accept=0;positives=0
    for row in doc['sources']:
        boxes=[x['bbox_xyxy_px'] for x in row['bodies']];n+=len(boxes)
        try:a(boxes,128,192,16,24);ok=True
        except ValueError as e:
            if 'multiple reviewed bodies' not in str(e):raise
            ok=False
        if boxes:positives+=1
        if ok:accept+=1
        else:reject+=1
        assert int(b(boxes,128,192,16,24)['heatmap'].sum())==len(boxes)
        assert ok==(not crowd or not boxes)
    return dict(positive_frames=positives,target_boxes=n,v1_sources_accepted=accept,v1_sources_refused=reject,v2_sources_accepted=len(doc['sources']))
def call(cmd,log):
    with log.open('x') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
def cmds(arm,src,sp,out):
    detector=E/ARMS[arm]/'detector.py';base=[sys.executable,str(detector)];opts=['--device','cpu','--threads','2'];receipt=sp/'receipt.json';folder=out/'model'
    train=base+['train',str(sp/'train.json'),str(receipt),str(src),str(folder)]+opts+['--receipt-sha256',sha(receipt),'--epochs','10','--batch-size','2','--lr','.001','--max-steps','160','--seed','20261231','--max-source-side','1280','--max-detections','100']
    return base,opts,train
def train_calibrate(arm,src,sp,out):
    out.mkdir();base,opts,train=cmds(arm,src,sp,out);call(train,out/'train.log');folder=out/'model';meta,md=read_json(folder/'metadata.json')
    assert meta['training_steps']==160 and meta['seed']==20261231 and meta['batch_size']==2 and meta['dataset_scope']=='generated_only' and meta['train_split_sha256']==sha(sp/'train.json') and meta['split_receipt_sha256']==sha(sp/'receipt.json')
    cal=out/'calibration.json';call(base+['calibrate',str(sp/'calibration.json'),str(sp/'receipt.json'),str(src),str(folder),str(cal)]+opts+['--model-metadata-sha256',md],out/'calibrate.log')
    c,cd=read_json(cal);assert c['model_metadata_sha256']==md and c['calibration_split_sha256']==sha(sp/'calibration.json') and c['head_descriptor_sha256']==meta['head_descriptor_sha256']
    return dict(metadata_sha256=md,calibration_sha256=cd,threshold=c['selected_threshold'],status=c['operating_status'],train_steps=meta['training_steps'],train_seconds=meta['train_seconds'])
def evaluate(arm,src,sp,out,barrier):
    base,opts,_=cmds(arm,src,sp,out);folder=out/'model';cal=out/'calibration.json';res=out/'locked.json'
    assert sha(folder/'metadata.json')==barrier['metadata_sha256'] and sha(cal)==barrier['calibration_sha256']
    call(base+['locked',str(sp/'locked_test.json'),str(sp/'receipt.json'),str(src),str(folder),str(res)]+opts+['--model-metadata-sha256',barrier['metadata_sha256'],'--calibration',str(cal),'--calibration-sha256',barrier['calibration_sha256']],out/'locked.log')
    d,_=read_json(res);assert d['locked_split_sha256']==sha(sp/'locked_test.json') and d['threshold']==barrier['threshold'] and d['dataset_scope']=='generated_only'
    metrics=d['metrics'];return dict(**barrier,locked_frames=d['timing']['warmed_frames'],metrics=metrics,threshold_candidates=metrics['tp']+metrics['fp'],ap50=d['ap50'],ap75=d['ap75'])
def run(base):
    for line in (P/'DEPENDENCIES.lock').read_text().splitlines():
        h,path=line.split(maxsplit=1);assert hashlib.sha256((P/path).read_bytes()).hexdigest()==h
    base.mkdir(parents=True,exist_ok=False);results={}
    for cohort,arms in [('common',('v1','v2')),('crowd',('v2',))]:
        doc,src,sp,receipt=create(base/cohort,cohort=='crowd');struct=preflight(doc,cohort=='crowd')
        barriers={}
        for arm in arms:barriers[arm]=train_calibrate(arm,src,sp,base/cohort/arm)
        # Both common model calibrations must exist before opening the common locked set.
        assert set(barriers)==set(arms)
        from prepare import dump
        dump(base/cohort/'calibration-barrier.json',barriers)
        results[cohort]=dict(structural=struct,split_counts={p:receipt['splits'][p] for p in ('train','calibration','locked_test')},arms={arm:evaluate(arm,src,sp,base/cohort/arm,barriers[arm]) for arm in arms})
    # Strip all source/model specific digest fields from public result; source-local private workdir retains receipts.
    for cohort,v in results.items():
        for c in v['split_counts'].values():c.pop('sha256',None)
        for c in v['arms'].values():c.pop('metadata_sha256');c.pop('calibration_sha256')
    return dict(scope='Actual learned detection on wholly original procedural abstract fixtures; no gameplay sources, no real accuracy claim. Common seal/seed/update budget; separate V2-only collision cohort, calibration before locked and no model selection.',cohorts=results)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('private_root',type=Path);q=p.parse_args();print(json.dumps(run(q.private_root.resolve()),indent=2))
