import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,hashlib,collections
from pathlib import Path
import numpy as np,joblib
from PIL import Image
from shop_gate import *
P=Path(__file__).resolve().parent;W=P.parent.parent;RF=P.parent/'rf100-real-training';S=P.parent/'scene-router/private';PRIV=P/'private'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    labels=json.loads((S/'manual-train-cal-scenes.json').read_text());manifest=json.loads((RF/'manifest.json').read_text());
    def load(s):
        out=[]
        for r in manifest:
            if r['split']!=s:continue
            p=RF/'private'/r['local_name'];assert sha(p)==r['image_sha256_from_lfs'];out.append((Image.open(p).convert('RGB'),labels[s][r['local_name']]=='board_shop'))
        return out
    tr=load('train');ca=load('calibration');m=fit([a for a,b in tr],[b for a,b in tr]);rows=[]
    for i,(im,y) in enumerate(ca):
        rows.append((raw(m,im),y));rows.append((raw(m,synthetic_cover(im,810000+i)),False))
    cuts=sorted({.5,.6,.7,.8,.9,.95,1.0001,*[float(np.nextafter(p,np.inf)) for p,y in rows if p>=.5]});map=[]
    for t in cuts:map.append((sum(p>=t and not y for p,y in rows),-sum(p>=t and y for p,y in rows),t))
    z=min(map);m['threshold']=z[2];out=PRIV/'shop-gate.joblib';joblib.dump(m,out,compress=3);meta={'model_sha256':sha(out),'time_scope':'historical train only, calibration from historical cal + new original procedural panel covers; no preview pixels or numeric values','train_images':len(tr),'calibration_images':len(ca),'train_variants':m['train_variants'],'train_positive_variants':m['positives'],'cal_visible_accept':-z[1],'cal_wrong_or_occluded_accept':z[0],'cal_negatives':sum(not y for p,y in rows),'threshold':m['threshold'],'status':'frozen before modern v2 inference, no heldout labels or pixels'};(PRIV/'shop-gate-freeze.json').write_text(json.dumps(meta,indent=2)+'\n');print(meta,flush=True)
if __name__=='__main__':main()
