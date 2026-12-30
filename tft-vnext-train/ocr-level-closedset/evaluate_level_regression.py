"""Caller-supplied previously seen still diagnostics only; no fitting or selection."""
import argparse,collections,hashlib,json,pathlib,sys
from PIL import Image
from level_predictor import predict_crop,predict_native_crop
from train_level import HERE,rr
from gold_predictor import predict_crop as prior
from resolution_predictor import predict_crop as robust
def score(pred,labels):
    gt={(x['source_sha256'],x['field']):x['manual_ground_truth'] for x in labels};c=collections.Counter()
    for r in pred:
        g=gt[(r['source_sha256'],r['field'])];v=r['value'];z='hidden_false_accept' if g is None and v is not None else 'hidden_abstained' if g is None else 'visible_abstained' if v is None else 'correct' if v==g else 'wrong_visible';c[z]+=1
    return dict(c)
def main(datasets,private_weights,out):
    results={};out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
    for name,labels,images in datasets:
      labels=json.load(open(labels));labels=[r for r in labels if r['field']=='lobby.level']
      if not labels:raise ValueError('missing level opportunities')
      if any(r.get('split')=='train' for r in labels):raise ValueError('regression cannot use training corpus as holdout')
      # Only file hash, source path, field and ROI coordinates enter predictor.
      inputs=[{k:r[k] for k in ('source_sha256','local_name','field','roi_xyxy')} for r in labels]
      arms=collections.defaultdict(list)
      for r in inputs:
        p=pathlib.Path(images)/r['local_name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==r['source_sha256']
        with Image.open(p) as im:crop=im.convert('RGB').crop(r['roi_xyxy'])
        for a,fn in [('prior',lambda c:prior(c,'lobby.level')),('resolution_default',lambda c:robust(c,'lobby.level')),('new_closed_synth',predict_crop),('new_closed_synth_strict',lambda c:predict_crop(c,strict=True)),('new_closed_synth_raw',lambda c:predict_crop(c,raw_candidate=True)),('new_closed_private',lambda c:predict_crop(c,private_model_path=private_weights)),('new_closed_private_strict',lambda c:predict_crop(c,strict=True,private_model_path=private_weights)),('new_closed_private_raw',lambda c:predict_crop(c,private_model_path=private_weights,raw_candidate=True))]:
            arms[a].append({**r,**fn(crop)})
      for a,rows in arms.items():(out/f'{name}-{a}-PRIVATE-predictions.json').write_text(json.dumps(rows,indent=2)+'\n')
      results[name]={a:score(rows,labels) for a,rows in arms.items()}
    report={'scope':'previously seen diagnostic stills only; both public synthetic and private real-derived level checkpoints frozen before evaluation. No tuning here. No independent real performance claim.','results':results}
    (out/'regression-aggregate.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--dataset',required=True,action='append',nargs=3,metavar=('NAME','LABELS','IMAGES'));a.add_argument('--private-weights',required=True);a.add_argument('--output',required=True);x=a.parse_args();main(x.dataset,x.private_weights,x.output)
