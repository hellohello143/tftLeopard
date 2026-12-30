"""Run once; full synthetic train/calibration; no historical images read in this script."""
from pathlib import Path
import argparse,json,time
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier,ExtraTreesRegressor
from localize import get_candidates,iou,FEATURE_VERSION,FEATURE_NAMES,match,detect
from synthetic import draw_scene
from domain import draw_domain
from weights import encode,load
import sklearn
P=Path(__file__).resolve().parent
def dataset(start,n,profile='train'):
    for i in range(n):
        yield draw_scene(start+i,profile)
def listless_training(n):
    for rgb,units in dataset(100000,n//3):yield rgb,units
    for j in range(n-n//3):yield draw_domain(500000+j)
def calibration(n):
    for rgb,units in dataset(200000,n//2):yield rgb,units
    for j in range(n-n//2):yield draw_domain(600000+j)
def run(args):
    start=time.time(); X=[];Y=[]; Xreg=[];Yreg=[]; frame_count=0; true_count=0
    for rgb,units in listless_training(args.train_frames):
        f,boxes=get_candidates(rgb);frame_count+=1;true_count+=len(units)
        for v,b in zip(f,boxes):
            best,u=max(((iou(b,u['marker_xyxy']),u) for u in units),key=lambda a:a[0],default=(0,None))
            if .15<best<.40:continue # unlabeled ambiguous candidate
            yes=best>=.40
            X.append(v);Y.append(int(yes))
            if yes:
                cx=(b[0]+b[2])/2;cy=(b[1]+b[3])/2;w=b[2]-b[0]
                bb=u['body_xyxy']; offsets=[(bb[0]-cx)/w,(bb[1]-cy)/w,(bb[2]-cx)/w,(bb[3]-cy)/w]
                Xreg.append(v);Yreg.append(offsets)
        if frame_count%100==0:print('train frames',frame_count,'rows',len(X),'positive',sum(Y),flush=True)
    X=np.asarray(X,dtype=np.float32);Y=np.asarray(Y)
    Xreg=np.asarray(Xreg,dtype=np.float32);Yreg=np.asarray(Yreg)
    if not len(Xreg): raise RuntimeError('No positive proposals')
    params={'n_estimators':64,'max_depth':14,'min_samples_leaf':4,'n_jobs':2,'random_state':123456}
    clf=ExtraTreesClassifier(class_weight='balanced',**params).fit(X,Y)
    reg=ExtraTreesRegressor(**params).fit(Xreg,Yreg)
    model={'classifier':clf,'regressor':reg}
    # Threshold chosen only from independently seeded calibration frames.
    cutoffs=[.10,.20,.30,.40,.50,.60,.70,.80,.90]
    stats={c:[0,0,0] for c in cutoffs};bodystats={c:[0,0,0] for c in cutoffs}
    for rgb,units in calibration(args.cal_frames):
        gt=[u['marker_xyxy'] for u in units if not u.get('marker_occluded')]
        candidates=detect(rgb,model,0)
        for c in cutoffs:
            a,b,d=match([x['marker_xyxy'] for x in candidates if x['marker_score']>=c],gt,.5)
            for j,z in enumerate((a,b,d)):stats[c][j]+=z
            bt,bf,bn=match([x['estimated_body_xyxy'] for x in candidates if x['marker_score']>=c],[u['body_xyxy'] for u in units],.5)
            for j,z in enumerate((bt,bf,bn)):bodystats[c][j]+=z
    def f1(vals):
        t,fp,fn=vals;return 2*t/max(1,2*t+fp+fn)
    cutoff=max(cutoffs,key=lambda x:((f1(stats[x])+f1(bodystats[x]))/2,x))
    np.savez_compressed(P/'weights.npz',**encode(clf,'classifier'),**encode(reg,'regressor'),cutoff=np.array(cutoff),feature_version=np.array(FEATURE_VERSION))
    frozen,cut=load(P/'weights.npz')
    assert cut==cutoff
    clf_err=float(np.max(np.abs(frozen['classifier'].predict_proba(X[:64])-clf.predict_proba(X[:64]))))
    reg_err=float(np.max(np.abs(frozen['regressor'].predict(Xreg[:64])-reg.predict(Xreg[:64]))))
    assert clf_err<1e-9 and reg_err<1e-9
    report=dict(feature_version=FEATURE_VERSION,feature_names=FEATURE_NAMES,training_frames=frame_count,training_seed_start=100000,training_profile='one-third original + two-thirds randomized domain',training_generated_units=true_count,training_proposals=len(X),positive_proposals=int(Y.sum()),negative_proposals=int((Y==0).sum()),ambiguous_proposals_discarded=True,regression_target='relative body bounds normalized by marker core width',classifier='ExtraTreesClassifier balanced class weights',regressor='ExtraTreesRegressor four outputs',hyperparameters=params,calibration_frames=args.cal_frames,calibration_seed_start=200000,threshold=cutoff,threshold_rule='maximize mean(marker and body F1@IoU.5) on mixed synthetic calibration; ties choose stricter',calibration={str(c):{'tp':v[0],'fp':v[1],'fn':v[2],'f1':f1(v)} for c,v in stats.items()},domain_seeds={'train_start':500000,'train_count':args.train_frames-args.train_frames//3,'cal_start':600000,'cal_count':args.cal_frames-args.cal_frames//2},body_calibration={str(c):{'tp':v[0],'fp':v[1],'fn':v[2],'f1':f1(v)} for c,v in bodystats.items()},native_export_max_abs_error={'classifier':clf_err,'regressor':reg_err},elapsed_s=time.time()-start,versions={'numpy':np.__version__,'sklearn':sklearn.__version__},historical_pixels_used_for_training=0)
    (P/'training.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--train-frames',type=int,default=720);parser.add_argument('--cal-frames',type=int,default=140)
    run(parser.parse_args())
