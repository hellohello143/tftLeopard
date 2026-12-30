"""Full Set19 reference retrieval: render-pose holdout + disjoint model-ID OOV stress.
No training on screenshots; no game-art vectors or render data written publicly.
This is offline post-game research, not gameplay assistance."""
from pathlib import Path
import collections,hashlib,json,time
import numpy as np
from PIL import Image
from board_3d_reference_eval import feature,make_input,unit_crop,SIZE
ROOT=Path(__file__).resolve().parent;RENDERS=ROOT/'private/3d-full-renders'
PLAN=ROOT/'FULL-3D-PREDECLARED.json'
def read_data():
    result=[];issues=[];manifest=json.loads((ROOT/'private/3d-full-manifest.json').read_text())
    for model in manifest:
        path=RENDERS/f"manifest-{model['key']}.json"
        if 'sha256' not in model or not path.exists(): issues.append({'key':model['key'],'issue':'missing_source_or_render'});continue
        views=json.loads(path.read_text())
        for r in views:
            p=RENDERS/r['file']; assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
            im=Image.open(p).convert('RGBA')
            category='gallery' if r['pose_request']=='bind' else 'heldout'
            usable=unit_crop(im) is not None
            if not usable:issues.append({'key':model['key'],'issue':'low_quality_render','view':r['file']})
            result.append((r,im,category,usable))
        if len(views)!=5:issues.append({'key':model['key'],'issue':'missing_pose_track','views':len(views)})
    return result,issues,manifest
class Bank:
    def __init__(self,rows,allowed):
        rng=np.random.default_rng(3920); self.ids=sorted(allowed);idx={x:i for i,x in enumerate(self.ids)}
        f=[];labels=[]
        for r,im,phase,ok in rows:
            if not ok or phase!='gallery' or r['canonical_id'] not in allowed:continue
            for _ in range(3):
                rgb,mask=make_input(im,rng,False,False)
                f.append(feature(rgb,mask));labels.append(idx[r['canonical_id']])
        self.f=np.asarray(f,dtype='float32');self.labels=np.asarray(labels)
        self.grouped=[np.where(self.labels==i)[0] for i in range(len(self.ids))]
    def rank(self,rgb):
        scores=self.f@feature(rgb,None)
        class_scores=np.full(len(self.ids),-2.,dtype='float32')
        np.maximum.at(class_scores,self.labels,scores)
        ix=np.argsort(-class_scores,kind='stable')[:3]
        return [(self.ids[int(i)],float(class_scores[i])) for i in ix]
def generated(rows,bank,phase,seed,unknown_ids,stress=False,known_reps=3,include_artificial=True):
    rng=np.random.default_rng(seed);allowed=set(bank.ids);out=[];bad=0
    def add(label,domain,rgb):
        t=time.perf_counter_ns();r=bank.rank(rgb);ms=(time.perf_counter_ns()-t)/1e6
        out.append({'label':label,'kind':domain,'ranks':r,'ms':ms})
    for r,im,p,ok in rows:
        if p!=phase:continue
        ident=r['canonical_id']
        if ident not in allowed and ident not in unknown_ids:continue
        for _ in range(known_reps):
            if not ok:bad+=1;continue
            rgb,_=make_input(im,rng,stress,False)
            if rgb is None:bad+=1;continue
            add(ident if ident in allowed else None,'known' if ident in allowed else 'model_oov',rgb)
    if include_artificial:
        for _ in range(300):
            rgb=np.empty((SIZE,SIZE,3),dtype=np.uint8);rgb[:]=rng.integers(30,210,size=3)
            yy,xx=np.mgrid[:SIZE,:SIZE];blob=((yy-rng.integers(5,35))**2+(xx-rng.integers(5,35))**2)<rng.integers(30,180)
            rgb[blob]=rng.integers(0,255,size=3);add(None,'procedural_oov',rgb)
    return out,bad
def compressed(rows):
    return {'top_score':np.array([r['ranks'][0][1] for r in rows]),'margin':np.array([r['ranks'][0][1]-r['ranks'][1][1] for r in rows]),'known':np.array([r['label'] is not None for r in rows]),'right':np.array([r['ranks'][0][0]==r['label'] for r in rows]),'top3':np.array([r['label'] in [i for i,s in r['ranks']] for r in rows]),'model_oov':np.array([r['kind']=='model_oov' for r in rows]),'procedural_oov':np.array([r['kind']=='procedural_oov' for r in rows]),'latency':np.array([r['ms'] for r in rows])}
