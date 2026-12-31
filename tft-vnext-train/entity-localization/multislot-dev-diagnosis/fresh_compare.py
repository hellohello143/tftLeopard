"""Single same-slot peak rule on new generated-only sealed source splits; no old heldout access."""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
import numpy as np
from diagnose import torch,load_model,read_tensor,input_tensor,trace_decode,decode,sha,load_split,read_json,file_under
from prepare import dump
from metrics import at_threshold,ap,choose
from fresh_fixtures import create
P=Path(__file__).resolve().parent;E=P.parent
VARIANTS=('raw_slot','per_slot_peak3x3')
def variant_sha(v):
    if v not in VARIANTS:raise ValueError('unsupported variant')
    return hashlib.sha256(json.dumps(dict(variant=v,peak_window=[3,3] if v==VARIANTS[1] else None,decode_code_sha256=sha(P/'diagnose.py'),upstream_code_sha256=sha(E/'supervised-center-multislot/multislot_head.py')),sort_keys=True,separators=(',',':')).encode()).hexdigest()
def pred(model,x,size,v):
    w,h=size;out=model(input_tensor(model,x))
    if v==VARIANTS[0]:return decode(out,h,w,100)
    q=trace_decode(out,h,w,peak=True);return [{k:z[k] for k in ('bbox','score')} for z in q]
def evaluation_rows(m,src,sp,meta,part):
    doc,_,_,_,sd=load_split(sp/(part+'.json'),sp/'receipt.json',src,part,meta['split_receipt_sha256'])
    rows={v:[] for v in VARIANTS}
    with torch.inference_mode():
        for r in doc['sources']:
            x,size,_=read_tensor(file_under(src,r['file']),r['sha256'],torch);w,h=size
            z=m(input_tensor(m,x));raw=decode(z,h,w,100);trace=trace_decode(z,h,w);assert raw==[{k:q[k] for k in ('bbox','score')} for q in trace]
            peak=[{k:q[k] for k in ('bbox','score')} for q in trace_decode(z,h,w,peak=True)]
            refs=[dict(bbox=q['bbox_xyxy_px'],zone=q['zone_hint'],kind=q['kind'],visibility=q['visibility']) for q in r['bodies']]
            for v,p in zip(VARIANTS,(raw,peak)):rows[v].append(dict(scene=r['scene'],predictions=p,targets=refs))
    return rows,sd
def resource(model):
    d={}
    for w,h in ((1152,640),(1280,720)):
        x=torch.rand(3,h,w,generator=torch.Generator().manual_seed(w+h+20261231));assert tuple(input_tensor(model,x).shape[-2:])==(h,w)
        times={v:[] for v in VARIANTS};expected={}
        for r in range(12):
            for v in VARIANTS if r%2==0 else VARIANTS[::-1]:
                with torch.inference_mode():
                    start=time.perf_counter();o=pred(model,x,[w,h],v);dt=(time.perf_counter()-start)*1000
                if v in expected:assert o==expected[v]
                else:expected[v]=o
                if r>=2:times[v].append(dt)
        d[f'{w}x{h}']={v:dict(p50_ms=round(float(np.median(ts)),3),p95_ms=round(float(np.percentile(ts,95)),3),timed_calls=len(ts),raw_candidates=len(expected[v])) for v,ts in times.items()}
    return d
def run(base):
    base.mkdir(parents=True,exist_ok=False);report={};model_for_timing=None
    for cohort in ('common','crowd'):
        folder=base/cohort;src,sp,r=create(folder,cohort=='crowd');receipt=sp/'receipt.json';mroot=folder/'model'
        cmd=[sys.executable,str(E/'supervised-center-multislot/detector.py'),'train',str(sp/'train.json'),str(receipt),str(src),str(mroot),'--receipt-sha256',sha(receipt),'--epochs','10','--batch-size','2','--max-steps','160','--lr','.001','--seed','20261231','--max-source-side','1280','--max-detections','100','--threads','2','--device','cpu']
        with (folder/'train.log').open('x') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
        md=sha(mroot/'metadata.json');t,m,meta=load_model(mroot,'cpu',2,md)
        assert meta['dataset_scope']=='generated_only' and meta['train_split_sha256']==sha(sp/'train.json') and meta['training_steps']==160 and meta['seed']==20261231
        crows,cs=evaluation_rows(m,src,sp,meta,'calibration')
        pins={}
        for v in VARIANTS:
            cut,measure=choose(crows[v]);doc=dict(version='tft-generated-slot-decode-calibration/1.0',variant=v,variant_sha256=variant_sha(v),model_metadata_sha256=md,checkpoint_sha256=meta['checkpoint_sha256'],source_receipt_sha256=meta['split_receipt_sha256'],calibration_split_sha256=cs,threshold=cut,status='calibrated_candidate_threshold' if measure['tp'] else 'no_valid_detection_threshold')
            path=folder/(v+'-calibration.json');dump(path,doc);pins[v]=sha(path)
        # Separate architecture/variant calibration receipts pinned before opening new heldout.
        assert len(pins)==2;dump(folder/'barrier.json',dict(model_metadata_sha256=md,source_receipt_sha256=meta['split_receipt_sha256'],calibration_pins=pins))
        for v,digest in pins.items():
            q,_=read_json(folder/(v+'-calibration.json'),digest)
            assert q['variant_sha256']==variant_sha(v) and q['model_metadata_sha256']==md and q['checkpoint_sha256']==meta['checkpoint_sha256'] and q['source_receipt_sha256']==sha(receipt) and q['calibration_split_sha256']==sha(sp/'calibration.json')
        lrows,ls=evaluation_rows(m,src,sp,meta,'locked_test');assert ls==sha(sp/'locked_test.json')
        out={}
        for v,pin in pins.items():
            q,_=read_json(folder/(v+'-calibration.json'),pin);cut=q['threshold'];metrics=at_threshold(lrows[v],cut)
            out[v]=dict(selected_threshold=cut,operating_status=q['status'],metrics=metrics,ap50=ap(lrows[v],.5),ap75=ap(lrows[v],.75),raw_cap_candidates=sum(len(x['predictions']) for x in lrows[v]),threshold_candidates=metrics['tp']+metrics['fp'])
        report[cohort]=dict(same_checkpoint=True,train_updates=160,split_counts={k:{x:y for x,y in z.items() if x!='sha256'} for k,z in r['splits'].items()},variants=out)
        if cohort=='common':model_for_timing=m
    return dict(scope='New generated-only split seeds; one trained V2 checkpoint per cohort, raw slot vs independent per-slot 3x3 peak filter; separately calibrated locked geometry, no old locked access, no real claim or default change.',cohorts=report,resource_common_model=resource(model_for_timing))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('private_root',type=Path);q=a.parse_args();print(json.dumps(run(q.private_root.resolve()),indent=2))
