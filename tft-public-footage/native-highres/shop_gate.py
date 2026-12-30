"""Historical-only lower panel geometry classifier. No numeric values or preview pixel training."""
import numpy as np
from PIL import Image,ImageDraw
from sklearn.ensemble import ExtraTreesClassifier
import io

def features(im):
    W,H=im.size;crop=im.crop((round(.12*W),round(.785*H),round(.91*W),round(.995*H))).convert('RGB').resize((240,60),Image.Resampling.BILINEAR);rgb=np.array(crop,np.float32)/255;g=rgb@np.array([.299,.587,.114],np.float32);sat=rgb.max(2)-rgb.min(2);dx=np.abs(np.diff(g,axis=1,prepend=g[:,:1]));dy=np.abs(np.diff(g,axis=0,prepend=g[:1,:]));out=[]
    for a in (g,sat,dx,dy):
        out.extend(a.reshape(5,12,12,20).mean((1,3)).ravel());out.extend(a.reshape(5,12,12,20).std((1,3)).ravel());out.extend([a.mean(),a.std(),np.quantile(a,.9)])
    # Repeated lower card slot boundaries and row structure are explicit independent visual features.
    v=dx.mean(0);h=dy.mean(1);out.extend(v.reshape(24,10).mean(1));out.extend(v.reshape(24,10).max(1));out.extend(h.reshape(12,5).mean(1));
    v=v-v.mean();cor=[float(np.correlate(v[:-k],v[k:])[0]/max(1e-6,np.dot(v,v))) for k in range(20,61,4)];out.extend(cor);return np.array(out,np.float32)

def synthetic_cover(im,seed):
    r=np.random.default_rng(seed);im=im.copy();w,h=im.size;a=(round(.09*w),round(.787*h),round(.94*w),h);d=ImageDraw.Draw(im)
    if r.random()<.5:d.rectangle(a,fill=tuple(int(c) for c in r.integers(20,100,3)))
    else:
        z=Image.fromarray(r.integers(0,160,(8,24,3),dtype='uint8')).resize((a[2]-a[0],a[3]-a[1]),Image.Resampling.BILINEAR);im.paste(z,(a[0],a[1]))
    return im

def variants(im):
    yield im
    yield im.resize((1280,720),Image.Resampling.BILINEAR)
    b=io.BytesIO();im.resize((960,540),Image.Resampling.BILINEAR).save(b,'JPEG',quality=65);b.seek(0);yield Image.open(b).convert('RGB')

def fit(ims,labels):
    X=[];Y=[]
    for i,(im,y) in enumerate(zip(ims,labels)):
        for v in variants(im):X.append(features(v));Y.append(y)
        if y:
            for j in range(2):X.append(features(synthetic_cover(im,710000+i*10+j)));Y.append(False)
    m=ExtraTreesClassifier(n_estimators=100,max_depth=11,class_weight='balanced',max_features='sqrt',min_samples_leaf=2,random_state=551,n_jobs=1);m.fit(np.stack(X),Y);return {'classifier':m,'threshold':.5,'train_variants':len(Y),'positives':sum(Y)}
def raw(model,image):return float(model['classifier'].predict_proba(features(image)[None,:])[0,1])
def gate(model,image):
    p=raw(model,image);return {'eligible':bool(p>=model['threshold']),'score':p,'threshold':model['threshold'],'reason':'lower_panel_geometry_candidate' if p>=model['threshold'] else 'shop_absent_or_uncertain'}
