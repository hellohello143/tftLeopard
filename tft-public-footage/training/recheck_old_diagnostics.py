"""Evaluate frozen fine-tuned weights on the older 24 stills, as seen-development only."""
import argparse,collections,pathlib,hashlib
from PIL import Image
import numpy as np
from finetune_stills import WORK,FIELDS,o,dump,loadjson,sha,pretrain,infer,metrics,key
def main(modeldir,sets):
    modeldir=pathlib.Path(modeldir)
    sets=[(name,pathlib.Path(labels),pathlib.Path(images)) for name,labels,images in sets]
    report={}
    for name,labels,images in sets:
        raw=loadjson(labels);features=[]
        for r in raw:
            p=images/r['local_name']
            if sha(p)!=r['source_sha256']:raise ValueError('old source hash mismatch')
            with Image.open(p) as im:crop=im.convert('RGB').crop(r['roi_xyxy'])
            w,h=crop.size;field=r['field'];tight=(4,1,w-5,min(14,h)) if field==FIELDS[0] else (15,6,min(30,w),h) if field==FIELDS[1] else (0,6,w-2,h)
            xx,_=o.to_features(crop.crop(tight),16/9)
            visibility='visible' if r['manual_ground_truth'] is not None else 'hidden'
            features.append(({**r,'manual_visibility':visibility},xx))
        truth={key(r):r for r,_ in features};preds=collections.defaultdict(list)
        for field in FIELDS:
            subset=[(r,x) for r,x in features if r['field']==field];rows=[r for r,_ in subset];x=np.stack([v for _,v in subset])
            _,pp,t0,th0=pretrain(field)
            checkpoint=modeldir/f'{field.replace(".","_")}-PRIVATE-still-finetuned.npz'
            with np.load(checkpoint,allow_pickle=False) as f:post=[f[f'p{i}'] for i in range(6)]
            preds['prior'].extend(infer(rows,x,pp,t0,th0,field))
            preds['finetuned_same_score'].extend(infer(rows,x,post,t0,th0,field))
        for arm,rows in preds.items():dump(modeldir/(name+'-'+arm+'-PRIVATE-predictions.json'),rows)
        report[name]={k:metrics(v,truth) for k,v in preds.items()}
    dump(modeldir/'PRIVATE-older-diagnostics-report.json',{'scope':'Both sets of 12 have been seen by team, exact prior hashes excluded from new training, capture dates may overlap. No independent performance claims. Same ROIs and old thresholds.','results':report});print(report,flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('modeldir');a.add_argument('--diagnostic',required=True,action='append',nargs=3,metavar=('NAME','LABEL_JSON','PRIVATE_IMAGES'));x=a.parse_args();main(x.modeldir,x.diagnostic)
