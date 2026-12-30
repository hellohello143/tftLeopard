"""Dense pose-only current-reference recognition experiments.
Frozen DINOv2 ONNX embeddings + train-free reference retrieval, and a private
lightweight classifier fitted solely to generated model-reference crops.
No live-game input or public derived weights; no real screenshots in training.
Run with ONNX Runtime available and CPU threads bounded to one.
"""
import os,sys,json,hashlib,time,collections
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
from sklearn.linear_model import LogisticRegression
from board_3d_reference_eval import make_input,unit_crop,feature,SIZE
from full_board_reference_eval import compressed,metrics,calibrate
ROOT=Path(__file__).resolve().parent
RENDERS=ROOT/'private/3d-dense-renders'
PRE=ROOT/'private/pretrained'
PLAN=json.loads((ROOT/'DENSE-PREDECLARED.json').read_text())
# Both separately pinned public pretrained file provenance and derived game features stay private.
def norm(a,axis=-1):
    a=np.asarray(a,dtype='float32');return a/np.maximum(np.linalg.norm(a,axis=axis,keepdims=True),1e-8)
def foreground(rgb):
    a=rgb.astype('float32')/255; border=np.r_[a[:3].reshape(-1,3),a[-3:].reshape(-1,3),a[:,:3].reshape(-1,3),a[:,-3:].reshape(-1,3)]
    back=np.median(border,axis=0);diff=np.linalg.norm(a-back,axis=2);h,w=diff.shape
    yy,xx=np.mgrid[:h,:w];center=np.exp(-((xx-w*.5)**2/(w*.4)**2+(yy-h*.5)**2/(h*.4)**2)/2)
    return np.clip((diff-.045)/.22,0,1)*center
