"""Score original frozen source-probe predictions against two sealed source-bound reviewer lists.

Outputs aggregate status/field counts, disagreement exclusions and timings,
never raw source rows or candidate values. No source acquisition or writes.
"""
import argparse,collections,hashlib,json
from pathlib import Path
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def _review(p):
    rows=json.loads(p.read_text())['rows'];out={(r['source_sha256'],r['field']):(r['visibility'],r['value']) for r in rows}
    if len(rows)!=len(out):raise ValueError('duplicate reviewer key')
    return out
def score(pred_path,first,second):
    a,b=_review(first),_review(second)
    if set(a)!=set(b):raise ValueError('reviewers did not cover the same source fields')
    agreed={key:v for key,v in a.items() if b[key]==v}
    pred=json.loads(pred_path.read_text());models={}
    for name,run in pred['runs'].items():
        keys={(h,f) for h,row in run['predictions'].items() for f in row}
        if keys!=set(a):raise ValueError('reviewer and predictor inputs do not match')
        counts=collections.Counter();by=collections.defaultdict(collections.Counter)
        for (h,f),(visibility,truth) in agreed.items():
            v=run['predictions'][h][f]['value']
            if visibility=='readable':s='abstain' if v is None else 'correct' if v==truth else 'wrong'
            elif visibility=='hidden':s='hidden_withheld' if v is None else 'hidden_false'
            else:s='unscored'
            counts[s]+=1;by[f][s]+=1
        models[name]=dict(model_sha256=run['model_sha256'],counts=dict(counts),by_field={k:dict(v) for k,v in by.items()},timing_ms=run['latency_ms'])
    return dict(prediction_sha256=_sha(pred_path),reviewer_sha256=[_sha(first),_sha(second)],reviewed=len(a),agreed=len(agreed),excluded=len(a)-len(agreed),models=models)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('private_predictions',type=Path);p.add_argument('rater1',type=Path);p.add_argument('rater2',type=Path);args=p.parse_args()
    print(json.dumps(score(args.private_predictions,args.rater1,args.rater2),indent=2))