def metrics(c,t):
    a=(c['top_score']>=t[0])&(c['margin']>=t[1]);k=c['known'];r=c['right'];m=c['model_oov'];p=c['procedural_oov']
    n=lambda x:int(x.sum())
    good=n(a&k&r);wrong=n(a&k&~r);oov=n(a&~k);kk=n(k);adm=good+wrong+oov
    return {'known':kk,'top1':n(r&k),'top3':n(c['top3']&k),'correct_admitted':good,'wrong_known_admitted':wrong,'known_withheld':n(~a&k),'model_oov':n(m),'model_oov_admitted':n(a&m),'procedural_oov':n(p),'procedural_oov_admitted':n(a&p),'admission_precision':good/adm if adm else None,'known_exact_recall':good/kk if kk else None,'p95_ms':float(np.percentile(c['latency'],95))}
def calibrate(c):
    m=c['model_oov'];p=c['procedural_oov'];options=[]
    for score in np.arange(.72,1.005,.01):
        for margin in np.arange(.005,.205,.005):
            t=(round(float(score),4),round(float(margin),4))
            a=(c['top_score']>=t[0])&(c['margin']>=t[1]);k=c['known'];r=c['right']
            if (a&k&~r).any():continue
            if (a&m).sum()>.01*m.sum() or (a&p).sum()>.01*p.sum():continue
            options.append((int((a&k&r).sum()),-int((a&~k).sum()),-t[0],-t[1],t))
    return max(options)[-1] if options else (1.1,1.1)
def run():
    rows,issues,manifest=read_data();p=json.loads(PLAN.read_text());ids=set(r['canonical_id'] for r,i,phase,ok in rows if ok and phase=='gallery')
    assert len(ids)<=94
    out={'source_build':'19.2','scope':'Reference retrieval on same source models, distinct poses and deterministic synthetic backgrounds. No actual match body labels, no game-trained claims. OOV model IDs separated by canonical identifier (forms inherit canonical group). Input crop assumed.','model_files_verified':sum('sha256' in r for r in manifest),'source_bytes':sum(r.get('bytes',0) for r in manifest),'canonical_gallery_ids_with_usable_views':len(ids),'canonical_ids_missing_usable_gallery':94-len(ids),'usable_heldout_views_without_gallery_class':sum(ok and phase=='heldout' and r['canonical_id'] not in ids for r,i,phase,ok in rows),'usable_heldout_queries_without_gallery_class_per_replication':3*sum(ok and phase=='heldout' and r['canonical_id'] not in ids for r,i,phase,ok in rows),'total_rendered_views':len(rows),'gallery_views':sum(phase=='gallery' for r,i,phase,ok in rows),'heldout_views':sum(phase=='heldout' for r,i,phase,ok in rows),'quality_issues':dict(collections.Counter(x['issue'] for x in issues)),'predeclared_sha256':hashlib.sha256(PLAN.read_bytes()).hexdigest(),'experiments':[]}
    for open_set in (False,True):
        cal_oov=set(p['oov_calibration_ids']) if open_set else set(); test_oov=set(p['oov_evaluation_ids']) if open_set else set()
        allowed=ids-(cal_oov|test_oov)
        bank=Bank(rows,allowed)
        cal,nb=generated(rows,bank,'gallery',p['calibration_seed'],cal_oov,known_reps=3);cc=compressed(cal);th=calibrate(cc)
        test,tb=generated(rows,bank,'heldout',p['test_seed'],test_oov,known_reps=3);tc=compressed(test)
        stress,sb=generated(rows,bank,'heldout',p['stress_seed'],test_oov,True,known_reps=3);sc=compressed(stress)
        out['experiments'].append({'open_set_id_disjoint':open_set,'gallery_canonical_ids':len(allowed),'template_vectors':len(bank.f),'calibration_model_oov_ids':len(cal_oov&ids),'heldout_model_oov_ids':len(test_oov&ids),'thresholds':list(th),'calibration':metrics(cc,th),'heldout_pose_normal':metrics(tc,th),'heldout_pose_stress':metrics(sc,th),'low_quality_calibration_queries':nb,'low_quality_normal_queries':tb,'low_quality_stress_queries':sb})
    (ROOT/'private/full-render-quality-issues.json').write_text(json.dumps(issues,indent=2)+'\n')
    (ROOT/'PUBLIC-FULL-3D-REFERENCE-AGGREGATE.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':run()
