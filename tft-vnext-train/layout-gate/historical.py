"""Frozen model external diagnostic on already-authorized local stills; reads only, no copy."""
import argparse,json,hashlib
from pathlib import Path
from collections import defaultdict
import joblib, numpy as np
from PIL import Image
from model import candidate
from train import iou
P=Path(__file__).resolve().parent
def evaluation(root, modelpath, expected_sha):
 weight_hash=hashlib.sha256(modelpath.read_bytes()).hexdigest()
 if weight_hash!=expected_sha:raise ValueError('model hash is not the frozen manifest hash')
 model=joblib.load(modelpath)
 mapping={'phase.round_raw':'round','lobby.level':'level','economy.gold':'gold'}
 allrows=[];shop=[]
 for split in ('historical_development','historical_unused'):
  if split=='historical_development':
   rec=json.loads((root/'ocr-results.json').read_text())['records']
  else:rec=json.loads((root/'unused_ground_truth.json').read_text())
  groups=defaultdict(list)
  for r in rec: groups[r['frame']].append(r)
  for idx,rows in sorted(groups.items()):
   f=rows[0].get('local_name',f'frame{idx:02}.jpg');path=root/'private'/f
   h=hashlib.sha256(path.read_bytes()).hexdigest()
   if any(r['source_sha256']!=h for r in rows):raise ValueError(f'historical source hash mismatch {f}')
   im=Image.open(path).convert('RGB');w,y=im.size; preds=candidate(model,im)
   for r in rows:
    fld=mapping[r['field']]; p=preds[fld]; vis=r['manual_ground_truth'] is not None; truth=[a/d for a,d in zip(r['roi_xyxy'],[w,y,w,y])]
    b=p['diagnostic_proposal_xyxy'];delta=((.5*((b[0]+b[2])-(truth[0]+truth[2])))**2+(.5*((b[1]+b[3])-(truth[1]+truth[3])))**2)**.5
    allrows.append({"historical_partition":split,"source_asset_id":r['source_id'],"source_sha256":h,"field":fld,"manual_readable_target":vis,"manual_roi_xyxy":truth if vis else None,"visibility_candidate":p['visibility_candidate'],"score_p_visible":p['p_visible'],"raw_state_top":p['raw_state_top'],"raw_state_scores":p['raw_state_scores'],"proposed_xyxy":p['proposal_xyxy'],"diagnostic_xyxy":b,"iou_manual_roi_if_visible":iou(truth,b) if vis else None,"normalized_center_error_if_visible":delta if vis else None,"accepted_game_state":None})
   shop.append({"historical_partition":split,"source_sha256":h,"shop_gt":None,"note":"no manual shop visibility/occupancy annotation in diagnostic; not scorable","candidate":preds['shop']})
 summary={}
 for split in ('historical_development','historical_unused','combined'):
  rows=[r for r in allrows if split=='combined' or r['historical_partition']==split]
  for fld in ('round','level','gold','all'):
   rr=[r for r in rows if fld=='all' or r['field']==fld]
   yes=[r for r in rr if r['manual_readable_target']]
   no=[r for r in rr if not r['manual_readable_target']]
   acc=[r for r in rr if r['visibility_candidate']=='candidate_visible']
   yesacc=[r for r in yes if r['visibility_candidate']=='candidate_visible']
   summary.setdefault(split,{})[fld]={"targets":len(rr),"manual_readable":len(yes),"manual_hidden_or_unreadable":len(no),"candidate_visible":len(acc),"candidate_correct_on_readable":len(yesacc),"candidate_on_hidden_or_unreadable":len(acc)-len(yesacc),"readable_withheld":len(yes)-len(yesacc),"hidden_or_unreadable_withheld":len(no)-(len(acc)-len(yesacc)),"all_proposals_iou_ge_0_5_among_readable":sum(r['iou_manual_roi_if_visible']>=.5 for r in yes),"accepted_proposal_iou_ge_0_5":sum(r['iou_manual_roi_if_visible']>=.5 for r in yesacc),"mean_center_error_all_readable":float(np.mean([r['normalized_center_error_if_visible'] for r in yes])) if yes else None,"always_visible_false_accepts_baseline":len(no),"always_withhold_visible_accepts_baseline":0}
 return {"status":"frozen synthetic model; external diagnostic not independently sampled games","weight_sha256":weight_hash,"summary":summary,"targets":allrows,"shop_unscored":shop,"limitations":["Manual target value non-null is readback/legibility proxy, not exhaustive UI presence labels.","Manual text ROI and generated field panel ROI need not share extent; ROI metrics diagnostic.","12 historical square stills, not unique games, public source may be contaminated for other models; current model never trained on them.","No shop labels, cannot measure real shop emptiness or screen type accuracy.","No historical threshold selection. No final game state emitted."]}
if __name__=='__main__':
 arg=argparse.ArgumentParser();arg.add_argument('--diagnostics',type=Path,required=True);arg.add_argument('--output',type=Path,default=P/'historical-results.json');a=arg.parse_args()
 expected=json.loads((P/'manifest.json').read_text())['weights_sha256'];r=evaluation(a.diagnostics,P/'layout-gate.joblib',expected)
 a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
 print(json.dumps({k:v['all'] for k,v in r['summary'].items()},indent=2))
