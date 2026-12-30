"""Single independently reviewed exact-source selection diagnostic; frozen DINO."""
from pathlib import Path
import json,hashlib,time
from PIL import Image
import numpy as np
from evaluate_dense_diagnostic import square_rgb
from dense_feature_eval import Embedder,ROOT
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 a=ROOT.parent/'modern-global-acquisition/private/luna-twitch-kurumx'
 p=a/'PRIVATE-consensus-selected-body-frozen.json';assert sha(p.read_bytes())=='8b2ec3136e38c96aaf49443617f2242713014445106eb9874489c7062e9e09b3'
 row=json.loads(p.read_text());f=a/row['source_file'];assert sha(f.read_bytes())==row['source_sha256']
 im=Image.open(f).convert('RGB');assert im.size==(640,360);roi=im.crop(row['body_bbox_xyxy_px']);assert sha(roi.tobytes())==row['root_roi_rgb_sha256']
 cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 emb=Embedder();t=time.perf_counter_ns();v,_=emb.batch([square_rgb(roi)])
 with np.load(cp,allow_pickle=False) as m:
  logits=(v@m['coef'].T+m['intercept'])[0];order=np.argsort(-logits,kind='stable');keys=m['classes'][order].tolist()
 latency=(time.perf_counter_ns()-t)/1e6
 cat=json.loads((ROOT/'catalog.json').read_text());wanted=[s['canonical_id'] for s in cat['rows'] if s['display_name_en_US']==row['printed_name']];assert len(wanted)==1
 rank=keys.index(wanted[0])+1
 out={'source_groups':1,'native_source_size':[640,360],'native_crop_size':list(roi.size),'label':'Qiyana','rank':rank,'classes':len(keys),'top1':int(rank==1),'top3':int(rank<=3),'top10':int(rank<=10),'checkpoint_sha256':sha(cp.read_bytes()),'review_manifest_sha256':sha(p.read_bytes()),'crop_inference_ms':latency,'trusted_identity_assignments':0,'scope':'Two pre-prediction independent source reviewers agree printed Qiyana and unique visible selection ring/cursor-linked body. Exact patch capture unverified. One native low-res crop, no model tuning. Frozen existing square preprocessing resizes only crop for inference; no full-frame resizing. This is a single selected-body diagnostic, not full board detection or competitive match accuracy.'}
 print(json.dumps(out,indent=2))
 with (ROOT/'PUBLIC-FRESH-LOWRES-SELECTED-BODY-AGGREGATE.json').open('x') as o:json.dump(out,o,indent=2)
if __name__=='__main__':main()
