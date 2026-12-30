"""Private direct-level adaptation from explicit reviewed RF100 train and separate calibration rows.
No test labels/files in arguments or feature/model training logic. Public synthetic checkpoint is untouched.
"""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS'):os.environ[k]='2'
import argparse,collections,hashlib,json,pathlib,time
import numpy as np
from PIL import Image
from scipy.special import softmax
from scipy.optimize import minimize_scalar
from train_level import HERE,rr,o,augment_features,gen,forward,raw,truths,sha,dump
CONFIG={'epochs':12,'lr':.00020,'anchor_l2':.002,'real_draws_per_epoch':768,'synthetic_replay_per_epoch':768,'seed':963201}
def load_rows(path,images,split,blocked,excluded):
    rows=json.load(open(path));images=pathlib.Path(images).resolve();data=[]
    for r in rows:
        if r['split']!=split:raise ValueError('input manifest contains non-'+split+' row')
        if r['field']!='lobby.level':continue
        if r['source_split']!='train' or r['source_license']!='CC-BY-4.0' or r['source_revision']!='bb86f9450fffa8b0ad4a012b9c41ef7487341aa7':raise ValueError('unverified source')
        if r['source_sha256'] in blocked:raise ValueError('prior seen diagnostic exact source denied')
        if r['source_sha256'] in excluded:continue
        p=(images/r['local_name']).resolve();assert p.is_relative_to(images) and sha(p)==r['source_sha256']
        with Image.open(p) as im:
            im=im.convert('RGB');assert im.size==(640,640)
            crop=im.crop(r['roi_xyxy'])
        w,h=crop.size;roi=crop.crop((15,6,min(30,w),h));x,_=rr.to_features_native(roi,16/9)
        v=r['manual_ground_truth'];vis=r['manual_visibility']
        if vis=='unreadable':continue
        if vis=='visible' and (type(v) is not int or not 1<=v<=10):raise ValueError('invalid label')
        if vis!='visible' and v is not None:raise ValueError('unclear/hidden must be null')
        data.append((r,x,int(v) if vis=='visible' else 0))
    if not data:raise ValueError('empty '+split+' level rows')
    if len({r['source_sha256'] for r,_,_ in data})!=len(data):raise ValueError('duplicate source row')
    return data
def train_fixed(initial,rows,x,y,seed):
    rng=np.random.default_rng(seed);p=[v.copy() for v in initial];p0=[v.copy() for v in initial];m=[np.zeros_like(v) for v in p];v=[np.zeros_like(a) for a in p];step=0;log=[]
    sx,sy,_=gen(4000,seed+7001,o.TRAIN_FONTS,'train');sx=augment_features(sx)
    groups=collections.defaultdict(list)
    for i,r in enumerate(rows):groups[r['date_group']].append(i)
    names=sorted(groups)
    for epoch in range(CONFIG['epochs']):
        ri=np.array([rng.choice(groups[names[int(rng.integers(len(names)))]]) for _ in range(CONFIG['real_draws_per_epoch'])]);si=rng.choice(len(sx),CONFIG['synthetic_replay_per_epoch'],replace=False)
        xx=np.concatenate([x[ri],sx[si]]);yy=np.concatenate([y[ri],sy[si]]);order=rng.permutation(len(xx));loss=0
        for i in range(0,len(xx),128):
            ids=order[i:i+128];z,cache=forward(xx[ids],p);h0,h,h2=cache;q=softmax(z,axis=1);tar=yy[ids]
            loss-=float(np.log(np.maximum(q[np.arange(len(ids)),tar],1e-12)).sum());q[np.arange(len(ids)),tar]-=1
            dz=q/len(ids);d2=(dz@p[4].T)*(h2>0);d1=(d2@p[2].T)*(h>0)
            grads=[h0.T@d1,d1.sum(0),h.T@d2,d2.sum(0),h2.T@dz,dz.sum(0)];step+=1
            for j,g in enumerate(grads):
                g+=CONFIG['anchor_l2']*(p[j]-p0[j]);m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g;p[j]-=CONFIG['lr']*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-7)
        log.append({'epoch':epoch+1,'mixed_train_nll':loss/len(xx),'real_draws_with_replacement':len(ri),'synthetic_draws':len(si)});print(log[-1],flush=True)
    return p,log
