"""One native source: frozen body and portrait ranks, never automatic body ID."""
import json,time
from PIL import Image
import numpy as np
from dense_feature_eval import Embedder,ROOT
from evaluate_dense_diagnostic import square_rgb
from icon_retrieval import ReferenceMatcher,features
from shop_evidence_cascade import sha
def main():
 a=ROOT.parent/'modern-global-acquisition/private';p=ROOT/'private/phoenixaa-selected-panel-portrait-frozen.json';s=json.loads(p.read_text())
 path=a/s['source_file'];assert sha(path.read_bytes())==s['source_sha256'];im=Image.open(path).convert('RGB');assert list(im.size)==s['source_dimensions']
 cat=json.loads((ROOT/'catalog.json').read_text());wanted=[r['canonical_id'] for r in cat['rows'] if r['display_name_en_US']==s['printed_name']];assert len(wanted)==1
 cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 body=im.crop(s['body_bbox']);assert sha(body.tobytes())==s['body_hash']
 m=Embedder();t=time.perf_counter_ns();v,_=m.batch([square_rgb(body)])
 with np.load(cp,allow_pickle=False) as z:
  score=(v@z['coef'].T+z['intercept'])[0];order=np.argsort(-score,kind='stable');rank=z['classes'][order].tolist().index(wanted[0])+1
 bt=(time.perf_counter_ns()-t)/1e6
 portrait=im.crop(s['portrait_bbox']);assert sha(portrait.tobytes())==s['portrait_hash'];matcher=ReferenceMatcher(cat,ROOT/'private');th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 t=time.perf_counter_ns();score=(matcher.matrix@features(portrait)).reshape(len(matcher.ids),6).max(1);ix=np.argsort(-score,kind='stable');pr=[matcher.ids[i]for i in ix].index(wanted[0])+1;best=matcher.predict(portrait,th);pt=(time.perf_counter_ns()-t)/1e6
 o={'source_stills':1,'source_groups':1,'native_size':[1280,720],'native_body_crop_size':list(body.size),'native_panel_crop_size':list(portrait.size),'printed_panel_name':s['printed_name'],'body_rank':rank,'panel_rank':pr,'reference_classes':94,'frozen_panel_gate_would_admit':best['canonical_id'] is not None,'frozen_panel_gate_correct':best['canonical_id']==wanted[0],'warm_body_inference_ms':bt,'warm_panel_comparison_ms':pt,'trusted_identity_assignments':0,'frozen_manifest_sha256':sha(p.read_bytes()),'scope':'One genuinely distinct source preview. Two reviewers agree direct selected cyan ring and printed unit detail panel, two star pips and two matching item-square appearances; exact game capture patch/time and ownership unverified. Original 94-class body and official art matcher unchanged, root frozen body crop only, standard portrait strip visually frozen before inference. The name is comparison truth only. No automatic world-body identity, item identity, timeline or rank inferred.'}
 print(json.dumps(o,indent=2))
 with (ROOT/'PUBLIC-FRESH-PHOENIXAA-SELECTED-AGGREGATE.json').open('x') as f:json.dump(o,f,indent=2)
if __name__=='__main__':main()
