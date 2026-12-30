"""Predict without labels. Join the separate frozen evaluator truth only after predictions are complete."""
import argparse,json,pathlib,hashlib,collections
from PIL import Image

def main():
    p=argparse.ArgumentParser();p.add_argument('prediction_inputs',type=pathlib.Path);p.add_argument('private_frames',type=pathlib.Path);p.add_argument('frozen_truth',type=pathlib.Path);p.add_argument('--output',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parent);group=p.add_mutually_exclusive_group();group.add_argument('--agreement',action='store_true');group.add_argument('--tiny',action='store_true');group.add_argument('--dual-model',action='store_true');group.add_argument('--strict',action='store_true');group.add_argument('--strict-tiny',action='store_true');group.add_argument('--gold',action='store_true');group.add_argument('--gold-agreement',action='store_true');args=p.parse_args()
    if args.agreement: from agreement_predictor import predict_crop
    elif args.tiny: from tiny_predictor import predict_crop
    elif args.dual_model: from dual_model_predictor import predict_crop
    elif args.strict: from strict_predictor import predict_crop
    elif args.strict_tiny: from strict_tiny_predictor import predict_crop
    elif args.gold: from gold_predictor import predict_crop
    elif args.gold_agreement: from gold_agreement_predictor import predict_crop
    else: from predictor import predict_crop
    prefix='historical-agreement' if args.agreement else 'historical-tiny' if args.tiny else 'historical-dual-model' if args.dual_model else 'historical-strict' if args.strict else 'historical-strict-tiny' if args.strict_tiny else 'historical-gold' if args.gold else 'historical-gold-agreement' if args.gold_agreement else 'historical'
    rows=json.loads(args.prediction_inputs.read_text());results=[]
    for r in rows:
        fn=args.private_frames/r['local_name']
        if hashlib.sha256(fn.read_bytes()).hexdigest()!=r['source_sha256']:raise ValueError('source mismatch')
        with Image.open(fn) as im: pr=predict_crop(im.convert('RGB').crop(r['roi_xyxy']),r['field'])
        results.append({**r,'candidate_normalized':pr['value'],**pr})
    path=args.output/(prefix+'-predictions.json');path.write_text(json.dumps(results,indent=2)+'\n')
    truth={(x['source_sha256'],x['field']):x['manual_ground_truth'] for x in json.loads(args.frozen_truth.read_text())}
    if len(results)!=36 or len(truth)!=36:raise ValueError('frozen benchmark must have 36 opportunities')
    c=collections.Counter();byfields=collections.defaultdict(collections.Counter);evaluated=[]
    for r in results:
        g=truth[(r['source_sha256'],r['field'])]
        v=r['value']
        w='false_accept_hidden' if g is None and v is not None else 'hidden_abstained' if g is None else 'abstained_visible' if v is None else 'correct' if v==g else 'wrong'
        c[w]+=1;byfields[r['field']][w]+=1
        evaluated.append({**r,'manual_ground_truth':g,'outcome':w})
    report={'scope':'36 historical development opportunities; 32 human-visible, four hidden; no image used for training/calibration; manually supplied ROIs, no localizer', 'counts':dict(c),'by_field':{k:dict(v) for k,v in byfields.items()},'records':evaluated}
    (args.output/(prefix+'-evaluation.json')).write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['counts']),flush=True)
if __name__=='__main__':main()
