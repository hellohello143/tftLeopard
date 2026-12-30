"""One fixed render-only domain randomization pass for offline TFT recognition.
Training/feature outputs remain private; source and aggregate are shareable.
No gameplay image, target screenshot label, or evaluation pose enters training.
"""
import argparse, hashlib, io, json, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from sklearn.linear_model import LogisticRegression
from board_3d_reference_eval import unit_crop, SIZE
from dense_feature_eval import Embedder, ROOT, RENDERS
from evaluate_dense_diagnostic import load_query_rows, square_rgb
from evaluate_render_discriminant import ranks, sha

def composite(subject, distractor, seed):
    rng=np.random.default_rng(seed);side=int(rng.integers(36,81))
    y,x=np.mgrid[:side,:side]
    palette=np.array([[129,135,135],[100,129,106],[138,116,83],[91,98,132],[111,82,114]])
    c=palette[rng.integers(len(palette))]+rng.uniform(-24,24,3)
    tile=((np.floor((x+2*y)/rng.uniform(12,28))+np.floor((x-2*y)/rng.uniform(14,29)))%2)
    coarse=rng.normal(0,22,(4,4,3)).clip(-60,60)
    noise=np.array(Image.fromarray((coarse+90).astype('uint8')).resize((side,side),Image.Resampling.BILINEAR)).astype(float)-90
    rgb=c+noise+((tile-.5)*rng.uniform(4,26))[:,:,None]+rng.normal(0,4,(side,side,1))
    board=Image.fromarray(np.clip(rgb,0,255).astype('uint8')).convert('RGBA')
    def sprite(obj,frac):
        width,height=obj.size;scale=side*frac/max(width,height)
        s=obj.resize((max(3,round(width*scale)),max(3,round(height*scale))),Image.Resampling.LANCZOS)
        alpha=s.getchannel('A');s=ImageEnhance.Brightness(s.convert('RGB')).enhance(rng.uniform(.66,1.38)).convert('RGBA')
        s.putalpha(alpha);return s
    other=sprite(distractor,rng.uniform(.45,.90))
    dx=round(side*rng.choice([-.10,1.08])-other.width*.5)
    board.alpha_composite(other,(dx,round(side*rng.uniform(.02,.85)-other.height*.5)))
    obj=sprite(subject,rng.uniform(.67,1.04))
    ox=round((side-obj.width)*.5+side*rng.uniform(-.09,.09));oy=round((side-obj.height)*.5+side*rng.uniform(-.10,.10))
    board.alpha_composite(obj,(ox,oy));a=np.array(board.convert('RGB')).astype(float)
    # Small generated spell tint and occasional cropped health bar clutter.
    if rng.random()<.7:
        cx,cy=side*rng.uniform(-.15,1.15,2)
        glow=np.exp(-((x-cx)**2+(y-cy)**2)/(2*(side*rng.uniform(.1,.40))**2))[:,:,None]*rng.uniform(.10,.40)
        a=a*(1-glow)+rng.uniform(60,245,3)*glow
    if rng.random()<.4:
        yy=max(0,min(side-2,round(side*rng.uniform(0,.18)))); xx=round(side*rng.uniform(.1,.49))
        a[yy:yy+max(1,side//25),xx:min(side,xx+round(side*.45))]=[68,123,75]
    im=Image.fromarray(a.clip(0,255).astype('uint8'))
    if rng.random()<.4:im=im.filter(ImageFilter.GaussianBlur(rng.uniform(.25,.7)))
    if rng.random()<.6:
        buf=io.BytesIO(); im.save(buf,format='JPEG',quality=int(rng.integers(48,91)));im=Image.open(io.BytesIO(buf.getvalue())).convert('RGB')
    return np.array(im.resize((SIZE,SIZE),Image.Resampling.BILINEAR))

def main():
    p=argparse.ArgumentParser();p.add_argument('--sources',type=Path,required=True)
    p.add_argument('--aggregate',type=Path,required=True);p.add_argument('--private-weights',type=Path,required=True)
    args=p.parse_args();assert not args.aggregate.exists() and not args.private_weights.exists()
    assert (ROOT/'private').resolve() in args.private_weights.resolve().parents
    directory=ROOT/'private/dense-feature-cache-dino'
    with np.load(directory/'gallery.npz',allow_pickle=False) as g:
        gx,gy,keys=g['dino'],g['labels'],g['keys']
    lookup={}
    for fp in sorted(RENDERS.glob('manifest-*.json')):
        for row in json.loads(fp.read_text()):
            if row['phase']=='gallery':lookup[row['model_key']+'|'+row['file']]=row
    cut=[]
    for key,label in zip(keys,gy):
        r=lookup[str(key)];path=RENDERS/r['file'];assert r['canonical_id']==label and sha(path)==r['sha256']
        cut.append(unit_crop(Image.open(path).convert('RGBA')))
    assert len(cut)==1042 and all(im is not None for im in cut)
    emb=Embedder();aug=[];batch=[];start=time.perf_counter()
    for i,im in enumerate(cut):
        seed=int.from_bytes(hashlib.sha256(('clutter-v1|'+str(keys[i])).encode()).digest()[:8],'big')
        rng=np.random.default_rng(seed);pool=np.flatnonzero(gy!=gy[i]);other=cut[int(rng.choice(pool))]
        batch.append(composite(im,other,seed))
        if len(batch)==4 or i+1==len(cut):
            v,_=emb.batch(batch);aug.extend(v);batch=[]
        if (i+1)%200==0:print('render-only samples embedded',i+1,flush=True)
    x=np.vstack([gx,np.stack(aug)]);y=np.r_[gy,gy]
    clf=LogisticRegression(C=2.0,max_iter=350,class_weight='balanced',solver='lbfgs',random_state=2919)
    clf.fit(x,y,sample_weight=np.full(len(y),.5))
    with np.load(ROOT/'private/dense-dino-linear-classifier.npz',allow_pickle=False) as b:
        ids,bw,bb=b['classes'],b['coef'].T,b['intercept']
    assert np.array_equal(clf.classes_,ids)
    w,b=clf.coef_.astype('float32'),clf.intercept_.astype('float32')
    with args.private_weights.open('xb') as f:
        np.savez_compressed(f,coef=w,intercept=b,classes=ids)
    train_seconds=time.perf_counter()-start
    out={'experiment':'One synthetic clutter crop for each of 1042 train gallery renders + pristine counterpart, shared label and half sample weight each. Fixed seed by source key; DINO logistic C=2. No tuning/retraining from game pixels.',
         'training_rows':len(y),'distinct_gallery_renders':len(gx),'distinct_units':len(ids),
         'real_training_rows':0,'training_seconds':round(train_seconds,3),'private_checkpoint_sha256':sha(args.private_weights),
         'trusted_identity_admissions':0,'scope':'Rank-only; no softmax threshold inherited from baseline. Real diagnostic source boxes already seen, not an independent test. Unknown identity remains unassigned.','cohorts':{}}
    def compare(tag,features,truth):
        out['cohorts'][tag]={'frozen_logistic':ranks(features@bw+bb,ids,np.array(truth)),
                             'clutter_logistic':ranks(features@w.T+b,ids,np.array(truth))}
    for name in ['heldout_normal','heldout_stress']:
        with np.load(directory/(name+'.npz'),allow_pickle=False) as v:
            mask=v['labels']!='';compare(name,v['dino'][mask],v['labels'][mask])
    src=args.sources
    staged=load_query_rows(src/'private',src/'PRIVATE-official-solo-body-review-v3.json')
    ctx=load_query_rows(src/'private',src/'PRIVATE-december-board-body-geometry-v1.json',True,"K'Sante")+load_query_rows(src/'private',src/'PRIVATE-fresh-december-context-body-review.json',True)
    k=json.loads((src/'PRIVATE-penguin-dev-named-body-kobuko.json').read_text());impath=src/k['source_file'];assert sha(impath)==k['source_sha256']
    r=next(a for a in k['rows'] if a['role']=='board_primary');im=Image.open(impath).convert('RGB');roi=im.crop(r['xyxy'])
    assert hashlib.sha256(roi.tobytes()).hexdigest()==r['pixel_sha256']
    kid=next(z['canonical_id'] for z in json.loads((ROOT/'catalog.json').read_text())['rows'] if z['display_name_en_US']==r['label'])
    for tag,rows in [('seen_staged_body',staged),('seen_creator_context',ctx),('seen_card_associated_body',[{'rgb':square_rgb(roi),'id':kid}])]:
        compare(tag,np.vstack([emb.batch([r['rgb']])[0][0] for r in rows]),[r['id'] for r in rows])
    with args.aggregate.open('x') as f:f.write(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__': main()
