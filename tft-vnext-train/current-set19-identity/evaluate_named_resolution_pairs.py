"""Same-source exact native-resolution pairs, unchanged frozen DINO."""
import json,time
from pathlib import Path
import numpy as np
from PIL import Image
from dense_feature_eval import Embedder,ROOT
from evaluate_dense_diagnostic import square_rgb
from shop_evidence_cascade import sha,pct
def main():
 a=ROOT.parent/'modern-global-acquisition/private';f=a/'luna-twitch-named-upgrades';p=ROOT/'private/named-resolution-pairs-frozen.json'
 cp=ROOT/'private/dense-dino-linear-classifier.npz';assert sha(cp.read_bytes())=='6dd30a78920b6a7011c502eb3adb2febcb4932bb446f5ddb75842540899a26f5'
 cat=json.loads((ROOT/'catalog.json').read_text());m=Embedder();rows=[];times={'low':[],'high':[]}
 with np.load(cp,allow_pickle=False) as z:
  for s in json.loads(p.read_text())['rows']:
   y=[r['canonical_id'] for r in cat['rows'] if r['display_name_en_US']==s['printed_name']];assert len(y)==1
   out={'visible_panel_name':s['printed_name'],'alignment_crop_corr':s['downscale_crop_pearson_corr']}
   for res,base,size in [('low',a,(640,360)),('high',f,(1280,720))]:
    q=base/s[res+'_file'];assert sha(q.read_bytes())==s[res+'_sha'];im=Image.open(q).convert('RGB');assert im.size==size
    crop=im.crop(s[res+'_roi']);assert sha(crop.tobytes())==s[res+'_crop_hash'];t=time.perf_counter_ns();v,_=m.batch([square_rgb(crop)])
    scores=(v@z['coef'].T+z['intercept'])[0];order=np.argsort(-scores,kind='stable');rank=z['classes'][order].tolist().index(y[0])+1;times[res].append((time.perf_counter_ns()-t)/1e6);out[res]={'rank':rank,'native_crop_size':list(crop.size)}
   rows.append(out)
 summary={}
 for k in ('low','high'):
  summary[k]={'top1':sum(r[k]['rank']==1 for r in rows),'top3':sum(r[k]['rank']<=3 for r in rows),'top10':sum(r[k]['rank']<=10 for r in rows),'rank_min':min(r[k]['rank'] for r in rows),'rank_max':max(r[k]['rank'] for r in rows),'warm_crop_p95_ms':pct(times[k],95)}
 result={'resolution_pairs':len(rows),'independent_new_scenes':0,'conservative_creator_groups':2,'checkpoint_sha256':sha(cp.read_bytes()),'paired_frozen_manifest_sha256':sha(p.read_bytes()),'alignment_correlation_min':min(r['alignment_crop_corr'] for r in rows),'metrics':summary,'rank_improved_pairs':sum(r['high']['rank']<r['low']['rank'] for r in rows),'rank_unchanged_pairs':sum(r['high']['rank']==r['low']['rank'] for r in rows),'rank_worsened_pairs':sum(r['high']['rank']>r['low']['rank'] for r in rows),'trusted_identity_assignments':0,'scope':'Three repeated source pairs; 1280 linked preview vs previous 640 preview of same scene, with exact doubled body polygons and both source/crop hashes. No full-frame image upsample. Existing model square crop preprocessing unchanged. Two contextual card-associated bodies (post-disclosure review) and one directly ring-associated body, exact game patch/time/capture dimensions unverified. Not new independent samples; no tuning or promotion. Per-source ranks private.'}
 print(json.dumps(result,indent=2));print('Private local rank details recorded.')
 with (ROOT/'PUBLIC-NAMED-RESOLUTION-PAIRS-AGGREGATE.json').open('x') as o:json.dump(result,o,indent=2)
 with (ROOT/'private/named-resolution-pairs-ranks.json').open('x') as o:json.dump(rows,o,indent=2)
if __name__=='__main__':main()
