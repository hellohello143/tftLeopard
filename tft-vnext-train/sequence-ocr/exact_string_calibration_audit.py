"""Synthetic exact-string calibration audit, distinct map-fit & selective-threshold samples.
Never reads historical screenshots. Every map/threshold is domain-local to generated examples.
"""
import json,numpy as np
from sklearn.isotonic import IsotonicRegression
from train_ocr import dataset,TRAIN_FONTS,TEST_FONTS,forward,decode,strings,metrics,choose_threshold
from predictor import load,HERE

def calibration_stats(scores,out,truth):
    keep=np.array([v is not None for v in out]); q=scores[keep]; y=np.array([a==b and b is not None for a,b in zip(out,truth)],dtype=float)[keep]
    bins=[];ece=0
    for i in range(10):
        k=(q>=i/10)&(q<((i+1)/10) if i<9 else q<=1.)
        if k.any():
            mass=float(k.mean());conf=float(q[k].mean());acc=float(y[k].mean());ece+=mass*abs(conf-acc);bins.append({'interval':[i/10,(i+1)/10],'count':int(k.sum()),'average_score':conf,'correct_fraction':acc})
    return {'candidate_count':int(keep.sum()),'conditional_brier':float(np.mean((q-y)**2)),'conditional_ece_10_equal_width':ece,'bins':bins}

report={'scope':'Synthetic-only exact-string correctness conditional on a grammar-valid candidate. Separate map-fit and threshold-selection disjoint generated samples. No TFT calibrated confidence claim.'}
for kind in ['stage','numeric']:
    m=json.loads((HERE/f'{kind}-metrics.json').read_text());p,t,_=load(kind)
    offset=0 if kind=='stage' else 1000
    map_seed=702037+offset; threshold_seed=804071+offset
    x1,y1=dataset(4000,map_seed,TRAIN_FONTS,kind);x2c,y2c=dataset(4000,threshold_seed,TRAIN_FONTS,kind)
    x=np.concatenate([x1,x2c]);y=np.concatenate([y1,y2c]);half=len(x1)
    out,score=decode(forward(x,p)[0],kind,t);truth=strings(y,kind)
    keep=np.array([v is not None for v in out[:half]]); correct=np.array([a==b and b is not None for a,b in zip(out[:half],truth[:half])],dtype=float)
    iso=IsotonicRegression(out_of_bounds='clip').fit(score[:half][keep],correct[keep])
    conf=iso.predict(score[half:]);conf=np.where(np.array([v is not None for v in out[half:]]),conf,0.)
    sel=choose_threshold(out[half:],conf,truth[half:],target=.01)
    x2,y2=dataset(m['counts']['test_heldout_font'],m['seeds']['test_heldout_font'],TEST_FONTS,kind)
    ot,st=decode(forward(x2,p)[0],kind,t);tt=strings(y2,kind)
    ct=iso.predict(st);ct=np.where(np.array([v is not None for v in ot]),ct,0.)
    report[kind]={'map_fit_samples':half,'map_fit_seed':map_seed,'threshold_selection_samples':len(x)-half,'threshold_selection_seed':threshold_seed,'isotonic_x':iso.X_thresholds_.tolist(),'isotonic_y':iso.y_thresholds_.tolist(),'threshold_selection':sel,'heldout_raw_slot_product':calibration_stats(st,ot,tt),'heldout_isotonic_exact_candidate_score':calibration_stats(ct,ot,tt),'heldout_selective_metrics':metrics(ot,ct,tt,sel['threshold'])}
    print(kind,'ECE',report[kind]['heldout_raw_slot_product']['conditional_ece_10_equal_width'],'->',report[kind]['heldout_isotonic_exact_candidate_score']['conditional_ece_10_equal_width'],flush=True)
(HERE/'exact-string-calibration-audit.json').write_text(json.dumps(report,indent=2)+'\n')
