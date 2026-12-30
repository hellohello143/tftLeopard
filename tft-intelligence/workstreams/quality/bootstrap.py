"""Match-cluster bootstrap intervals for the visible scalar tasks, NOT frame-iid CIs."""
import argparse,json,random,math
from collections import defaultdict
from pathlib import Path
from evaluate import validate,scalar_scores
def estimate(data,task,split,threshold=.5,samples=2000,seed=1701):
    validate(data)
    if not 0<=threshold<=1 or not 200<=samples<=100000:raise ValueError('threshold [0,1]; resamples in [200,100000]')
    groups=defaultdict(list)
    for u in data['units']:
        if u['task']==task and u['split']==split:groups[u['group']].append(u)
    labels=sorted(groups);metrics=('end_to_end_accuracy','coverage','selective_risk','unsupported_claim_rate')
    origin=scalar_scores([u for g in labels for u in groups[g]],threshold)
    res={'origin':data['origin'],'split':split,'task':task,'match_groups':len(labels),'cluster_unit':'match_group','seed':seed,'resamples':samples,'scores':{k:{'value':origin[k],'ci95_percentile':None,'non_null_resamples':0} for k in metrics}}
    if len(labels)<10:res['interval_status']='suppressed: fewer than 10 match groups';return res
    rng=random.Random(seed);values={k:[] for k in metrics}
    for _ in range(samples):
        m=scalar_scores([u for _ in labels for u in groups[rng.choice(labels)]],threshold)
        for k in metrics:
            if m[k] is not None:values[k].append(m[k])
    res['interval_status']='computed per metric if at least 95% of resamples informative'
    for k,v in values.items():
        v.sort();n=len(v);res['scores'][k]['non_null_resamples']=n
        if n>=.95*samples:res['scores'][k]['ci95_percentile']=[v[math.floor(.025*(n-1))],v[math.ceil(.975*(n-1))]]
    return res
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--task',choices=['answer','ocr'],required=True);p.add_argument('--split',choices=['train','dev','test','holdout'],required=True);p.add_argument('--threshold',type=float,default=.5);p.add_argument('--samples',type=int,default=2000);p.add_argument('--seed',type=int,default=1701)
    a=p.parse_args();print(json.dumps(estimate(json.loads(a.input.read_text()),a.task,a.split,a.threshold,a.samples,a.seed),indent=2))
