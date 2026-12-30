"""One direct selected bench display body and detail portrait rank diagnostic."""
import json,time
from PIL import Image
import numpy as np
from dense_feature_eval import Embedder,ROOT
from evaluate_dense_diagnostic import square_rgb
from icon_retrieval import ReferenceMatcher,features
from shop_evidence_cascade import sha
def main():
 a=ROOT.parent/'modern-global-acquisition/private';p=ROOT/'private/shaunz-panel-body-rank-frozen.json';s=json.loads(p.read_text());f=a/s['source_file'];assert sha(f.read_bytes())==s['source_sha256'];im=Image.open(f).convert('RGB');assert list(im.size)==s['native_size']
 cat=json.loads((ROOT/'catalog.json').read_text());k=[r['canonical_id']for r in cat['rows']if r['display_name_en_US']==s['name']];assert len(k)==1
 cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 crop=im.crop(s['body_bbox']);assert sha(crop.tobytes())==s['body_hash'];emb=Embedder();t=time.perf_counter_ns();v,_=emb.batch([square_rgb(crop)])
 with np.load(cp,allow_pickle=False) as z:
  sc=(v@z['coef'].T+z['intercept'])[0];order=np.argsort(-sc,kind='stable');br=z['classes'][order].tolist().index(k[0])+1
 bt=(time.perf_counter_ns()-t)/1e6
 panel=im.crop(s['panel_bbox']);assert sha(panel.tobytes())==s['panel_hash'];m=ReferenceMatcher(cat,ROOT/'private');th=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())['threshold']
 t=time.perf_counter_ns();sc=(m.matrix@features(panel)).reshape(len(m.ids),6).max(1);ix=np.argsort(-sc,kind='stable');pr=[m.ids[i]for i in ix].index(k[0])+1;gate=m.predict(panel,th);pt=(time.perf_counter_ns()-t)/1e6
 out={'source_stills':1,'native_source_size':[1280,720],'native_body_crop_size':list(crop.size),'native_panel_crop_size':list(panel.size),'reference_classes':94,'printed_panel_name':s['name'],'body_rank':br,'panel_rank':pr,'frozen_panel_would_admit':gate['canonical_id'] is not None,'frozen_panel_correct_gate':gate['canonical_id']==k[0],'warm_body_ms':bt,'warm_panel_ms':pt,'frozen_manifest_sha256':sha(p.read_bytes()),'trusted_identity_assignments':0,'scope':'New original native 1280 source preview, independently reviewed literal printed panel name and direct cyan-outline bench display selected body. Exact root body crop, visually frozen existing panel portrait profile; no competing crop selection. Coaching Double Up source, no actual deployment, player ownership, capture patch or PTS. Original model/reference art matcher and thresholds unchanged. n=1 diagnosis not full-game or automatic board identity.'}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-FRESH-SHAUNZ-SELECTED-RANKS-AGGREGATE.json').open('x')as f:json.dump(out,f,indent=2)
if __name__=='__main__':main()