class Embedder:
    def __init__(self):
        import onnxruntime as ort
        meta=json.loads((PRE/'manifest.json').read_text());path=PRE/meta['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
        opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1;opt.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL;opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.session=ort.InferenceSession(str(path),sess_options=opt,providers=['CPUExecutionProvider'])
        self.name=self.session.get_inputs()[0].name
    @staticmethod
    def prep(rgb):
        # No oracle mask. Estimate soft visible foreground from crop and desaturate
        # clutter instead of deleting uncertain pixels. Keep shape/crop geometry.
        rgb=np.asarray(Image.fromarray(rgb).resize((SIZE,SIZE),Image.Resampling.BILINEAR)); mask=foreground(rgb)
        im=rgb.astype('float32')*(.25+.75*mask[:,:,None])+np.float32(112)*(.75-.75*mask[:,:,None])
        a=np.asarray(Image.fromarray(np.clip(im,0,255).astype('uint8')).resize((224,224),Image.Resampling.LANCZOS),dtype='float32')/255
        a=(a-np.array([.485,.456,.406],dtype='float32'))/np.array([.229,.224,.225],dtype='float32')
        w=np.asarray(Image.fromarray((mask*255).astype('uint8')).resize((16,16),Image.Resampling.BILINEAR),dtype='float32').reshape(-1)/255
        return a.transpose(2,0,1),w
    def batch(self,rgbs):
        pre=[self.prep(x) for x in rgbs];x=np.stack([p[0] for p in pre]).astype('float32');ws=np.stack([p[1] for p in pre])
        t=time.perf_counter_ns();z=self.session.run(None,{self.name:x})[0];ms=(time.perf_counter_ns()-t)/1e6/len(x)
        assert z.shape==(len(x),257,384)
        cls=norm(z[:,0]);patch=norm((z[:,1:]*ws[:,:,None]).sum(axis=1)/(ws.sum(axis=1,keepdims=True)+1e-8))
        return norm(np.concatenate([.80*cls,.60*patch],axis=1)),ms

class MobileEmbedder(Embedder):
    def __init__(self):
        import onnxruntime as ort
        meta=json.loads((PRE/'mobilenet-manifest.json').read_text());path=PRE/meta['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
        opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1;opt.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
        self.session=ort.InferenceSession(str(path),sess_options=opt,providers=['CPUExecutionProvider']);self.name=self.session.get_inputs()[0].name
    def batch(self,rgbs):
        pre=[self.prep(x)[0] for x in rgbs];out=[]
        t=time.perf_counter_ns()
        for a in pre:out.append(self.session.run(None,{self.name:a[None].astype('float32')})[0][0])
        return norm(np.asarray(out)),(time.perf_counter_ns()-t)/1e6/len(pre)

def load_rows():
    allrows=[]; issues=[]; manifests=json.loads((ROOT/'private/3d-full-manifest.json').read_text())
    for m in manifests:
        p=RENDERS/f"manifest-{m['key']}.json"
        if not p.exists():issues.append((m['key'],'missing_render_manifest'));continue
        rr=json.loads(p.read_text())
        base_view_count=sum(not r.get('quality_extra') for r in rr)
        if base_view_count!=13:issues.append((m['key'],'missing_pose_tracks',13-base_view_count))
        for r in rr:
            f=RENDERS/r['file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
            im=Image.open(f).convert('RGBA');ok=unit_crop(im) is not None
            if not ok:issues.append((m['key'],'low_quality',r['file']))
            allrows.append((r,im,ok))
    return allrows,issues,manifests

def add_stress(rgb,rng):
    a=rgb.astype('float32');h,w=a.shape[:2];yy,xx=np.mgrid[:h,:w]
    if rng.random()<.55:
        cx=float(rng.uniform(.1,.9)*w);cy=float(rng.uniform(.15,.9)*h);radius=float(rng.uniform(.12,.35)*w)
        glow=np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*radius**2))[:,:,None]; tint=np.array(rng.choice([0,1,2])==np.arange(3),dtype='float32')*125+55
        a=a*(1-.30*glow)+tint*.30*glow
    a=a+rng.normal(0,4.0,size=a.shape);return np.clip(a,0,255).astype('uint8')
def make_cohort(allrows,cohort,seed):
    rng=np.random.default_rng(seed);out=[];skipped=0
    for r,im,ok in allrows:
        phase=r['phase']
        if cohort in ('gallery','calibration') and phase!='gallery':continue
        if cohort.startswith('heldout') and phase!='heldout':continue
        if cohort=='calibration' and (r['pose_request'],r['azimuth_deg']) not in [('bind',0),('bind',90),('idle',45)]:continue
        if not ok:skipped+=1;continue
        stress=cohort.endswith('stress');rgb,_=make_input(im,rng,stress,False)
        if rgb is None:skipped+=1;continue
        if stress:rgb=add_stress(rgb,rng)
        out.append({'label':r['canonical_id'],'kind':'model','rgb':rgb,'id':r['model_key']+'|'+r['file']})
    if cohort!='gallery':
      for i in range(150):
        rgb=np.empty((SIZE,SIZE,3),dtype=np.uint8);rgb[:]=rng.integers(30,210,size=3)
        yy,xx=np.mgrid[:SIZE,:SIZE];blob=((yy-rng.integers(5,35))**2+(xx-rng.integers(5,35))**2)<rng.integers(30,180)
        rgb[blob]=rng.integers(0,255,size=3);out.append({'label':None,'kind':'procedural_oov','rgb':rgb,'id':'synthetic-negative-'+str(i)})
    return out,skipped

def embed_cohort(records,embedder,tag):
    ds=[];ps=[];lat=[]; labels=[]; kinds=[];keys=[]
    for i in range(0,len(records),4):
        chunk=records[i:i+4];rgb=[r['rgb'] for r in chunk];d,ms=embedder.batch(rgb);ds.extend(d);ps.extend(feature(x,None) for x in rgb);lat.extend([ms]*len(rgb));labels.extend(r['label'] if r['label'] is not None else '' for r in chunk);kinds.extend(r['kind'] for r in chunk);keys.extend(r['id'] for r in chunk)
        if (i//4)%50==0: print('EMBED',tag,i+len(chunk),'/',len(records),flush=True)
    result={'dino':np.asarray(ds,dtype='float32'),'palette':np.asarray(ps,dtype='float32'),'latency_ms':np.asarray(lat,dtype='float32'),'labels':np.asarray(labels),'kinds':np.asarray(kinds),'keys':np.asarray(keys)}
    return result
def ranking_scores(g,q,allowed,mode):
    mask=np.isin(g['labels'],list(allowed));ids=np.array(sorted(allowed));mapid={x:i for i,x in enumerate(ids)};gids=np.array([mapid[x] for x in g['labels'][mask]])
    if mode=='logistic':
        clf=LogisticRegression(C=2.0,max_iter=350,class_weight='balanced',solver='lbfgs',random_state=2919)
        t=time.perf_counter();clf.fit(g['dino'][mask],g['labels'][mask]);training_s=time.perf_counter()-t
        scores=clf.predict_proba(q['dino']);assert list(clf.classes_)==list(ids)
        return ids,scores,training_s
    if mode=='palette':sim=q['palette']@g['palette'][mask].T
    elif mode=='dino':sim=q['dino']@g['dino'][mask].T
    elif mode=='fusion':sim=.8*(q['dino']@g['dino'][mask].T)+.2*(q['palette']@g['palette'][mask].T)
    else:raise ValueError(mode)
    scores=np.full((len(sim),len(ids)),-2.,dtype='float32')
    for i in range(len(ids)):scores[:,i]=sim[:,gids==i].max(axis=1)
    return ids,scores,None

def score_records(g,q,allowed,unknown,mode,clf=None):
    # Closed gallery only allowed classes. OOV IDs fixed by cohort plan.
    use=np.isin(q['labels'],list(allowed|unknown)) | (q['labels']=='')
    subset={k:v[use] for k,v in q.items()}
    start=time.perf_counter_ns();ids,scores,training_s=ranking_scores(g,subset,allowed,mode)
    total=(time.perf_counter_ns()-start)/1e6
    ix=np.argsort(-scores,axis=1,kind='stable')[:,:3];out=[]
    for i,ind in enumerate(ix):
        lab=str(subset['labels'][i]);known=lab in allowed
        kind='known' if known else 'procedural_oov' if not lab else 'model_oov'
        out.append({'label':lab if known else None,'kind':kind,'ranks':[(str(ids[j]),float(scores[i,j])) for j in ind], 'ms':float(subset['latency_ms'][i]) if mode!='palette' else 0.0})
    return out,training_s

def calibrate_general(c,mode):
    # Probability thresholds for logistic; cosine thresholds for embedding/reference.
    candidates=[];m=c['model_oov'];p=c['procedural_oov'];k=c['known'];right=c['right']
    for score in np.arange(.15,1.001,.025) if mode=='logistic' else np.arange(.55,1.002,.015):
      for margin in np.arange(.005,.305,.01):
        t=(round(float(score),4),round(float(margin),4));a=(c['top_score']>=t[0])&(c['margin']>=t[1])
        if (a&k&~right).any() or (a&m).sum()>.01*m.sum() or (a&p).sum()>.01*p.sum():continue
        candidates.append((int((a&k&right).sum()),-int((a&~k).sum()),-t[0],-t[1],t))
    return max(candidates)[-1] if candidates else (1.1,1.1)

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--backbone',choices=['mobilenet','dino'],default='dino');args=parser.parse_args()
    rows,issues,source=load_rows();embedder=Embedder() if args.backbone=='dino' else MobileEmbedder()
    cohorts={};quality={};cache=ROOT/'private'/('dense-feature-cache-'+args.backbone);cache.mkdir(exist_ok=True)
    for tag,seed in [('gallery',PLAN['gallery_seed']),('calibration',PLAN['calibration_seed']),('heldout_normal',PLAN['heldout_normal_seed']),('heldout_stress',PLAN['heldout_stress_seed'])]:
        records,bad=make_cohort(rows,tag,seed);quality[tag]=bad
        path=cache/(tag+'.npz')
        if path.exists():
            with np.load(path,allow_pickle=False) as f:d={k:f[k] for k in f.files}
            assert len(d['labels'])==len(records)
        else:
            d=embed_cohort(records,embedder,tag);np.savez_compressed(path,**d)
        cohorts[tag]=d
    ids=set(cohorts['gallery']['labels']);ids.discard('')
    gallery=cohorts['gallery']; out={'scope':'Current exact 19.2 source models; private generated render-reference training only and no real match pixels in training/calibration. Frozen pretrained feature extractor; same models across novel-pose queries; no gameplay accuracy. All prior actual crop tests now seen-development. Real-derived embeddings/classifier private.','backbone':args.backbone,'source_models':len(source),'canonical_gallery_ids':len(ids),'rendered_views':len(rows),'quality_issues':dict(collections.Counter(x[1] for x in issues)),'missing_pose_track_opportunities':sum(x[2] for x in issues if x[1]=='missing_pose_tracks'),'usable_gallery_views_min_per_id':min(collections.Counter(r['canonical_id'] for r,i,ok in rows if ok and r['phase']=='gallery').values()),'quality_extra_views':sum(r.get('quality_extra',False) for r,i,ok in rows),'cohort_low_quality_excluded':quality,'cohort_counts':{k:len(v['labels']) for k,v in cohorts.items()},'predeclared_sha256':hashlib.sha256((ROOT/'DENSE-PREDECLARED.json').read_bytes()).hexdigest(),'model_source':json.loads((PRE/('manifest.json' if args.backbone=='dino' else 'mobilenet-manifest.json')).read_text()),'experiments':[]}
    # Freeze variants and thresholds before any real screenshot regression query.
    for open_set in (False,True):
        cal_oov=set(PLAN['source_ood_calibration_ids']) if open_set else set();test_oov=set(PLAN['source_ood_heldout_ids']) if open_set else set();allowed=ids-(cal_oov|test_oov)
        for mode in ('palette','dino','fusion','logistic'):
            cal,_=score_records(gallery,cohorts['calibration'],allowed,cal_oov,mode); c=compressed(cal);th=calibrate_general(c,mode)
            test,train_s=score_records(gallery,cohorts['heldout_normal'],allowed,test_oov,mode);t=compressed(test)
            stress,_=score_records(gallery,cohorts['heldout_stress'],allowed,test_oov,mode);s=compressed(stress)
            out['experiments'].append({'mode':mode if args.backbone=='dino' or mode!='dino' else 'mobilenet','open_set_id_disjoint':open_set,'gallery_canonical_ids':len(allowed),'threshold':list(th),'calibration':metrics(c,th),'heldout_normal':metrics(t,th),'heldout_stress':metrics(s,th),'private_logistic_training_seconds':train_s,'latency_note':'Backbone CPU inference per crop calculated from batch duration (not end-to-end); palette row timing not measured in mixed precompute.'})
            print('DENSE_SCORE',mode,open_set,out['experiments'][-1]['heldout_normal'],flush=True)
    (ROOT/('PUBLIC-DENSE-3D-AGGREGATE.json' if args.backbone=='dino' else 'PUBLIC-DENSE-MOBILE-AGGREGATE.json')).write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    # Private model features only. Full classifier can be rebuilt reproducibly.
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
