"""Rebuild and retain a private linear classifier from generated reference vectors.
No pickles, no raw images included. Weights derived from copyrighted game reference
assets are not permitted for public redistribution in this project."""
import argparse,json,hashlib,time
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument('--backbone',choices=['dino','mobilenet'],required=True);a=p.parse_args()
    src=ROOT/'private'/('dense-feature-cache-'+a.backbone)/'gallery.npz'
    with np.load(src,allow_pickle=False) as f:g={k:f[k] for k in f.files}
    assert len(set(g['labels']))==94
    t=time.perf_counter();clf=LogisticRegression(C=2.0,max_iter=350,class_weight='balanced',solver='lbfgs',random_state=2919)
    clf.fit(g['dino'],g['labels']);elapsed=time.perf_counter()-t
    out=ROOT/'private'/('dense-'+a.backbone+'-linear-classifier.npz')
    np.savez_compressed(out,coef=clf.coef_.astype('float32'),intercept=clf.intercept_.astype('float32'),classes=np.asarray(clf.classes_,dtype='U32'))
    report={'scope':'private classifier trained only on generated reference-model crops (not real gameplay screenshots), derived game-art vectors no public redistribution','backbone':a.backbone,'examples':len(g['labels']),'classes':len(clf.classes_),'parameter_count':int(clf.coef_.size+clf.intercept_.size),'iterations':clf.n_iter_.tolist(),'fit_seconds':elapsed,'weight_bytes':out.stat().st_size,'weight_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'gallery_feature_cache_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
    (ROOT/'private'/('dense-'+a.backbone+'-classifier-manifest.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
