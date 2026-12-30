"""Fresh independent synthetic native-resolution stress (no real screenshots)."""
from pathlib import Path
import hashlib,json
from collections import defaultdict
import numpy as np,joblib
import render
from model import candidate
from regional import regional_candidate
from train import truth,iou
P=Path(__file__).resolve().parent
if __name__=='__main__':
 basepath=P/'layout-gate.joblib';regpath=P/'regional/regional-gate.joblib';main=json.loads((P/'manifest.json').read_text());regm=json.loads((P/'regional/manifest.json').read_text())
 assert hashlib.sha256(basepath.read_bytes()).hexdigest()==main['weights_sha256']
 assert hashlib.sha256(regpath.read_bytes()).hexdigest()==regm['regional_weight_sha256']
 base=joblib.load(basepath);reg=joblib.load(regpath)
 render.SPLITS['native_stress']=(700000,100,88,96)
 dims=[(1920,1080),(2560,1440),(1600,900),(1280,1024),(1080,1920)]
 summary=defaultdict(lambda:defaultdict(lambda:defaultdict(lambda:dict(targets=0,true_visible=0,correctly_accepted_visible=0,hidden_false_accept=0,accepted_iou_ge_05=0,occupancy_candidates=0,occupancy_correct=0))))
 rows=[]
 for i in range(100):
  sz=dims[i%len(dims)];render.SIZES=(sz,)
  im,r=render.generate('native_stress',i);r['raw_rgb_sha256']=hashlib.sha256(im.tobytes()).hexdigest()
  for name,preds in [('global_original',candidate(base,im)),('regional',regional_candidate(base,reg,im))]:
   for field,p in preds.items():
    vt=truth(r,field);acc=p['visibility_candidate']=='candidate_visible'
    proposal_iou=iou(r['boxes_xyxy'][field],p['diagnostic_proposal_xyxy']) if vt else None
    for bucket in ('all',f'{sz[0]}x{sz[1]}'):
     z=summary[name][bucket][field];z['targets']+=1;z['true_visible']+=int(vt);z['correctly_accepted_visible']+=int(vt and acc);z['hidden_false_accept']+=int(not vt and acc);z['accepted_iou_ge_05']+=int(vt and acc and proposal_iou>=.5);z['occupancy_candidates']+=int(p['occupancy_candidate'] is not None);z['occupancy_correct']+=int(p['occupancy_candidate'] is not None and p['occupancy_candidate']==r['states'][field])
    rows.append(dict(sample_id=r['sample_id'],dimensions=sz,style_family=r['style_family'],raw_rgb_sha256=r['raw_rgb_sha256'],model=name,field=field,truth=r['states'][field],true_box=r['boxes_xyxy'][field],candidate=p,iou_if_visible=proposal_iou))
 (P/'regional/native-stress.json').write_text(json.dumps(dict(status='fresh original native-size synthetic stress, independent seeds/families; no real pixels; no training or threshold changes',n_frames=100,source_sizes=dims,weights_sha256=[main['weights_sha256'],regm['regional_weight_sha256']],summary=summary,rows=rows),indent=2)+"\n")
 print(json.dumps({name:r['all'] for name,r in summary.items()},indent=2))
