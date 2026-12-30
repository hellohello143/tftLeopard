"""Private RF100 still-image research fine tuning, not gameplay footage.
Manifest and split review are mandatory; actual training source is the original train split.
Fixed predeclared optimizer, explicit prior-diagnostic exclusion, no holdout-driven tuning.
"""
import os
for name in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='2'
import argparse,collections,hashlib,json,pathlib,re,sys
from PIL import Image
import numpy as np
from scipy.special import softmax
from scipy.optimize import minimize_scalar
HERE=pathlib.Path(__file__).resolve().parent
WORK=HERE.parent.parent
MODEL=WORK/'tft-vnext-train'/'sequence-ocr'
sys.path.insert(0,str(MODEL))
import train_ocr as o
from tiny_variant import mixset
from gold_specialist import goldset
FIELDS=('phase.round_raw','lobby.level','economy.gold')
SPLITS={'train','calibration','test'}
CONFIG={'epochs':10,'learning_rate':0.00018,'anchor_l2':.002,'synthetic_replay_per_epoch':768,'minimum_real_draws':128,'maximum_real_draws':768,'seed':314159,'selection':'fixed optimizer and original synthetic operating scores before seeing real test labels; real calibration reported separately; no deployment'}
def sha(p):
    h=hashlib.sha256()
    with pathlib.Path(p).open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def loadjson(p):return json.loads(pathlib.Path(p).read_text())
def dump(p,d):pathlib.Path(p).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
def key(r):return r['source_sha256'],r['field']
def forbidden_hashes(paths):
    if not paths:raise ValueError('explicit caller-provided prior-exclusion hash JSON manifest required; private diagnosis labels are not distributed')
    seen=set()
    for path in paths:
        data=loadjson(path)
        vals=data.get('excluded_sha256') if isinstance(data,dict) else data
        if not isinstance(vals,list) or not vals:raise ValueError('prior exclusion manifest must be JSON list of SHA-256 strings or {"excluded_sha256":[...]}')
        for value in vals:
            if not isinstance(value,str) or not re.fullmatch('[0-9a-f]{64}',value):raise ValueError('exclusion entries must be lower-case SHA-256 strings only, never labels')
            seen.add(value)
    return seen
def load_rows(manifest,images,exclude_hashes):
    rows=loadjson(manifest);images=pathlib.Path(images).resolve()
    if not isinstance(rows,list) or not rows:raise ValueError('empty real-source manifest')
    blocked=forbidden_hashes(exclude_hashes);seen=set();fences=collections.defaultdict(set);frames={};features=[]
    for r in rows:
        for k in ('source_sha256','local_name','source_split','source_revision','source_license','date_group','split','field','roi_xyxy','manual_ground_truth','manual_visibility'):
            if k not in r:raise ValueError('manifest missing '+k)
        if r['source_split']!='train' or r['source_revision']!='bb86f9450fffa8b0ad4a012b9c41ef7487341aa7' or r['source_license']!='CC-BY-4.0':raise ValueError('unreviewed source split/revision/license')
        if r['source_sha256'] in blocked:raise ValueError('prior diagnostic source excluded from new training/cal/test')
        if r['field'] not in FIELDS or r['split'] not in SPLITS or not r['date_group']:raise ValueError('field/split/date group missing')
        if key(r) in seen:raise ValueError('duplicate field')
        seen.add(key(r))
        for group in [('date',r['date_group']),('source',r['source_sha256'])]:fences[group].add(r['split'])
        p=(images/r['local_name']).resolve()
        if not p.is_relative_to(images):raise ValueError('source path escaped private directory')
        if p not in frames:
            if sha(p)!=r['source_sha256']:raise ValueError('source digest mismatch')
            with Image.open(p) as im:frames[p]=im.convert('RGB')
        im=frames[p];assert im.size==(640,640), 'legacy ROI profile expects reviewed square-distorted source'
        box=r['roi_xyxy']
        if len(box)!=4 or not(0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height):raise ValueError('invalid native source box')
        crop=im.crop(box);outer_sha=hashlib.sha256(crop.tobytes()).hexdigest()
        if r.get('roi_sha256_pixels_rgb') and r['roi_sha256_pixels_rgb']!=outer_sha:raise ValueError('ROI hash mismatch')
        w,h=crop.size
        tight=(4,1,w-5,min(14,h)) if r['field']==FIELDS[0] else (15,6,min(30,w),h) if r['field']==FIELDS[1] else (0,6,w-2,h)
        roi=crop.crop(tight);x,quality=o.to_features(roi,16/9)
        # Feature generation does not use truth or visibility.
        features.append(({**r,'roi_sha256_pixels_rgb':outer_sha,'tight_roi_sha256_pixels_rgb':hashlib.sha256(roi.tobytes()).hexdigest(),'tight_roi_relative_xyxy':list(tight),'quality':quality},x))
        vis=r['manual_visibility'];g=r['manual_ground_truth']
        if vis not in ('visible','hidden','not_visible','unreadable'):raise ValueError('reviewed visibility required')
        if vis!='visible' and g is not None:raise ValueError('unavailable labels must be null')
        if vis=='visible':
            if r['field']==FIELDS[0] and (not isinstance(g,str) or not re.fullmatch('[1-9]-[1-9]',g)):raise ValueError('invalid stage label')
            if r['field']==FIELDS[1] and (type(g) is not int or not 1<=g<=10):raise ValueError('invalid level label')
            if r['field']==FIELDS[2] and (type(g) is not int or not 0<=g<=999):raise ValueError('invalid gold label')
    bad={str(k):sorted(v) for k,v in fences.items() if len(v)>1}
    if bad:raise ValueError('group split leakage: '+str(bad))
    if set(r['split'] for r in rows)!=SPLITS:raise ValueError('need separate date-group train/calibration/test')
    for digest in {r['source_sha256'] for r in rows}:
        if {r['field'] for r in rows if r['source_sha256']==digest}!=set(FIELDS):raise ValueError('all 3 field opportunities required per source image')
    # Preserve all labels but remove exact training ROI duplicates of holdout/calibration to prevent sampled glyph leakage.
    hold={(r['field'],r['tight_roi_sha256_pixels_rgb']) for r,_ in features if r['split']!='train' and r['manual_visibility']=='visible'}
    rejected=[key(r) for r,_ in features if r['split']=='train' and r['manual_visibility']=='visible' and (r['field'],r['tight_roi_sha256_pixels_rgb']) in hold]
    return features,set(rejected)

