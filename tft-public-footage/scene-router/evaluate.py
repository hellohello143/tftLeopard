import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import collections,hashlib,json,time,sys
from pathlib import Path
from PIL import Image
import numpy as np,joblib
from router import *
P=Path(__file__).resolve().parent;W=P.parent.parent;RF=P.parent/'rf100-real-training';PRIV=P/'private'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
def files(split):
    m=json.loads((RF/'manifest.json').read_text());return [r for r in m if r['split']==split]
def read(item):
    p=RF/'private'/item['local_name'];assert sha(p)==item['image_sha256_from_lfs'];return Image.open(p).convert('RGB')
# Independent coarse visual manual annotations from local private contact sheets only.
# No field values or visibility annotation file is loaded. Scene reflects visible card strip vs no strip.
def manual(split):
    if split not in ('train','calibration'):raise ValueError('fit may access only train/cal scene labels')
    data=json.loads((PRIV/'manual-train-cal-scenes.json').read_text());return data[split]
def fit():
    t=files('train');labels=manual('train');c=files('calibration');cal=manual('calibration');real=fit_real([read(r) for r in t],[labels[r['local_name']] for r in t]);synth=fit_synthetic(100000,100)
    # Calibration known scene labels, independent synthetic negative images only.
    rows=[(real_raw(real,read(r)),cal[r['local_name']]) for r in c]
    neg=[real_raw(real,im.resize((640,640),Image.Resampling.BILINEAR)) for im,scene in synthetic_rows(200000,30) if scene not in KNOWN]
    cut_dist=sorted({.3,.4,.5,.6,.7,.8,.9,1.,1.2,1.4,*[d for ((s,p,d),y) in rows]})
    choices=[]
    for a in (.5,.6,.65,.7,.8,.9,.95):
        for b in cut_dist:
            good=sum(p>=a and d<=b and s==y for (s,p,d),y in rows);bad=sum(p>=a and d<=b and s!=y for (s,p,d),y in rows);false=sum(p>=a and d<=b for s,p,d in neg);choices.append((bad+false,-good,b,-a))
    best=min(choices);real['distance_threshold']=best[2];real['score_threshold']=-best[3]
    dest=PRIV/'router-weights.joblib';joblib.dump({'real':real,'synthetic':synth},dest,compress=3)
    md={'status':'frozen before test scenes inspected','weights_sha256':sha(dest),'historical_train':dict(collections.Counter(labels.values())),'historical_calibration':dict(collections.Counter(cal.values())),'calibration_known_correct':-best[1],'calibration_wrong_plus_synthetic_false_route':best[0],'calibration_synthetic_negative':len(neg),'support_distance_threshold':real['distance_threshold'],'score_threshold':real['score_threshold'],'synthetic_train':600,'synthetic_calibration':180,'synthetic_train_seed_range':[100000,100599],'synthetic_calibration_seed_range':[200000,200179],'coarse_manual_annotation_scope':'bottom card strip visible/not visible, not spectator or exact phase','field_values_used':False};dump(PRIV/'freeze.json',md);print('FROZEN',json.dumps(md),flush=True)
    return real,synth,md

def predict_all(real,synth):
    r=[]
    for it in files('test'):
        z=route(real,synth,read(it));r.append(dict(source=it['local_name'],source_sha256=it['image_sha256_from_lfs'],**z))
    dump(PRIV/'test-label-free.json',r);print('test predictions frozen',sha(PRIV/'test-label-free.json'),flush=True)

def synthetic_evaluate(real,synth):
    result=collections.defaultdict(collections.Counter)
    for im,y in synthetic_rows(300000,40):
        s,p=synth_raw(synth,im); rr=route(real,synth,im.resize((640,640),Image.Resampling.BILINEAR));a=result[y];a['n']+=1;a['synthetic_correct']+=s==y;a['synthetic_wrong']+=s!=y;a['synthetic_confident_correct']+=p>=.7 and s==y;a['synthetic_confident_wrong']+=p>=.7 and s!=y;a['synthetic_abstain_at_point7']+=p<.7;a['historical_router_accepted']+=rr['scene']!='unknown';a['historical_router_false_accept_on_unsupported']+=y not in KNOWN and rr['scene']!='unknown'
    return {k:dict(v) for k,v in result.items()}
if __name__=='__main__':
    real,synth,md=fit();predict_all(real,synth);dump(P/'synthetic-aggregate.json',{'source_class':'original procedural footage-like shapes, not TFT','test_seed_range':[300000,300239],'fixed_probe_threshold':.7,'test':synthetic_evaluate(real,synth),'calibration_summary':md});print('SYNTHETIC DONE',flush=True)
