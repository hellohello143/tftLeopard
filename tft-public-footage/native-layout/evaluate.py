"""Frozen masked anchor experiment, disjoint transformation seeds, no rights-scoped media output."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,hashlib,time,collections,sys
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,joblib
from localize import *
P=Path(__file__).resolve().parent;W=P.parent.parent;RF=P.parent/'rf100-real-training';PRIV=P/'private'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
def src(split):return [r for r in json.loads((RF/'manifest.json').read_text()) if r['split']==split]
def labels(split):return json.loads((RF/f'{split}-labels.json').read_text())
def load(p,h):assert sha(p)==h;return Image.open(p).convert('RGB')
def train_annotation(rows,name):return {r['field']:r['roi_xyxy'] if r['visibility']=='readable' else None for r in rows if r['local_name']==name}
PANEL={'stage':(150,0,490,72),'shop':(45,480,595,639)}
def transform(im,seed,mode):
    """In memory only: move/scale original authorized training or heldout panel fragments.
    These are controlled perturbations—not new actual layouts, matches, or modern frames.
    Choose all offsets without accessing target labels. Output placement transform metadata separately.
    """
    r=np.random.default_rng(seed);orig=im.copy();out=im.copy();d=ImageDraw.Draw(out);meta={}
    if mode=='identity':return out,{f:(1.,0.,0.) for f in FIELDS}
    for k,old in PANEL.items():
        a,b,c,e=old;d.rectangle(old,fill=tuple(int(x) for x in r.integers(16,95,3)))
    if mode=='occluded':return out,{f:None for f in FIELDS}
    for k,old in PANEL.items():
        a,b,c,e=old;scale=float(r.choice([.82,1.,1.18]));
        if k=='stage':
            dx=int(r.integers(-56,57));dy=int(r.integers(0,31));nw=round((c-a)*scale);nh=round((e-b)*scale);nx=max(0,min(640-nw,a+dx));ny=dy
        else:
            scale=float(r.choice([.82,1.])) if (c-a)*1.18>640 else scale
            nw=round((c-a)*scale);nh=round((e-b)*scale);dx=int(r.integers(-30,31));nx=max(0,min(640-nw,a+dx));ny=(int(r.integers(105,160)) if mode=='top' else max(350,min(640-nh,b-int(r.integers(3,80)))))
        q=orig.crop(old).resize((nw,nh),Image.Resampling.BILINEAR);out.paste(q,(nx,ny));sx=nw/(c-a);sy=nh/(e-b)
        # Width/height rounding may differ fractionally; explicit affine mapping.
        for f in (('phase.round_raw',) if k=='stage' else ('lobby.level','economy.gold')):meta[f]=(sx,sy,nx-a*sx,ny-b*sy)
    return out,meta

def boxmap(b,m):
    if b is None or m is None:return None
    if len(m)==3:return list(b)
    sx,sy,x,y=m;return [round(b[0]*sx+x),round(b[1]*sy+y),round(b[2]*sx+x),round(b[3]*sy+y)]

def gather(model,split,modes,seed):
    out=[];start=time.perf_counter()
    for i,e in enumerate(src(split)):
        im=load(RF/'private'/e['local_name'],e['image_sha256_from_lfs'])
        for j,mode in enumerate(modes):
            v,m=transform(im,seed+i*10+j,mode);placement='historical-top-shop' if mode=='top' else 'historical-bottom';p=candidates(model,v,placement)
            out.append({'name':e['local_name'],'source_sha256':e['image_sha256_from_lfs'],'mode':mode,'transform':m,'predictions':p})
    return out,round(time.perf_counter()-start,3)

def calibrate(model,rows,truth):
    counts={}
    for f in FIELDS:
        data=[]
        for r in rows:
            y=train_annotation(truth,r['name'])[f];target=boxmap(y,r['transform'][f]);p=r['predictions'][f];data.append((target,p))
        cuts=sorted({.5,.6,.7,.8,.85,.9,.95,1.00001,*[float(np.nextafter(p['score'],np.inf)) for y,p in data if p['score'] is not None]});choices=[]
        for t in cuts:
            for margin in [0.,.015,.03,.05,.08,.12]:
                a=[(y,p) for y,p in data if p['score'] is not None and p['score']>=t and p['margin']>=margin];good=sum(y is not None and iou(y,p['diagnostic_roi'])>=.5 for y,p in a);bad=len(a)-good;choices.append((bad,-good,t,margin))
        chosen=min(choices);cfg=model['fields'][f];cfg['threshold']=chosen[2];cfg['margin_threshold']=chosen[3];counts[f]={'correct_accepted':-chosen[1],'wrong_or_hidden_accepted':chosen[0],'threshold':chosen[2],'margin_threshold':chosen[3],'opportunities':len(data),'manual_or_transformed_visible':sum(y is not None for y,p in data)}
    return counts

def score(rows,truth):
    out={}
    for mode in sorted({r['mode'] for r in rows}):
        out[mode]={}
        for f in (*FIELDS,'all'):
            c=collections.Counter();vv=[]
            for r in rows:
                if r['mode']!=mode:continue
                for fld,p in r['predictions'].items():
                    if f!='all' and f!=fld:continue
                    t=train_annotation(truth,r['name'])[fld];y=boxmap(t,r['transform'][fld]);c['n']+=1;c['visible']+=y is not None;c['hidden']+=y is None;c['accepted']+=p['roi'] is not None
                    if y is not None:
                        val=iou(y,p['diagnostic_roi']);vv.append(val);c['diagnostic_iou_ge_0_5']+=val>=.5;c['accepted_iou_ge_0_5']+=p['roi'] is not None and val>=.5;c['accepted_wrong_iou']+=p['roi'] is not None and val<.5;c['visible_withheld']+=p['roi'] is None
                    else:c['hidden_accept']+=p['roi'] is not None
            out[mode][f]=dict(c,mean_iou=round(float(np.mean(vv)),4) if vv else None)
    return out

def main():
    t=src('train');tr=labels('train');ims=[load(RF/'private'/r['local_name'],r['image_sha256_from_lfs']) for r in t];ann=[train_annotation(tr,r['local_name']) for r in t];model=train(ims,ann)
    # Thresholding from 7 calibration sources with three independent layout transformations only.
    cal,elapsed=gather(model,'calibration',['identity','bottom','top','occluded'],800000);cal_summary=calibrate(model,cal,labels('calibration'));path=PRIV/'anchors.joblib';joblib.dump(model,path,compress=3);freeze={'sha256':sha(path),'train_images':35,'calibration_images':7,'calibration_perturbation_seed_start':800000,'test_perturbation_seed_start':900000,'score_thresholds':cal_summary,'template_mask':'entire central text ROI removed; source context templates private','status':'frozen before test source inference','calibration_elapsed_seconds':elapsed};dump(PRIV/'freeze.json',freeze);print('FROZEN',freeze,flush=True)
    te,elapsed=gather(model,'test',['identity','bottom','top','occluded'],900000);dump(PRIV/'test-label-free.json',te);print('TEST FROZEN',sha(PRIV/'test-label-free.json'),flush=True);result=score(te,labels('test'))
    # Persist native exploratory diagnostic predictions before reading coarse labels.
    vp=W/'tft-vnext-train/visual-acquisition';native=[];st=time.perf_counter()
    for r in json.loads((vp/'copilot-example-manifest.json').read_text()):
        im=load(vp/'private'/r['local_name'],r['sha256']);p=predict(model,im,profile='explicit-native-16x9-diagnostic',placement='broad-diagnostic');native.append(dict(name=r['local_name'],source_sha256=r['sha256'],predictions=p))
    dump(PRIV/'native-label-free.json',native);coarse={(r['local_name'],r['field_id']):r for r in json.loads((vp/'PRIVATE-copilot-outer-rois.json').read_text())};c=collections.defaultdict(collections.Counter)
    for r in native:
        for f,p in r['predictions'].items():
            q=coarse[r['name'],f];assert q['source_sha256']==r['source_sha256'];y=q['outer_roi_xyxy_native'];a=c[f];a['n']+=1;a['visible']+=y is not None;a['hidden']+=y is None;a['diagnostic_iou_ge_0_5']+=y is not None and iou(y,p['diagnostic_roi'])>=.5;a['accepted_iou_ge_0_5']+=y is not None and p['roi'] is not None and iou(y,p['roi'])>=.5;a['hidden_accept']+=y is None and p['roi'] is not None;a['accepted_wrong_iou']+=y is not None and p['roi'] is not None and iou(y,p['roi'])<.5
    report={'freeze':freeze,'test':result,'test_elapsed_seconds':elapsed,'test_predictions_sha256':sha(PRIV/'test-label-free.json'),'native_seen_engineering_examples':{f:dict(v) for f,v in c.items()},'native_duration_seconds':round(time.perf_counter()-st,3),'native_prediction_sha256':sha(PRIV/'native-label-free.json'),'scope':'Controlled synthetic panel relocations/scales on private source stills, no new real games. Native 3 Copilot seen diagnostic prior profile failed; coarse geometry only, no numeric OCR / production support claim. Visibility anchors do not prove text readable.'};dump(P/'aggregate-results.json',report);print(json.dumps({'test':{k:v['all'] for k,v in result.items()},'native':report['native_seen_engineering_examples'],'time':elapsed},indent=2),flush=True)
if __name__=='__main__':main()