def target(r):
    if r['manual_visibility']=='unreadable':return None
    if r['manual_visibility']!='visible':return [o.BLANK,o.BLANK,o.BLANK,0]
    g=str(r['manual_ground_truth'])
    if r['field']==FIELDS[0]:return [int(g[0]),int(g[2]),o.BLANK,1]
    digs=list(map(int,g));return digs+[o.BLANK]*(3-len(digs))+[1]

def pretrain(field):
    path=MODEL/('gold-variant' if field==FIELDS[2] else 'tiny-variant')/('stage-weights.npz' if field==FIELDS[0] else 'numeric-weights.npz')
    with np.load(path,allow_pickle=False) as f:return path,[f[f'p{i}'] for i in range(6)],float(f['temp']),float(f['threshold'])

def fit(initial,rows,x,y,field,seed):
    rng=np.random.default_rng(seed);p=[v.copy() for v in initial];anchor=[v.copy() for v in initial]
    kind='stage' if field==FIELDS[0] else 'numeric'
    sx,sy=goldset(4000,seed+15091,o.TRAIN_FONTS) if field==FIELDS[2] else mixset(4000,seed+15091,o.TRAIN_FONTS,kind)
    groups=collections.defaultdict(list)
    for idx,r in enumerate(rows):groups[r['date_group']].append(idx)
    dates=sorted(groups);m=[np.zeros_like(v) for v in p];vv=[np.zeros_like(v) for v in p];step=0;log=[]
    for epoch in range(CONFIG['epochs']):
      nr=min(CONFIG['maximum_real_draws'],max(CONFIG['minimum_real_draws'],len(rows)*24));rid=np.array([rng.choice(groups[dates[int(rng.integers(len(dates)))]]) for _ in range(nr)])
      sid=rng.choice(len(sx),CONFIG['synthetic_replay_per_epoch'],replace=False)
      xx=np.concatenate([x[rid],sx[sid]]);yy=np.concatenate([y[rid],sy[sid]])
      order=rng.permutation(len(xx));loss=0.
      for i in range(0,len(xx),128):
        ids=order[i:i+128];z,cache=o.forward(xx[ids],p);h0,h,h2=cache;tar=yy[ids]
        q=softmax(z,axis=-1);loss-=float(np.log(np.maximum(q[np.arange(len(ids))[:,None],np.arange(o.HEADS)[None,:],tar],1e-12)).sum())
        q[np.arange(len(ids))[:,None],np.arange(o.HEADS)[None,:],tar]-=1
        dz=q.reshape(len(ids),-1)/len(ids);d2=(dz@p[4].T)*(h2>0);d1=(d2@p[2].T)*(h>0)
        grads=[h0.T@d1,d1.sum(0),h.T@d2,d2.sum(0),h2.T@dz,dz.sum(0)]
        step+=1
        for j,g in enumerate(grads):
            g+=CONFIG['anchor_l2']*(p[j]-anchor[j]);m[j]=.9*m[j]+.1*g;vv[j]=.999*vv[j]+.001*g*g
            p[j]-=CONFIG['learning_rate']*(m[j]/(1-.9**step))/(np.sqrt(vv[j]/(1-.999**step))+1e-7)
      log.append({'epoch':epoch+1,'mixed_train_nll':loss/(len(xx)*o.HEADS),'real_draws_with_replacement':nr,'distinct_real_rows':len(rows),'synthetic_draws':len(sid)})
    return p,log