def main(train,cal,imgs,prior_hash,exclude_level,output):
    begun=time.monotonic();blocked=set(json.load(open(prior_hash))['excluded_sha256']);excluded=set(json.load(open(exclude_level))['excluded_sha256'])
    assert len(blocked)>=24
    tr=load_rows(train,imgs,'train',blocked,excluded);ca=load_rows(cal,imgs,'calibration',blocked,set())
    if {r['date_group'] for r,_,_ in tr}&{r['date_group'] for r,_,_ in ca}:raise ValueError('train/calibration date groups overlap')
    if len(tr)<8 or len(ca)<4:raise ValueError('insufficient reviewed real crops')
    trr=[r for r,_,_ in tr];x=augment_features(np.stack([xx for _,xx,_ in tr]));y=np.array([yy for _,_,yy in tr])
    xc=augment_features(np.stack([xx for _,xx,_ in ca]));yc=np.array([yy for _,_,yy in ca])
    with np.load(HERE/'level-closedset-synthetic.npz',allow_pickle=False) as f:
        initial=[f[f'p{i}'] for i in range(6)];t0=float(f['temp']);th=float(f['threshold']);sth=float(f['strict_threshold']);mx=f['map_x'];my=f['map_y']
    p,log=train_fixed(initial,trr,x,y,CONFIG['seed'])
    z,_=forward(xc,p)
    def nll(t):
        q=softmax(z/t,axis=1);return float(-np.log(np.maximum(q[np.arange(len(yc)),yc],1e-12)).mean())
    real_temp=float(minimize_scalar(nll,bounds=(.35,5.),method='bounded').x)
    # Seven calibration rows cannot certify real threshold. Retain predeclared synthetic scores for comparative candidates.
    report={'scope':'private actual real source TRAIN still level crops only + generated replay; no test inputs or labels. Calibration: explicit distinct 7-row calibration source group only. Not public or production.','config':CONFIG,'train_manifest_sha256':sha(train),'cal_manifest_sha256':sha(cal),'excluded_level_source_hashes_count':len(excluded),'prior_exclusion_hash_count':len(blocked),'actual_training_distinct_fields':len(tr),'training_visible':int((y!=0).sum()),'training_hidden':int((y==0).sum()),'calibration_readable':int((yc!=0).sum()),'calibration_hidden':int((yc==0).sum()),'train_date_groups':sorted({r['date_group'] for r in trr}),'calibration_date_groups':sorted({r['date_group'] for r,_,_ in ca}),'fit_log':log,'exploratory_real_temperature':real_temp,'real_certified_threshold':None,'calibration_insufficiency':'7 field observations, one date group; no reliable calibrated release threshold','elapsed_seconds':time.monotonic()-begun}
    for name,pp in [('synthetic_before',initial),('private_after',p)]:
        a,s=raw(pp,xc,t0);conf=np.where([v is not None for v in a],np.interp(s,mx,my),0.)
        report[name+'_calibration_audit_same_synth_score']=o.metrics(a,conf,truths(yc),th)
    out=pathlib.Path(output);out.mkdir(exist_ok=False,parents=True)
    np.savez_compressed(out/'level-closedset-PRIVATE-realtuned.npz',**{f'p{i}':w for i,w in enumerate(p)},temp=np.array(t0),threshold=np.array(th),strict_threshold=np.array(sth),map_x=mx,map_y=my,real_cal_temp=np.array(real_temp),real_cal_threshold=np.array(1.01))
    dump(out/'PRIVATE-level-training-report.json',report);print(report,flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser()
    for k in ['train','cal','imgs','prior-hash','exclude-level','output']:a.add_argument('--'+k,required=True)
    x=a.parse_args();main(x.train,x.cal,x.imgs,x.prior_hash,x.exclude_level,x.output)
