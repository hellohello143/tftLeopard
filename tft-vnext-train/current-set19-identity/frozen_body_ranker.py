"""Frozen generated-reference DINO/MobileNet logistic shortlist adapter.
For offline post-game candidate body crops only. Outputs UNKNOWN plus review-only
ranked hypotheses. No real-game threshold promotion; no live capture/actions."""
from pathlib import Path
import hashlib,json,time
import numpy as np
from PIL import Image
from dense_feature_eval import ROOT,Embedder,MobileEmbedder
from query_dense_offline_reference import square
class FrozenBodyRanker:
    def __init__(self,backbone='dino'):
        if backbone not in ('dino','mobilenet'):raise ValueError(backbone)
        self.backbone=backbone;self.model=Embedder() if backbone=='dino' else MobileEmbedder()
        path=ROOT/'private'/('dense-'+backbone+'-linear-classifier.npz')
        self.manifest=json.loads((ROOT/'private'/('dense-'+backbone+'-classifier-manifest.json')).read_text())
        assert hashlib.sha256(path.read_bytes()).hexdigest()==self.manifest['weight_sha256']
        with np.load(path,allow_pickle=False)as x:self.coef=x['coef'];self.intercept=x['intercept'];self.classes=x['classes']
        agg=ROOT/('PUBLIC-DENSE-3D-AGGREGATE.json' if backbone=='dino' else 'PUBLIC-DENSE-MOBILE-AGGREGATE.json')
        self.aggregate_sha256=hashlib.sha256(agg.read_bytes()).hexdigest()
        self.threshold=next(r['threshold']for r in json.loads(agg.read_text())['experiments'] if r['mode']=='logistic' and not r['open_set_id_disjoint'])
    def rank_crops(self,crops,batch_size=4,top_k=5):
        """crops: iterable PIL Image or uint8 HxWx3 array of visible body ROI.
        For historical/current cross-patch sources, caller must retain observed patch separately."""
        if not 1<=batch_size<=8:raise ValueError('bounded batch 1..8')
        if not 1<=top_k<=94:raise ValueError('top_k 1..94')
        crops=list(crops);out=[]
        for i in range(0,len(crops),batch_size):
            chunk=crops[i:i+batch_size];t=time.perf_counter_ns()
            rgbs=[square(im if isinstance(im,Image.Image) else Image.fromarray(np.asarray(im,dtype='uint8')))for im in chunk]
            f,ms=self.model.batch(rgbs)
            z=f@self.coef.T+self.intercept;exp=np.exp(z-z.max(axis=1,keepdims=True));s=exp/exp.sum(axis=1,keepdims=True)
            per_ms=(time.perf_counter_ns()-t)/1e6/len(chunk)
            for row in s:
                ix=np.argsort(-row,kind='stable')[:max(2,top_k)]
                gate=row[ix[0]]>=self.threshold[0] and row[ix[0]]-row[ix[1]]>=self.threshold[1]
                out.append({'canonical_id':None,'trusted_visual_identity':False,'requires_review':True,
                            'candidate_rank':[{'canonical_id':str(self.classes[j]),'score':float(row[j]),'score_type':'uncalibrated_generated_reference_classifier_softmax'}for j in ix[:top_k]],
                            'research_gate_would_admit':bool(gate),'reference_patch':'19.2','backbone':self.backbone,
                            'classifier_sha256':self.manifest['weight_sha256'],'generated_calibration_sha256':self.aggregate_sha256,'synthetic_threshold':self.threshold,
                            'batch_amortized_crop_ms':per_ms,'backbone_inference_ms':ms})
        return out
