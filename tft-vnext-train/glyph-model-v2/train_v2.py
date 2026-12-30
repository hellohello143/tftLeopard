"""V2 synthetic-only development: line-context glyph training + independent length head."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['OMP_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import io,time,hashlib,json,math,sys
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
import joblib
import synthetic as syn
import glyph_model as gm
ROOT=gm.ROOT

def context_glyphs(n):
    rng=np.random.default_rng(44129);paths=syn.SPLITS['train'][1];X=[];Y=[]
    for i in range(n):
        count=int(rng.integers(1,4))
        if i%4==0:text=f"{rng.integers(1,10)}-{rng.integers(1,10)}"
        elif i%6==0:text=str(rng.choice(["IO","S8","O0","+9","B2","1?","0O","1O","l0","O1","2Z","8B","0-","3S"]))
        else:text=''.join(str(x) for x in rng.integers(0,10,count))
        im,boxes=syn.render(rng,text,paths,with_boxes=True)
        soft=gm.prep(im)
        if soft is None:continue
        for ch,bb in zip(text,boxes):
            if bb is None:continue
            x1,y1,x2,y2=[4*a for a in bb]
            # Vary subpixel segmentation boundaries, retaining the glyph as true positive.
            pad=int(rng.integers(1,6));x1=max(0,x1-pad);y1=max(0,y1-pad);x2=min(soft.shape[1],x2+pad);y2=min(soft.shape[0],y2+pad)
            win=soft[y1:y2,x1:x2];yy,xx=np.nonzero(win>float(rng.uniform(.4,.69)))
            if len(yy)<5:continue
            win=win[max(0,yy.min()-1):yy.max()+2,max(0,xx.min()-1):xx.max()+2]
            X.append(gm.feature(win));Y.append(ch if ch in gm.ALPHABET else "!")
    return np.asarray(X,np.float32),np.asarray(Y)

def sequence_iter(seed,n,paths,field):
    rng=np.random.default_rng(seed)
    for i in range(n):
        unknown=i%4==0
        if unknown:text=str(rng.choice(["","O","IO","X","Lv","$","?","-","II","S","A","1/2","??","--","O0","3S","lO"]))
        elif field=="lobby.level":text=str(rng.integers(1,11))
        elif field=="phase.round_raw":text=f"{rng.integers(1,10)}-{rng.integers(1,10)}"
        else:
            l=int(rng.integers(1,4));text=str(rng.integers(0 if l==1 else 10**(l-1),10**l))
        truth=None if unknown else text if field=="phase.round_raw" else int(text)
        yield field,truth,syn.render(rng,text,paths)

def calibrate_rows(rows):
    bounds={}
    for f in gm.GRAMMAR:
        fr=[r for r in rows if r['field']==f]
        ths=sorted(set([.5,.6,.7,.75,.8,.85,.9,.95,.98]+[r['score'] for r in fr if r['candidate'] is not None]))
        viable=[]
        for th in ths:
            acc=[r for r in fr if r['candidate'] is not None and r['score']>=th]
            good=sum(r['truth'] is not None and r['truth']==r['candidate'] for r in acc)
            if len(acc)>=15 and good/len(acc)>=.98 and not any(r['truth'] is None for r in acc):viable.append((good,len(acc),-th))
        bounds[f]=-max(viable)[2] if viable else float('inf')
    return bounds

def main():
    start=time.monotonic();v1=joblib.load(ROOT.parent/'glyph-model'/'weights.joblib')
    # Independent contextual examples, plus new isolated training seeds. No real image read.
    syn.SPLITS['train']=(66121,syn.SPLITS['train'][1]);X,Y=syn.glyph_set('train',600);X2,Y2=context_glyphs(3000)
    X=np.concatenate([X,X2]);Y=np.concatenate([Y,Y2]);rng=np.random.default_rng(16512);q=rng.permutation(len(Y));X=X[q];Y=Y[q]
    print('train isolated+line-context',len(Y),len(Y2),flush=True)
    mlp=MLPClassifier(hidden_layer_sizes=(80,40),alpha=.004,batch_size=256,max_iter=50,early_stopping=True,n_iter_no_change=6,random_state=16512,learning_rate_init=.001)
    _,encoded=np.unique(Y,return_inverse=True)
    mlp.fit(X,encoded);print('mlp iters',mlp.n_iter_,flush=True)
    syn.SPLITS['glyph_cal']=(29311,syn.SPLITS['glyph_cal'][1]);C,D=syn.glyph_set('glyph_cal',260)
    lin=v1['classifier']
    Clog=np.c_[lin.decision_function(C),np.log(np.clip(mlp.predict_proba(C),1e-8,1))]
    cal=LogisticRegression(C=.7,max_iter=300,random_state=29311).fit(Clog,D)
    w={'classifier':lin,'mlp':mlp,'calibrator':cal,'thresholds':{},'length_heads':{},'version':'2.0','source_scope':'original generic synthetic glyphs and sequences only'}
    paths=syn.SPLITS['train'][1]
    for i,f in enumerate(gm.GRAMMAR):
        XX=[];YY=[]
        for _,truth,im in sequence_iter(90021+i,1100,paths,f):
            XX.append(gm.whole_feature(im));YY.append(0 if truth is None else len(str(truth)))
        head=LogisticRegression(C=.55,max_iter=350,random_state=90021+i).fit(np.array(XX),np.array(YY))
        w['length_heads'][f]=head
    print('trained auxiliary length heads',flush=True)
    # V2 NEW development calibration, separate fonts/seed and untouched V1 test generator.
    rec=[];cal_paths=syn.SPLITS['sequence_cal'][1]
    for i,f in enumerate(gm.GRAMMAR):
        for field,truth,im in sequence_iter(88113+i,400,cal_paths,f):
            d=gm.infer_raw(im,field,w);rec.append({'field':field,'truth':truth,'candidate':d['value'],'score':d['score'],'reason':d['reason']})
    bounds=calibrate_rows(rec);w['thresholds']=bounds
    # Freeze before same untouched synthetic heldout generator; no real truth consulted.
    joblib.dump(w,ROOT/'weights.joblib',compress=3);print('weights frozen',bounds,flush=True)
    T,L=syn.glyph_set('test',230);pred=cal.predict(np.c_[lin.decision_function(T),np.log(np.clip(mlp.predict_proba(T),1e-8,1))])
    te=syn.run_sequences('test',320,w)
    m={'status':'V2 trained synthetic-only, same heldout test seeds and font family as v1','contextual_glyph_count':len(Y2),'glyph_train_total':len(Y),'glyph_calibration_samples':len(D),'heldout_glyph_samples':len(L),
      'heldout_glyph_accuracy':float((pred==L).mean()),'heldout_glyph_by_class':{k:float((pred[L==k]==L[L==k]).mean()) for k in gm.ALPHABET},
      'heldout_glyph_confusion':confusion_matrix(L,pred,labels=gm.ALPHABET).tolist(),'class_order':gm.ALPHABET,
      'sequence_calibration':syn.score(rec,bounds),'sequence_holdout':syn.score(te,bounds),'thresholds':{k:(v if math.isfinite(v) else None) for k,v in bounds.items()},
      'threshold_rule':'same 98% precision + zero unknown accepts + >=15 synthetic calibration accepts; independent new dev calibration',
      'length_train_samples':3300,'elapsed_sec':time.monotonic()-start,'weights_sha256':hashlib.sha256((ROOT/'weights.joblib').read_bytes()).hexdigest(),'v1_weights_sha256':hashlib.sha256((ROOT.parent/'glyph-model'/'weights.joblib').read_bytes()).hexdigest()}
    (ROOT/'synthetic-metrics.json').write_text(json.dumps(m,indent=2,allow_nan=False));(ROOT/'font-manifest.json').write_text(json.dumps(syn.manifest(),indent=2))
    (ROOT/'synthetic-calibration-results.json').write_text(json.dumps(rec,indent=2,allow_nan=False));(ROOT/'synthetic-holdout-results.json').write_text(json.dumps(te,indent=2,allow_nan=False))
    print(json.dumps({k:m[k] for k in ['elapsed_sec','glyph_train_total','heldout_glyph_accuracy','sequence_holdout','thresholds']},indent=2),flush=True)
if __name__=='__main__':main()
