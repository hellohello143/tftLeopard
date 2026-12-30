"""Fixed selector audit on explicitly supplied distinct real-calibration group ONLY.
Does not choose/tune thresholds, cannot promote model, never reads prior test/diagnostic sets.
"""
import argparse,collections,hashlib,json,pathlib
from PIL import Image
from selector_predictor import predict_crop,predict_crop_strict,HERE
from gold_predictor import predict_crop as prior
from resolution_predictor import predict_crop as robust,predict_crop_strict as robust_strict
def main(labels,images,output):
    labels=pathlib.Path(labels);images=pathlib.Path(images);truth_rows=json.load(open(labels))
    if not truth_rows or any(r.get('split')!='calibration' for r in truth_rows):raise ValueError('only explicit calibration group rows permitted')
    # Keep label-free ROI input rows for inference.
    inputs=[{k:r[k] for k in ('source_sha256','local_name','field','roi_xyxy','date_group','split')} for r in truth_rows]
    pred=collections.defaultdict(list)
    for r in inputs:
        p=images/r['local_name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['source_sha256']
        with Image.open(p) as im:crop=im.convert('RGB').crop(r['roi_xyxy'])
        for arm,fun in [('prior',prior),('resolution_default',robust),('resolution_strict',robust_strict),('selector_default',predict_crop),('selector_strict',predict_crop_strict)]:
            pred[arm].append({**r,**fun(crop,r['field'])})
    lookup={(r['source_sha256'],r['field']):r for r in truth_rows};out=pathlib.Path(output);out.mkdir(exist_ok=True,parents=True);results={}
    for arm,rows in pred.items():
        c=collections.Counter();by=collections.defaultdict(collections.Counter)
        for r in rows:
            t=lookup[(r['source_sha256'],r['field'])];g=t['manual_ground_truth'];vis=t.get('manual_visibility');v=r['value']
            if vis=='unreadable':z='asserted_unreadable' if v is not None else 'abstained_unreadable'
            elif g is None:z='hidden_false_accept' if v is not None else 'hidden_abstained'
            else:z='visible_abstained' if v is None else 'correct' if v==g else 'wrong_visible'
            c[z]+=1;by[r['field']][z]+=1
        (out/f'{arm}-PRIVATE-calibration-predictions.json').write_text(json.dumps(rows,indent=2)+'\n')
        results[arm]={'counts':dict(c),'per_field':{k:dict(v) for k,v in by.items()}}
    report={'scope':'fixed selector audit only on distinct predeclared real calibration group; not final independent holdout; no parameters updated or threshold tuned. Too few independent groups/opportunities to certify actual calibration. Do not deploy.','date_groups':sorted({r['date_group'] for r in inputs}),'opportunities':len(inputs),'results':results}
    (out/'real-calibration-audit-aggregate.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--labels',required=True);a.add_argument('--images',required=True);a.add_argument('--output',required=True);x=a.parse_args();main(x.labels,x.images,x.output)
