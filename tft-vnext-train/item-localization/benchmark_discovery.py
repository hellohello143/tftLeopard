"""Additional synthetic broad-ROI localization experiment with no true per-slot position supplied."""
import json,collections
from pathlib import Path
import numpy as np
from item_synthetic import draw_scene
from item_localize import predict_many,iou
from slot_discovery import discover,fixed_grid
from weights import load
P=Path(__file__).resolve().parent
def match(pred,gt,th=.5):
 used=set();hits=0
 for p in pred:
    v,j=max(((iou(p,t),i) for i,t in enumerate(gt) if i not in used),default=(0,-1))
    if v>=th:used.add(j);hits+=1
 return hits,len(pred)-hits,len(gt)-hits
def main():
 model,cut=load(P/'items_weights.npz');tot=collections.defaultdict(lambda:[0,0,0]);rows=[]
 for i in range(60):
    rgb,hints=draw_scene(1400000+i,'challenge');H,W=rgb.shape[:2];groups=collections.defaultdict(list)
    for h in hints:groups[h['container_id']].append(h)
    for group,hs in groups.items():
        hb=[h['hint_xyxy'] for h in hs]
        roi=[max(0,min(b[0] for b in hb)-3),max(0,min(b[1] for b in hb)-3),min(W,max(b[2] for b in hb)+3),min(H,max(b[3] for b in hb)+3)]
        # Supply approximate group region and median noisy hint size only (not individual positions/count to either method).
        size=float(np.median([b[2]-b[0] for b in hb]))
        cand={'fixed_grid':fixed_grid(roi,size),'edge_discovery':discover(rgb,roi,size)}
        truth_all=[h['truth_xyxy'] for h in hs if h['truth_state']!='unknown']
        truth_occupied=[h['truth_xyxy'] for h in hs if h['truth_state']=='occupied']
        results={}
        for name,cs in cand.items():
            out=predict_many(rgb,cs,model,cut,False)
            all_boxes=[c['hint_xyxy'] for c in cs];occ_pred=[o['candidate_bbox_xyxy'] for o in out if o['proposed_state']=='occupied']
            a=match(all_boxes,truth_all);b=match(occ_pred,truth_occupied)
            for mode,value in [('raw_visible_slot',a),('learned_occupied',b)]:
                for k,v in enumerate(value):tot[name+':'+mode][k]+=v
            results[name]={'raw_slot_matches':a,'proposed_occupied_matches':b,'candidates':out}
        rows.append({'seed':1400000+i,'group_id':group,'broad_roi':roi,'approx_size_prior':size,'visible_box_count':len(truth_all),'occupied_box_count':len(truth_occupied),'results':results})
 report={'scope':'Synthetic challenge broad container ROI localization only, prior approximate slot size from noisy group hints; no real full-frame inference, no candidate count known.', 'frames':60,'groups':len(rows),'metrics':{}}
 for k,(tp,fp,fn) in tot.items():
    report['metrics'][k]={'tp':tp,'fp':fp,'fn':fn,'precision':tp/max(1,tp+fp),'recall':tp/max(1,tp+fn),'f1':2*tp/max(1,2*tp+fp+fn)}
 (P/'discovery-benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
 (P/'discovery-per-group.jsonl').write_text(''.join(json.dumps(x,separators=(',',':'))+'\n' for x in rows));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
