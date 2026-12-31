"""Independent frozen manual review and one as-delivered automatic HUD call per image."""
import collections
import hashlib
import importlib.util
import json
import os
import statistics
import sys
import time
from pathlib import Path
from PIL import Image
D=Path(__file__).resolve().parent
ACQ=D.parents[1]/'modern-global-acquisition'
FREEZE='facca997fa84d02be2f008bfba3d05b23fc260ed3737da90f4fb2957fa6f09c9'
PRIORSHA='5bcd0442d33a9a6402637cb08135dad11f0ebd9e52a99e2e9d659ddf7bb5fc34'
FIELDS=('phase.round_raw','lobby.level','economy.gold')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,data,private=True):
    with os.fdopen(os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600 if private else 0o644),'w') as f:
        json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def prior():
    p=D.parent/'editorial-resize-diagnostic/replay.py'
    if sha(p)!=PRIORSHA:raise ValueError('dependency mismatch')
    spec=importlib.util.spec_from_file_location('frozenprior',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.validate_pins()
    if sha(m.DIRECT/'native720_exact_speed.py')!='9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d':raise ValueError('default path pin mismatch')
    return m
def freeze(p):
    if sha(p)!=FREEZE:raise ValueError('manual freeze mismatch')
    d=json.loads(p.read_bytes());r=d['frames']
    if len(r)!=4 or len({x['sha256'] for x in r})!=4:raise ValueError('cohort mismatch')
    return r
def prepare():
    rows=freeze(D/'PRIVATE-frozen-manual-review.json')
    reduced=[{k:r[k] for k in ['filename','sha256','manifest','manifest_sha256','delivered_size']} for r in rows]
    write(D/'PRIVATE-prediction-inputs.json',{'manual_freeze_sha256':FREEZE,'rows':reduced})
def predict():
    m=prior();p=D/'PRIVATE-prediction-inputs.json'
    if (D/'PRIVATE-predictions.json').exists():raise ValueError('prediction already exists')
    d=json.loads(p.read_bytes())
    if d['manual_freeze_sha256']!=FREEZE:raise ValueError('truth freeze binding mismatch')
    images=[]
    for r in d['rows']:
        manifest=ACQ/r['manifest']
        if sha(manifest)!=r['manifest_sha256']:raise ValueError('source manifest mismatch')
        q=m.safe_source(ACQ/'private',r['filename'])
        if sha(q)!=r['sha256']:raise ValueError('source hash mismatch')
        with Image.open(q) as z:
            if z.size!=(1280,720) or list(z.size)!=r['delivered_size']:raise ValueError('raster mismatch')
            images.append((r['sha256'],z.convert('RGB')))
    sys.path.insert(0,str(m.DIRECT))
    import native720_viewport_exact as model
    model.configure()
    out={}
    for h,im in images:
        # No caller-supplied viewport or geometry overrides. Existing route
        # refuses unsupported images before recognition. One call only.
        t=time.perf_counter_ns();z=model.predict(im);elapsed=(time.perf_counter_ns()-t)/1e6
        out[h]={'result':z,'elapsed_ms':elapsed}
    write(D/'PRIVATE-predictions.json',{'freeze_sha256':FREEZE,'input_sha256':sha(p),'results':out})
def verdict(x,t):
    if t['status']=='visible':
        return 'abstain' if x is None else 'correct' if type(x)==type(t['value']) and x==t['value'] else 'wrong'
    if t['status'] in ('hidden','unreadable','unknown'):
        if t['value'] is not None:raise ValueError('nonvisible truth must not contain guessed value')
        return 'withheld_'+t['status'] if x is None else 'candidate_'+t['status']
    raise ValueError('unknown truth state')
def score():
    rows=freeze(D/'PRIVATE-frozen-manual-review.json');p=json.loads((D/'PRIVATE-predictions.json').read_bytes())
    if p['freeze_sha256']!=FREEZE or p['input_sha256']!=sha(D/'PRIVATE-prediction-inputs.json'):raise ValueError('input binding mismatch')
    pred=p['results']
    if set(pred)!={r['sha256'] for r in rows}:raise ValueError('not paired')
    by=collections.defaultdict(collections.Counter);groups=collections.defaultdict(collections.Counter);routes=collections.Counter();times=[]
    for r in rows:
        z=pred[r['sha256']];res=z['result'];routes[res['status']]+=1;times.append(z['elapsed_ms'])
        group='exact_publication_date_claim' if r['published_date_claim'] else 'relative_listing_claim_only'
        for f in FIELDS:
            v=verdict(res['fields'][f]['value'],r['fields'][f]);by[f][v]+=1;groups[group][v]+=1
    return {'scope':'Four existing December-context edited PC-style static previews, source date/patch claims not capture confirmation. Three uploader groups; one group previously used for other module development. No training, independent heldout score or qualifying native/live claim. Single manual reviewer, frozen before predictions.','displayed_raster':[1280,720],'route':'as-delivered automatic frozen native720_viewport_exact, no forced viewport, no threshold changes','frames':4,'visible':4,'hidden':8,'by_field':by,'separate_date_claim_strata':groups,'routes':routes,'elapsed_ms_four_calls':{'median':round(statistics.median(times),3),'max':round(max(times),3),'not_warm_speed_benchmark':True},'freeze_sha256':FREEZE,'raw_prediction_sha256':sha(D/'PRIVATE-predictions.json'),'model_changed':False}
if __name__=='__main__':
    command=sys.argv[1]
    if command=='prepare':prepare()
    elif command=='predict':predict()
    elif command=='score':print(json.dumps(score(),indent=2,allow_nan=False))
    else:raise ValueError('unknown command')
