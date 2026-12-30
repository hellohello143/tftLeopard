"""Frozen external replay and viewport stress tests. No source image is emitted."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,time,collections,unittest
from pathlib import Path
import numpy as np,joblib
from PIL import Image,ImageDraw
from localizer import *
from evaluate import prediction_rows,score,dump,split_rows,RF,PRIV,P,W

class DummyClassifier:
    def predict_proba(self,x):return np.tile([.05,.95],(len(x),1))

def synthetic_test(model):
    # Entirely original geometric field fixture, no Riot marks, identity or real frame.
    s=Image.new('RGB',(640,640),(36,35,41));draw=ImageDraw.Draw(s)
    for f in FIELDS:
        for n,b in enumerate(model['boxes'][f]):
            draw.rectangle(b,fill=(60,83,105),outline=(190,179,130));draw.text((b[0]+3,b[1]+2),'10',fill='white')
    mock=dict(model,clf={f:DummyClassifier() for f in FIELDS},thresholds={f:.5 for f in FIELDS})
    configurations=[(640,640,(0,0,640,640)),(1280,720,(280,0,1000,720)),(1920,1080,(420,0,1500,1080)),(900,900,(130,130,770,770)),(400,400,(0,0,400,400))]
    out=[]
    for w,h,v in configurations:
        a,b,c,d=v; canvas=Image.new('RGB',(w,h),'black'); canvas.paste(s.resize((c-a,d-b),Image.Resampling.BILINEAR),(a,b));pred=predict(mock,canvas,v)
        for f in FIELDS:
            expected=map_box(mock['boxes'][f][0],v);assert pred[f]['roi']==expected;out.append({'resolution':[w,h],'viewport':list(v),'field':f,'mapped_correctly':True})
    rejected=[]
    for sz,v in [((1920,1080),None),((640,640),(10,10,20,20)),((640,640),(-1,0,640,640)),((640,640),(0,0,700,700)),((640,640),(0,0,640,360)),((300,300),None)]:
        p=predict(mock,Image.new('RGB',sz),v);assert all(x['roi'] is None and x['accepted_game_state'] is None for x in p.values());rejected.append({'size':sz,'viewport':v,'all_withheld':True})
    return {'synthetic_transform_checks':len(out),'passed':len(out),'unsupported_geometry_checks':len(rejected),'withheld':len(rejected),'note':'Tests coordinate contract with mock scores, not OCR accuracy.'}

def main():
    m=json.loads((PRIV/'freeze.json').read_text());assert sha(PRIV/'model.joblib')==m['model_sha256'];model=joblib.load(PRIV/'model.joblib')
    # External diagnostic identities only; no supplied ROI used during prediction.
    x=json.loads((W/'tft-vnext-train/root-benchmark/prediction-inputs.json').read_text());entries={r['local_name']:{'local_name':r['local_name'],'split':'external','image_sha256_from_lfs':r['source_sha256']} for r in x}
    train_digests={r['source_sha256'] for r in split_rows('train')+split_rows('calibration')}
    assert not train_digests.intersection(e['image_sha256_from_lfs'] for e in entries.values())
    pred,timing=prediction_rows('external',model,m,list(entries.values()),W/'tft-cloud-test/private');digest=sha(PRIV/'external-predictions-label-free.json')
    # Only score after emitting file.
    truth=json.loads((W/'tft-vnext-train/root-benchmark/frozen-ground-truth.json').read_text());truth=[dict(r,visibility='readable' if r['manual_ground_truth'] is not None else 'hidden') for r in truth]
    ext=score(pred,truth)
    # Calibration replay is descriptive, not independent; choose no new thresholds.
    calpred,caltime=prediction_rows('calibration',model,m);cal=score(calpred,split_rows('calibration'))
    # Stress authorized test images in memory with explicit supplied viewport and no ground truth.
    # Compare decisions to the frozen native-resolution output: a robustness consistency test.
    originals=json.loads((PRIV/'test-predictions-label-free.json').read_text());orig={(r['sample'],r['field']):r for r in originals if r['method']=='train_anchor'};stress={}
    for scale in [0.625,1.125,2.0]:
        c=collections.Counter();side=round(640*scale)
        for name in sorted({r['sample'] for r in originals}):
            im=Image.open(RF/'private'/name).convert('RGB');canvas=Image.new('RGB',(side+160,side+48),(0,0,0));v=(80,24,side+80,side+24);canvas.paste(im.resize((side,side),Image.Resampling.BILINEAR),(80,24));p=predict(model,canvas,v)
            for f in FIELDS:
                ref=orig[name,f];k=p[f];c['opportunities']+=1;c['same_acceptance']+=(ref['roi'] is None)==(k['roi'] is None)
                c['same_diagnostic_roi']+=map_box(ref['diagnostic_roi'],v)==k['diagnostic_roi']
        stress[str(scale)]=dict(c)
    out=json.loads((P/'aggregate-results.json').read_text());out.update({'external_diagnostic':ext,'external_predictions_sha256':digest,'external_source_overlap_with_train_cal':0,'external_elapsed_seconds':timing,'calibration_replay':cal,'synthetic_geometry_contract':synthetic_test(model),'heldout_resize_consistency':stress,'external_scope':'12 old diagnostics / 36 fields; localizer did not train on them, but other OCR experiments previously evaluated them; not a fresh end-to-end benchmark'})
    dump(P/'aggregate-results.json',out);print(json.dumps({'external':{k:v['all'] for k,v in ext.items()},'calibration':{k:v['all'] for k,v in cal.items()},'geometry':out['synthetic_geometry_contract'],'resize':stress},indent=2),flush=True)
if __name__=='__main__':main()
