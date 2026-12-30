"""Research-only current Set19 offline cropped-image candidate interface.
Uses locally permitted generated-reference feature cache and private linear
checkpoint; never a live game hook, no screen capture, no action automation.
"""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from dense_feature_eval import ROOT,Embedder,MobileEmbedder,feature,SIZE
from candidate_evidence import Catalog
def square(im):
    a=np.asarray(im.convert('RGB'));s=max(1,min(3,min(a.shape[:2])));b=np.r_[a[:s].reshape(-1,3),a[-s:].reshape(-1,3),a[:,:s].reshape(-1,3),a[:,-s:].reshape(-1,3)]
    out=Image.new('RGB',(SIZE,SIZE),tuple(int(z)for z in np.median(b,axis=0)));r=ImageOps.contain(im.convert('RGB'),(SIZE,SIZE));out.paste(r,((SIZE-r.width)//2,(SIZE-r.height)//2));return np.array(out)
def probabilities(z):
    y=np.exp(z-np.max(z));return y/y.sum()
def main():
    p=argparse.ArgumentParser();p.add_argument('crop',type=Path);p.add_argument('--backbone',choices=['dino','mobilenet'],default='dino');p.add_argument('--mode',choices=['logistic','fusion','nearest'],default='logistic');p.add_argument('--evidence-json',type=Path);args=p.parse_args()
    im=Image.open(args.crop);assert max(im.size)<=3000;rgb=square(im)
    start=time.perf_counter_ns();model=Embedder() if args.backbone=='dino' else MobileEmbedder()
    load_ready=time.perf_counter_ns();vec,_=model.batch([rgb]);f=vec[0];feature_done=time.perf_counter_ns()
    agg=ROOT/('PUBLIC-DENSE-3D-AGGREGATE.json' if args.backbone=='dino' else 'PUBLIC-DENSE-MOBILE-AGGREGATE.json'); frozen=json.loads(agg.read_text())
    mode=args.mode if args.mode!='nearest' else ('dino' if args.backbone=='dino' else 'mobilenet')
    variant=next(x for x in frozen['experiments'] if x['mode']==mode and not x['open_set_id_disjoint'])
    if args.mode=='logistic':
        path=ROOT/'private'/('dense-'+args.backbone+'-linear-classifier.npz')
        meta=json.loads((ROOT/'private'/('dense-'+args.backbone+'-classifier-manifest.json')).read_text());assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['weight_sha256']
        with np.load(path,allow_pickle=False) as m:
            ids=m['classes'];score=probabilities(m['coef']@f+m['intercept'])
        score_type='uncalibrated_generated_reference_classifier_softmax'
    else:
        path=ROOT/'private'/('dense-feature-cache-'+args.backbone)/'gallery.npz'
        with np.load(path,allow_pickle=False) as m:
            labels=m['labels'];ids=np.array(sorted(set(labels))); s=m['dino']@f
            if args.mode=='fusion':s=.8*s+.2*(m['palette']@feature(rgb,None))
            score=np.array([s[labels==k].max() for k in ids])
        score_type='generated_reference_cosine_fusion' if args.mode=='fusion' else 'generated_reference_cosine'
    ix=np.argsort(-score,kind='stable')[:5];rank=[{'canonical_id':str(ids[i]),'similarity':float(score[i]),'score_type':score_type}for i in ix]
    gate=rank[0]['similarity']>=variant['threshold'][0] and rank[0]['similarity']-rank[1]['similarity']>=variant['threshold'][1]
    rank_done=time.perf_counter_ns();e=json.loads(args.evidence_json.read_text()) if args.evidence_json else {}
    evidence=Catalog().rank(e|{'visual_candidates':rank})
    out={'reference_patch':'19.2','backbone':args.backbone,'variant':mode,'trusted_visual_identity':False,'trusted_visual_canonical_id':None,'research_gate_would_admit':bool(gate),'source_visible_evidence_resolution':evidence,'timing_ms':{'load_model':(load_ready-start)/1e6,'single_crop_feature':(feature_done-load_ready)/1e6,'load_reference_and_rank':(rank_done-feature_done)/1e6},'warning':'Only local visible post-game body crop input. Synthetic render calibration does not prove real gameplay identity or match-level accuracy. Raw visual shortlist must be reviewed; direct source-name observation is separately typed.'}
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
