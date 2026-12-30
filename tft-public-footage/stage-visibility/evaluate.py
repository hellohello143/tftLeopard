import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,sys,collections,hashlib,time,platform
from pathlib import Path
from PIL import Image
import numpy as np,joblib
from gate import *
P=Path(__file__).resolve().parent;W=P.parent.parent;RF=P.parent/'rf100-real-training';PRIV=P/'private'
sys.path.insert(0,str(P.parent/'hud-localizer'));from localizer import raw_candidates
sys.path.insert(0,str(P.parent/'scene-router'));from router import route
sys.path.insert(0,str(P.parent/'training'));from private_still_predictor import predict_crop

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
def read(p,d):assert sha(p)==d;return Image.open(p).convert('RGB')
def split_rows(s):return json.loads((RF/f'{s}-labels.json').read_text())
def source_entries(s):return [r for r in json.loads((RF/'manifest.json').read_text()) if r['split']==s]
def prior_models():
    a=P.parent/'hud-localizer/private';b=P.parent/'scene-router/private';f=json.loads((a/'freeze.json').read_text());g=json.loads((b/'freeze.json').read_text());assert sha(a/'model.joblib')==f['model_sha256'];assert sha(b/'router-weights.joblib')==g['weights_sha256'];return joblib.load(a/'model.joblib'),joblib.load(b/'router-weights.joblib')
def predict_visibility(g,loc,im):
    r=raw_candidates(loc,im)[FIELD];v=score(g,im,r['roi']);return dict(v,roi=r['roi'])
def fit_gate(loc):
    train=[r for r in split_rows('train') if r['field']==FIELD];cal=[r for r in split_rows('calibration') if r['field']==FIELD];g=fit([read(RF/'private'/r['local_name'],r['source_sha256']) for r in train],[r['roi_xyxy'] for r in train],loc['boxes'][FIELD]);positive=[];negative=[]
    for i,r in enumerate(cal):
        im=read(RF/'private'/r['local_name'],r['source_sha256']);positive.append(predict_visibility(g,loc,im)['score'])
        for j,sty in enumerate(TRAIN_STYLES):
            v=occlude(im,r['roi_xyxy'],550000+i*100+j,sty);negative.append(predict_visibility(g,loc,v)['score'])
    # Calibration max positive recall subject to zero synthetic negative accept, not real occlusion assurance.
    vals=[v for v in negative if v is not None];cut=max(.5,float(np.nextafter(max(vals),np.inf))) if vals else .5
    g['threshold']=cut;pos=sum(q is not None and q>=cut for q in positive);neg=sum(q is not None and q>=cut for q in negative)
    dest=PRIV/'stage-visibility.joblib';joblib.dump(g,dest,compress=3);m={'status':'private train/cal gate frozen before heldout source inference','sha256':sha(dest),'train_sources':35,'calibration_sources':7,'train_variants_per_source_positive':3,'train_occlusion_variants_per_source':12,'calibration_synthetic_occlusion_variants':len(negative),'calibration_positive_accepted':pos,'calibration_negative_false_accept':neg,'threshold':cut,'calibration_positive_range':[min(positive),max(positive)],'calibration_negative_max':max(vals) if vals else None,'stage_value_labels_used':False,'native_profile':NATIVE_PROFILE,'new_holdout_styles':['wide_banner','patterned_card']};dump(PRIV/'freeze.json',m);print('FROZEN',m,flush=True);return g,m

def predict_frame(g,loc,scene,original,profile=None):
    try:im=normalize_frame(original,profile)
    except ValueError as e:return {'status':'withheld','reason':str(e),'fields':{}}
    r=route(scene['real'],scene['synthetic'],im,include_probe=False);l=raw_candidates(loc,im);out={}
    for f,p in l.items():
        eligible=f in r['allowed_fields'] and p['roi'] is not None;v=score(g,im,p['roi']) if f==FIELD else None
        if f==FIELD:eligible=eligible and bool(v['accepted'])
        x=predict_crop(im.crop(p['roi']),f) if eligible else {'value':None,'reason':'scene_or_field_gate_withheld'}
        out[f]={'candidate_roi':source_box(p['roi'],original.size),'eligible':eligible,'stage_gate':v,'ocr':x}
    return {'status':'candidate_only','scene':r['scene'],'profile':profile,'fields':out,'game_state':None}
def replay(g,loc,scene):
    test=[];stress=collections.defaultdict(collections.Counter)
    for i,r in enumerate(source_entries('test')):
        im=read(RF/'private'/r['local_name'],r['image_sha256_from_lfs']);p=predict_frame(g,loc,scene,im);test.append(dict(source=r['local_name'],source_sha256=r['image_sha256_from_lfs'],**p));native_stage=raw_candidates(loc,im)[FIELD]['diagnostic_roi']
        # Use frozen predicted native stage ROI, never manual heldout value/position; perturbing around it.
        for j,sty in enumerate(HOLDOUT_STYLES):
            v=occlude(im,native_stage,650000+i*100+j,sty);pred=predict_visibility(g,loc,v);c=stress[sty];c['n']+=1;c['false_visibility_accept']+=pred['accepted'];c['withheld']+=not pred['accepted']
    dump(PRIV/'test-label-free.json',test)
    # Native geometry derived from historical normalization only, not fitting example sources.
    e=P.parent.parent/'tft-vnext-train/visual-acquisition';modern=[]
    for r in json.loads((e/'copilot-example-manifest.json').read_text()):
        im=read(e/'private'/r['local_name'],r['sha256']);p=predict_frame(g,loc,scene,im,NATIVE_PROFILE['name']);modern.append(dict(source=r['local_name'],source_sha256=r['sha256'],**p))
    dump(PRIV/'native-label-free.json',modern)
    return test,stress,modern

def summarize(test,truth):
    gt={(r['local_name'],r['field']):r['manual_ground_truth'] for r in truth};c=collections.defaultdict(collections.Counter)
    for r in test:
        for f,p in r['fields'].items():
            t=gt[r['source'],f];v=p['ocr']['value'];a=c[f];a['n']+=1;a['correct']+=v==t and t is not None;a['wrong']+=t is not None and v is not None and v!=t;a['readable_abstain']+=t is not None and v is None;a['hidden_false_accept']+=t is None and v is not None
    return {f:dict(z) for f,z in c.items()}
def main():
    loc,scene=prior_models();g,m=fit_gate(loc);test,stress,modern=replay(g,loc,scene);print('predictions frozen',sha(PRIV/'test-label-free.json'),sha(PRIV/'native-label-free.json'),flush=True)
    result={'freeze':m,'historical_test':summarize(test,split_rows('test')),'synthetic_occlusion_heldout':{k:dict(v) for k,v in stress.items()},'native_diagnostic':{'images':len(modern),'scene_route_counts':dict(collections.Counter(r.get('scene','unknown') for r in modern)),'eligible_field_counts':dict(collections.Counter(f for r in modern for f,p in r.get('fields',{}).items() if p['eligible'])),'note':'3 explicit native profile diagnostics; no numeric truth used or accuracy claim. Native normalization is experimental, not route approval.'},'test_prediction_sha256':sha(PRIV/'test-label-free.json'),'native_prediction_sha256':sha(PRIV/'native-label-free.json')};dump(P/'aggregate-results.json',result);print(json.dumps(result,indent=2),flush=True)
if __name__=='__main__':main()
