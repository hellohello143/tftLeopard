"""Frozen source-group diagnostic on a previously unseen, association-reviewed ROI."""
import json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
from evaluate_dense_diagnostic import square_rgb
from dense_feature_eval import Embedder,ROOT
def sha(b):return hashlib.sha256(b).hexdigest()
def score():
 f=ROOT/'private/fanstanza-independent-frozen.json';assert sha(f.read_bytes())=='b2d29b5ed6cc884efa29f971c10a7ea2809d4afc96ba0fe422ae9f8cf725f6ba'
 d=json.loads(f.read_text());s=d['body'];r=next(r for r in d['rows'] if r['scene']==s['file']);p=ROOT.parent/'modern-global-acquisition/private/new-source-dec30-unit'/r['file'];assert sha(p.read_bytes())==r['source_hash']
 roi=Image.open(p).convert('RGB').crop(s['roi']);assert sha(roi.tobytes())==s['rgb_sha256']
 weight=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(weight.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 model=Embedder();v,ms=model.batch([square_rgb(roi)])
 with np.load(weight,allow_pickle=False) as m:
  logits=(v@m['coef'].T+m['intercept'])[0];order=np.argsort(-logits,kind='stable');ids=m['classes'][order].tolist()
 cat=json.loads((ROOT/'catalog.json').read_text());c=[a['canonical_id'] for a in cat['rows'] if a['display_name_en_US']==s['printed_name']];assert len(c)==1
 rank=ids.index(c[0])+1
 return {'source_groups':1,'crops':1,'class_count':len(ids),'frozen_model':'DINO dense logistic original; no new fit','previously_unseen_source':True,'group':'Enzo Zalamea/Fanstanza Nov15 Set19 pre-release, stage 3-5','target_name':'Baron Nashor','rank':rank,'first_rank_agreement':int(rank==1),'top3_agreement':int(rank<=3),'top10_agreement':int(rank<=10),'trusted_identity_assignments':0,'live_19_2_games':0,'evidence':'Two pre-prediction reviewers corroborated distinctive central multi-legged body and printed selected Baron Nashor panel; exact selection highlight not established, neighboring bodies overlap. Association diagnostic, not direct body truth. Stage 3-6 combat withheld. Never pool this with labeled competitive game accuracy.'}
if __name__=='__main__':
 o=score();print(json.dumps(o,indent=2))
 with (ROOT/'PUBLIC-FRESH-CARD-ASSOCIATED-BODY-AGGREGATE.json').open('x') as f:json.dump(o,f,indent=2)