def infer(rows,x,p,temp,thr,field):
    kind='stage' if field==FIELDS[0] else 'numeric';out,scores=o.decode(o.forward(x,p)[0],kind,temp);pred=[]
    for r,raw,s in zip(rows,out,scores):
        a=raw if raw is not None and s>=thr else None
        if a is not None and field!=FIELDS[0]:a=int(a)
        if field==FIELDS[1] and a is not None and not 1<=a<=10:a=None
        pred.append({k:v for k,v in r.items() if not k.startswith('manual_') and k not in ('visibility','value','labeler','annotation_version','scope','source_label_path')}|{'value':a,'raw_sequence':raw,'score':float(s),'threshold':thr,'score_type':'slot product score; real accuracy not guaranteed'})
    return pred

def metrics(pred,truth):
    c=collections.Counter();by=collections.defaultdict(collections.Counter)
    for r in pred:
        t=truth[key(r)];a=r['value'];g=t['manual_ground_truth'];v=t['manual_visibility']
        if v=='unreadable':z='abstained_unreadable' if a is None else 'asserted_unreadable'
        elif v!='visible':z='hidden_abstained' if a is None else 'false_accept_hidden'
        elif a is None:z='abstained_visible'
        elif a==g:z='correct'
        else:z='wrong_visible'
        c[z]+=1;by[r['field']][z]+=1
    return {'counts':dict(c),'by_field':{k:dict(v) for k,v in by.items()}}

def main(manifest,images,output,exclude_hashes):
    features,rejected=load_rows(manifest,images,exclude_hashes);truth={key(r):r for r,_ in features}
    output=pathlib.Path(output);output.mkdir(parents=True,exist_ok=False)
    preds=collections.defaultdict(list);reports={}
    for fi,field in enumerate(FIELDS):
        groups={}
        for split in sorted(SPLITS):
            selected=[(r,x) for r,x in features if r['field']==field and r['split']==split and (split=='test' or (target(r) is not None and key(r) not in rejected))]
            if not selected:raise ValueError('empty reviewed '+field+' '+split)
            rs=[r for r,x in selected];xx=np.stack([x for r,x in selected]);yy=np.asarray([target(r) for r in rs],dtype=np.int64) if split!='test' else None
            groups[split]=(rs,xx,yy)
        tr,x,y=groups['train'];cr,xc,yc=groups['calibration'];te,xt,_=groups['test']
        if sum(r['manual_visibility']=='visible' for r in tr)<4:raise ValueError('fewer than four actual visible '+field+' training labels')
        path,initial,t0,th0=pretrain(field);p,log=fit(initial,tr,x,y,field,CONFIG['seed']+fi)
        # Fixed original operating score: comparison cannot be optimized on holdout. Small real calibration is exploratory only.
        kind='stage' if field==FIELDS[0] else 'numeric';z=o.forward(xc,p)[0]
        def nll(t):
            q=softmax(z/t,axis=-1);return float(-np.log(np.maximum(q[np.arange(len(yc))[:,None],np.arange(o.HEADS)[None,:],yc],1e-12)).mean())
        temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
        a,s=o.decode(z,kind,temp);sel=o.choose_threshold(a,s,o.strings(yc,kind),target=.01)
        np.savez_compressed(output/f'{field.replace(".","_")}-PRIVATE-still-finetuned.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(t0),threshold=np.array(th0),research_cal_temp=np.array(temp),research_cal_threshold=np.array(sel['threshold']))
        for arm,pp,t,th in [('frozen_prior',initial,t0,th0),('fine_tuned_same_score',p,t0,th0),('fine_tuned_exploratory_calibration',p,temp,sel['threshold'])]:preds[arm].extend(infer(te,xt,pp,t,th,field))
        reports[field]={'initial_weight_sha256':sha(path),'distinct_training_rows':len(tr),'visible_training_rows':sum(r['manual_visibility']=='visible' for r in tr),'calibration_rows':len(cr),'test_rows':len(te),'epochs':log,'real_calibration_candidate':sel,'fit_temperature':temp,'note':'real labels are still images, not footage; small clustered calibration likely insufficient for a safety gate'}
    for k,v in preds.items():dump(output/(k+'-PRIVATE-predictions.json'),v)
    report={'scope':'Private RF100 source TRAIN split still-image fine tuning; original 24 diagnostic images excluded from training/new grouped splits. No video footage, audio, or source pixels published. No claim of independent creators or modern patch.','manifest_sha256':sha(manifest),'prior_exclusion_manifests':[{"sha256":sha(p)} for p in exclude_hashes],'prior_exact_hash_count':len(forbidden_hashes(exclude_hashes)),'config':CONFIG,'split_counts':dict(collections.Counter(r['split'] for r,_ in features)),'group_splits':{s:sorted({r['date_group'] for r,_ in features if r['split']==s}) for s in SPLITS},'exact_cross_split_crop_exclusions':len(rejected),'fields':reports,'locked_test_metrics':{k:metrics(v,truth) for k,v in preds.items()},'real_data_weight_publication':'blocked pending upstream rights review'}
    dump(output/'PRIVATE-training-report.json',report);print(json.dumps(report['locked_test_metrics']),flush=True)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--manifest',required=True);a.add_argument('--images',required=True);a.add_argument('--output',required=True);a.add_argument('--exclude-hashes',required=True,action='append',help='hash-only JSON list or excluded_sha256 array; repeatable');x=a.parse_args();main(x.manifest,x.images,x.output,x.exclude_hashes)
