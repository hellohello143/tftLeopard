"""Frozen original DINO rank-only on two card-associated body diagnostics."""
from pathlib import Path
import json,time
from PIL import Image
import numpy as np
from dense_feature_eval import Embedder,ROOT
from evaluate_dense_diagnostic import square_rgb
from shop_evidence_cascade import sha,pct
def main():
 base=ROOT.parent/'modern-global-acquisition/private'
 f=base/'luna-twitch-janelle/PRIVATE-adjudicated-janelle-panel-bodies.json'
 assert sha(f.read_bytes())=='546edfc4ad18e86f336053939c1f982bb32a3ba2e4018b44acd4d1216dd7ef3c'
 cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 cat=json.loads((ROOT/'catalog.json').read_text());m=Embedder();out=[];times=[]
 with np.load(cp,allow_pickle=False) as z:
  for r in json.loads(f.read_text())['rows']:
   p=(base/r['file']).resolve();assert base.resolve() in p.parents and sha(p.read_bytes())==r['source_sha256']
   im=Image.open(p).convert('RGB');assert list(im.size)==r['source_dimensions'];crop=im.crop(r['body_bbox_xyxy_px']);assert sha(crop.tobytes())==r['body_crop_rgb_sha256']
   t=time.perf_counter_ns();v,_=m.batch([square_rgb(crop)]);scores=(v@z['coef'].T+z['intercept'])[0]
   order=np.argsort(-scores,kind='stable');keys=z['classes'][order].tolist();times.append((time.perf_counter_ns()-t)/1e6)
   expected=[a['canonical_id'] for a in cat['rows'] if a['display_name_en_US']==r['printed_name']];assert len(expected)==1
   out.append({'visible_panel_name':r['printed_name'],'rank':keys.index(expected[0])+1,'native_crop_size':list(crop.size)})
 o={'source_stills':len(out),'conservative_source_groups':1,'native_source_size':[640,360],'class_count':94,'diagnostic_rows':out,'top1':sum(r['rank']==1 for r in out),'top3':sum(r['rank']<=3 for r in out),'top10':sum(r['rank']<=10 for r in out),'warm_crop_p95_ms':pct(times,95),'source_review_manifest_sha256':sha(f.read_bytes()),'trusted_identity_assignments':0,'scope':'Two distinct source stills one creator; printed detail-panel names independently verified, body coordinates supplied by first reviewer then second reviewer corroborated visible cyan/white highlight post-disclosure. Strong card-associated diagnostic, not blind independent body truth, exact capture patch/chronology unverified. Original frozen DINO rank, no tuning or crop reselection; native crops only original model preprocessing.'}
 print(json.dumps(o,indent=2))
 with (ROOT/'PUBLIC-FRESH-JANELLE-CARD-BODIES-AGGREGATE.json').open('x') as f:json.dump(o,f,indent=2)
if __name__=='__main__':main()
