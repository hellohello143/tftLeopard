"""Regression on caller supplied already-seen legacy diagnostic labels, never model fitting."""
import argparse,collections,hashlib,json,pathlib
from PIL import Image
from resolution_predictor import predict_crop,predict_crop_strict,HERE
from gold_predictor import predict_crop as previous
def key(r):return r['source_sha256'],r['field']
def main(diagnostics,output):
    result={}
    for name,labels,images in diagnostics:
        labels=pathlib.Path(labels);images=pathlib.Path(images);raw=json.loads(labels.read_text())
        if any(r.get('split')=='train' for r in raw):raise ValueError('pass heldout diagnostic labels only, not source training rows')
        inputs=[{k:r[k] for k in ('source_sha256','local_name','field','roi_xyxy')} for r in raw]
        pred={a:[] for a in ('prior_synthetic','new_resolution_default','new_resolution_strict')}
        for r in inputs:
            p=images/r['local_name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['source_sha256']
            with Image.open(p) as im: im=im.convert('RGB');crop=im.crop(r['roi_xyxy'])
            for arm,fn in [('prior_synthetic',previous),('new_resolution_default',predict_crop),('new_resolution_strict',predict_crop_strict)]:
                pred[arm].append({**r,**fn(crop,r['field'])})
        gt={key(r):r['manual_ground_truth'] for r in raw}
        results={}
        for arm,rows in pred.items():
            c=collections.Counter();by=collections.defaultdict(collections.Counter)
            for r in rows:
                g=gt[key(r)];v=r['value']
                z='false_accept_hidden' if g is None and v is not None else 'hidden_abstained' if g is None else 'abstained_visible' if v is None else 'correct' if v==g else 'wrong'
                c[z]+=1;by[r['field']][z]+=1
            results[arm]={'counts':dict(c),'per_field':{k:dict(v) for k,v in by.items()}}
            (pathlib.Path(output)/f'{name}-{arm}-PRIVATE-predictions.json').write_text(json.dumps(rows,indent=2)+'\n')
        result[name]=results
    data={'scope':'old seen historical still diagnostic regression. No test data used in new synthetic training or threshold fitting. No real modern-game or native-video performance claim.','results':result}
    (pathlib.Path(output)/'old-regression-aggregate.json').write_text(json.dumps(data,indent=2)+'\n');print(data)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--dataset',nargs=3,action='append',required=True,metavar=('NAME','LABEL_JSON','PRIVATE_IMAGES'));a.add_argument('--output',required=True);args=a.parse_args();main(args.dataset,args.output)
