"""Rank-only rendered-reference discriminant; no gameplay training or admissions.

Fit shared Ledoit-Wolf covariance on within-class residuals of generated DINO
reference features, then evaluate fixed pixel crops. Case counts are not
independent matches. All score vectors and source imagery stay local.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image
from sklearn.covariance import LedoitWolf
from dense_feature_eval import Embedder, ROOT
from evaluate_dense_diagnostic import load_query_rows, square_rgb

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def fit(x, lab):
    keys, group = np.unique(lab, return_inverse=True)
    means = np.stack([x[group == i].mean(0) for i in range(len(keys))])
    lw = LedoitWolf(assume_centered=True).fit(x - means[group])
    weight = lw.precision_ @ means.T
    intercept = -.5 * (means * weight.T).sum(1)
    return keys, weight, intercept, float(lw.shrinkage_)

def ranks(s, labels, names):
    ix = np.argsort(-s, axis=1, kind='stable')
    rank = (labels[ix] == names[:, None]).argmax(axis=1) + 1
    assert np.all(np.isin(names, labels))
    return {'count':len(names),'top1':int((rank==1).sum()),'top3':int((rank<=3).sum()),
            'top10':int((rank<=10).sum()),'mean_reciprocal_rank':float((1/rank).mean())}

def main():
    p=argparse.ArgumentParser();p.add_argument('--sources',type=Path,required=True)
    p.add_argument('--aggregate',type=Path);args=p.parse_args()
    directory = ROOT/'private/dense-feature-cache-dino'
    with np.load(directory/'gallery.npz',allow_pickle=False) as g:
        ids,w,b,shrinkage=fit(g['dino'].astype('float64'),g['labels'])
        gallery_size=len(g['labels'])
    lp=ROOT/'private/dense-dino-linear-classifier.npz'
    assert sha(lp)==json.loads((ROOT/'private/dense-dino-classifier-manifest.json').read_text())['weight_sha256']
    with np.load(lp,allow_pickle=False) as baseline:
        labels,base_w,base_b=baseline['classes'],baseline['coef'].T,baseline['intercept']
    assert np.array_equal(labels,ids)
    out={'experiment':'render-only DINO within-class shrinkage discriminant vs frozen DINO logistic; rank-only',
         'gallery_size':gallery_size,'n_classes':len(ids),'reference_feature_sha256':sha(directory/'gallery.npz'),
         'logistic_weight_sha256':sha(lp),'fitted_covariance_shrinkage':shrinkage,
         'private_gameplay_training_rows':0,'trusted_machine_identities':0,
         'scope':'Generated heldout poses share mesh identifiers with gallery. Real crops are already-seen diagnostics, not independent test data. Source-context examples separate from named board evidence. No threshold, posterior or real acceptance. No locked holdout input. No private weights, source rows or media exported.','cohorts':{}}
    def compare(tag,x,y,notes):
        y=np.asarray(y)
        out['cohorts'][tag]={'scope':notes,'frozen_logistic':ranks(x@base_w+base_b,ids,y),
                             'render_discriminant':ranks(x@w+b,ids,y)}
    for name in ['heldout_normal','heldout_stress']:
        with np.load(directory/(name+'.npz'),allow_pickle=False) as c:
            k=c['labels']!=''
            compare(name,c['dino'][k],c['labels'][k],'Known render labels only; no OOV decisions.')
    src=args.sources
    staged=load_query_rows(src/'private',src/'PRIVATE-official-solo-body-review-v3.json')
    ctx1=load_query_rows(src/'private',src/'PRIVATE-december-board-body-geometry-v1.json',True,"K'Sante")
    ctx2=load_query_rows(src/'private',src/'PRIVATE-fresh-december-context-body-review.json',True)
    k=json.loads((src/'PRIVATE-penguin-dev-named-body-kobuko.json').read_text())
    path=src/k['source_file'];assert sha(path)==k['source_sha256']
    im=Image.open(path).convert('RGB');assert list(im.size)==k['dimensions']
    r=next(q for q in k['rows'] if q['role']=='board_primary');roi=im.crop(r['xyxy'])
    assert hashlib.sha256(roi.tobytes()).hexdigest()==r['pixel_sha256']
    ident=next(row['canonical_id'] for row in json.loads((ROOT/'catalog.json').read_text())['rows'] if row['display_name_en_US']==r['label'])
    emb=Embedder()
    for tag,rows,desc in [('staged_body',staged,'Seven previous diagnostic boxes, including staged focal-source identifications.'),
                          ('december_context',ctx1+ctx2,'Two separate contextual bodies, not on-screen confirmed identities.'),
                          ('december_named_card',[{'rgb':square_rgb(roi),'id':ident}],'One previously reviewed dev board body, associated selected printed card; cross-patch 19.1c vs 19.2.')]:
        # Single crop per forward to match legacy dynamic-quantization diagnostics.
        x=np.vstack([emb.batch([a['rgb']])[0][0] for a in rows])
        compare(tag,x,[a['id'] for a in rows],desc)
    if args.aggregate:
        with args.aggregate.open('x') as f:f.write(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__': main()
