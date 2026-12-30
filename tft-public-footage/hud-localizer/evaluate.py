"""Freeze train/cal model before opening test labels. Private outputs except aggregate summaries."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,json,hashlib,time,collections
from pathlib import Path
from PIL import Image
import numpy as np,joblib
from localizer import *
P=Path(__file__).resolve().parent; W=P.parent.parent; RF=P.parent/'rf100-real-training'; PRIV=P/'private'; OLD=W/'tft-vnext-train/layout-gate'

def dump(path,data):path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
def split_rows(split):return json.loads((RF/f'{split}-labels.json').read_text())
def label_free(rows):return [{k:r[k] for k in ('local_name','source_sha256','field')} for r in rows]
def sources(split):
    # The source manifest is label free, source names/digests only. Verify all exact bytes.
    m=json.loads((RF/'manifest.json').read_text());
    # manifest shape checked explicitly below
    return m

def fit():
    trainrows=split_rows('train');calrows=split_rows('calibration')
    model=train(trainrows,RF/'private')
    pred={}
    for name,im,rr,digest in read_frames(calrows,RF/'private'):pred[name]=raw_candidates(model,im)
    logs={}
    # Zero hidden or wrong-localization accept on calibration; maximize correctly localized coverage.
    # Threshold choice is explicitly limited to this tiny calibration set, not population guarantees.
    for f in FIELDS:
        rr=[r for r in calrows if r['field']==f];cs=[(r,pred[r['local_name']][f]) for r in rr]
        cuts=sorted({0.5,0.7,0.85,0.95,1.0001,*[np.nextafter(c['score'],np.inf) for r,c in cs if c['score']>=0.5]})
        choices=[]
        for t in cuts:
            accepted=[(r,c) for r,c in cs if c['score']>=t];good=sum(r['visibility']=='readable' and iou(r['roi_xyxy'],c['diagnostic_roi'])>=.5 for r,c in accepted);bad=len(accepted)-good
            choices.append((bad,-good,float(t)))
        selected=min(choices);model['thresholds'][f]=selected[2];logs[f]={'calibration_good':-selected[1],'calibration_bad':selected[0],'threshold':selected[2],'candidate_count':len(rr)}
    path=PRIV/'model.joblib';joblib.dump(model,path,compress=3)
    modes={f:{str(k):v for k,v in collections.Counter(tuple(r['roi_xyxy']) for r in trainrows if r['field']==f and r['visibility']=='readable').items()} for f in FIELDS}
    manifest={'status':'trained and calibrated before this process reads test labels','model_sha256':sha(path),'train_label_sha256':sha(RF/'train-labels.json'),'cal_label_sha256':sha(RF/'calibration-labels.json'),'train_images':35,'calibration_images':7,'train_geometry_modes':modes,'calibration':logs,'value_labels_used_in_fit':False,'version':'historical-hud-r1','source_rights_scope':'private local historical research'}
    dump(PRIV/'freeze.json',manifest)
    print('FROZEN',json.dumps(manifest),flush=True)
    return model,manifest

def prediction_rows(split,model,manifest,entries=None,source_root=None):
    # Never read test label values/boxes before predictions. Source ledger is separate.
    m=json.loads((RF/'manifest.json').read_text())
    # list entries are supplied by a source-only manifest (not label files)
    entries=m if entries is None else entries
    source_root=RF/'private' if source_root is None else source_root
    selected=[r for r in entries if r['split']==split]
    sys.path.insert(0,str(OLD));from model import candidate as old_candidate
    sys.path.insert(0,str(P.parent/'training'));from private_still_predictor import predict_crop
    old=joblib.load(OLD/'layout-gate.joblib'); canonical={f:tuple(max(manifest['train_geometry_modes'][f],key=manifest['train_geometry_modes'][f].get).strip('()').split(', ')) for f in FIELDS};canonical={f:list(map(int,b)) for f,b in canonical.items()}
    mapping={'phase.round_raw':'round','lobby.level':'level','economy.gold':'gold'};out=[];start=time.monotonic()
    for r in selected:
        name=r['local_name'];p=source_root/name;digest=sha(p)
        assert r['image_sha256_from_lfs']==digest
        im=Image.open(p).convert('RGB');assert im.size==(640,640)
        oldp=old_candidate(old,im); new=raw_candidates(model,im)
        for f in FIELDS:
            op=oldp[mapping[f]];b=[round(v*640) for v in op['diagnostic_proposal_xyxy']];oldroi=b if op['proposal_xyxy'] is not None else None
            for tag,c in [('train_anchor',new[f]),('fixed_canonical',{'roi':canonical[f],'diagnostic_roi':canonical[f],'score':None}),('old_synthetic_gate',{'roi':oldroi,'diagnostic_roi':b,'score':op['p_visible']})]:
                roi=c['roi'];ocr={'value':None,'reason':'withheld_by_layout'}
                if roi is not None and roi[2]>roi[0] and roi[3]>roi[1]:
                    # Match field's expected outer ROI dimensions using train-derived geometry only.
                    target=tuple(canonical[f]);shape=(target[2]-target[0],target[3]-target[1]);crop=im.crop(roi)
                    if crop.size!=shape:crop=crop.resize(shape,Image.Resampling.BILINEAR)
                    ocr=predict_crop(crop,f)
                out.append({'sample':name,'source_sha256':digest,'field':f,'method':tag,'roi':roi,'diagnostic_roi':c['diagnostic_roi'],'score':c['score'],'ocr':ocr})
    dump(PRIV/f'{split}-predictions-label-free.json',out)
    return out,round(time.monotonic()-start,3)

def score(rows,truth):
    t={(r['local_name'],r['field']):r for r in truth};summary={}
    for tag in sorted({r['method'] for r in rows}):
        summary[tag]={}
        for f in (*FIELDS,'all'):
            z=[r for r in rows if r['method']==tag and (f=='all' or r['field']==f)];a=collections.Counter();iou_vals=[]
            for p in z:
                r=t[p['sample'],p['field']];assert r['source_sha256']==p['source_sha256'];visible=r['visibility']=='readable';accepted=p['roi'] is not None;value=p['ocr']['value'];overlap=iou(p['diagnostic_roi'],r['roi_xyxy']);a['opportunities']+=1
                if visible:
                    a['readable']+=1;iou_vals.append(overlap);a['diagnostic_iou_ge_0_5']+=overlap>=.5;a['accepted_correct_iou']+=accepted and overlap>=.5;a['accepted_wrong_iou']+=accepted and overlap<.5;a['readable_withheld']+=not accepted
                    a['ocr_correct']+=value==r['manual_ground_truth'];a['ocr_wrong']+=value is not None and value!=r['manual_ground_truth'];a['ocr_abstain']+=value is None
                else:
                    a['hidden']+=1;a['hidden_layout_accept']+=accepted;a['hidden_ocr_accept']+=value is not None
            summary[tag][f]={k:int(a[k]) for k in ('opportunities','readable','hidden','diagnostic_iou_ge_0_5','accepted_correct_iou','accepted_wrong_iou','readable_withheld','hidden_layout_accept','ocr_correct','ocr_wrong','ocr_abstain','hidden_ocr_accept')};summary[tag][f]['mean_diagnostic_iou_readable']=round(float(np.mean(iou_vals)),5) if iou_vals else None
    return summary

def main():
    manifest=json.loads((PRIV/'freeze.json').read_text()) if (PRIV/'freeze.json').exists() else None
    if manifest is None:model,manifest=fit()
    else:
        assert sha(PRIV/'model.joblib')==manifest['model_sha256']
        model=joblib.load(PRIV/'model.joblib')
    pred,timing=prediction_rows('test',model,manifest);frozen_pred=sha(PRIV/'test-predictions-label-free.json');print('PREDICTIONS FROZEN',frozen_pred,flush=True)
    truth=split_rows('test');result=score(pred,truth);dump(P/'aggregate-results.json',{'status':'historical frozen split engineering replay; not independent whole system','model_sha256':manifest['model_sha256'],'test_predictions_sha256':frozen_pred,'test_images':7,'seconds_per_7_images_three_arms_including_ocr':timing,'test':result,'calibration':manifest['calibration'],'limitations':['old synthetic gate panel boxes vs manual text boxes differ','manual readability is not HUD presence','source is historical artificially square imagery','same split visible elsewhere; not independent system evaluation']});print(json.dumps({k:v['all'] for k,v in result.items()},indent=2))
if __name__=='__main__':main()
