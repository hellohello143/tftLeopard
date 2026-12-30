"""Independent seeds plus untouched-by-this-trainer historical frame diagnostics."""
from pathlib import Path
from collections import defaultdict
import hashlib,json,time
import numpy as np
from PIL import Image
from localize import detect,match,get_candidates,iou,baseline_box,body_from_offsets
from synthetic import draw_scene
from weights import load
P=Path(__file__).resolve().parent
BASE=P.parents[2]
THRESHOLDS=(.25,.5,.75)

def records_for_frame(rgb,gt_body,gt_marker,model,cutoff,meta):
    t=time.perf_counter()
    pre=detect(rgb,model,cutoff,baseline=True); baseline_runtime=time.perf_counter()-t
    t=time.perf_counter()
    learned=detect(rgb,model,cutoff,baseline=False); learned_runtime=time.perf_counter()-t
    f,proposals=get_candidates(rgb)
    # Prespecified component ablations, never used to select the operating point.
    h,w=rgb.shape[:2]; proposal_index={tuple(b):i for i,b in enumerate(proposals)}
    offsets=model['regressor'].predict(f) if len(f) else []
    hybrid1=[dict(x,estimated_body_xyxy=baseline_box(x['marker_xyxy'],w,h)) for x in learned]
    hybrid2=[dict(x,estimated_body_xyxy=body_from_offsets(x['marker_xyxy'],offsets[proposal_index[tuple(x['marker_xyxy'])]],w,h)) for x in pre]
    p=dict(meta,dimensions=list(rgb.shape[:2][::-1]),gt_body_xyxy=gt_body,gt_marker_xyxy=gt_marker,proposal_count=len(proposals),
           raw_proposal_best_marker_iou=[max((iou(x,g) for x in proposals),default=0.) for g in gt_marker] if gt_marker is not None else None,
           baseline=pre,learned=learned,hybrid_learned_gate_heuristic_box=hybrid1,hybrid_heuristic_gate_learned_box=hybrid2,runtime_s={'baseline':baseline_runtime,'learned':learned_runtime},metrics={})
    for label,preds in (('baseline',pre),('learned',learned),('hybrid_learned_gate_heuristic_box',hybrid1),('hybrid_heuristic_gate_learned_box',hybrid2)):
        p['metrics'][label]={'body':{str(th):dict(zip(('tp','fp','fn'),match([x['estimated_body_xyxy'] for x in preds],gt_body,th))) for th in THRESHOLDS},
                             'marker':{str(th):dict(zip(('tp','fp','fn'),match([x['marker_xyxy'] for x in preds],gt_marker,th))) for th in THRESHOLDS} if gt_marker is not None else None}
    return p
def summarize(rows):
    out={'frames':len(rows),'body_reference_count':sum(len(r['gt_body_xyxy']) for r in rows),
         'marker_reference_count':sum(len(r['gt_marker_xyxy']) for r in rows if r['gt_marker_xyxy'] is not None) if any(r['gt_marker_xyxy'] is not None for r in rows) else None,
         'raw_proposals':sum(r['proposal_count'] for r in rows)}
    if out['marker_reference_count']:
        best=[x for r in rows for x in r['raw_proposal_best_marker_iou']]
        out['raw_proposal_independent_gt_recall_upper_bound_at_0.5']=sum(x>=.5 for x in best)/len(best)
    for method in ('baseline','learned','hybrid_learned_gate_heuristic_box','hybrid_heuristic_gate_learned_box'):
        out[method]={'accepted_candidates':sum(len(x[method]) for x in rows),'runtime_ms_median':1000*float(np.median([x['runtime_s'][method] for x in rows])) if method in ('baseline','learned') else None}
        for family in ('body','marker'):
            if rows[0]['metrics'][method][family] is None:continue
            group={}
            for th in THRESHOLDS:
                agg={k:sum(x['metrics'][method][family][str(th)][k] for x in rows) for k in ('tp','fp','fn')}
                tp,fp,fn=(agg[k] for k in ('tp','fp','fn'))
                group[str(th)]=dict(agg,precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None,f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None)
            out[method][family]=group
    return out
def run(synthetic_only=False):
    model,cutoff=load(P/'weights.npz')
    report={'operating_point':cutoff,'weight_sha256':hashlib.sha256((P/'weights.npz').read_bytes()).hexdigest(),
            'historical_annotation_limit':'RF100 unit-body boxes only; healthbar GT not present. Label-relative false positives, not verified background or complete unit truth. Patch and match IDs unknown; historical diagnostic, never training or calibration; no modern coverage.'}
    allrows=[]
    for split,profile,start,n in [('synthetic_iid','train',300000,80),('synthetic_shift','challenge',400000,80)]:
        rows=[]
        for j in range(n):
            rgb,units=draw_scene(start+j,profile)
            rows.append(records_for_frame(rgb,[list(u['body_xyxy']) for u in units],[list(u['marker_xyxy']) for u in units if not u.get('marker_occluded')],model,cutoff,{'split':split,'seed':start+j,'generated_profile':profile}))
        report[split]=summarize(rows);allrows.extend(rows)
        print(split,json.dumps(report[split]),flush=True)
    if synthetic_only:
        (P/'benchmark_synthetic_only.json').write_text(json.dumps(report,indent=2)+'\n')
        (P/'per_frame_synthetic_only.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in allrows))
        return
    srcroot=BASE/'tft-cloud-test'; references=defaultdict(list)
    for line in (BASE/'tft-intelligence/reference/rf100/boxes.jsonl').read_text().splitlines():
        b=json.loads(line); references[b['image_id']].append(b)
    historical=[]
    for name,split in [('diagnostic_sources.json','historical_dev_diagnostic'),('unused_sources.json','historical_unused_diagnostic')]:
        rows=[]
        for s in json.loads((srcroot/name).read_text()):
            f=srcroot/'private'/s['local_name']; d=hashlib.sha256(f.read_bytes()).hexdigest()
            assert d==s['image_sha256_from_lfs']
            img=Image.open(f).convert('RGB');w,h=img.size
            refs=references[s['image_id']]
            assert len(refs)==s['annotation_count']
            boxes=[[(b['cx']-b['width']/2)*w,(b['cy']-b['height']/2)*h,(b['cx']+b['width']/2)*w,(b['cy']+b['height']/2)*h] for b in refs]
            rows.append(records_for_frame(np.asarray(img),boxes,None,model,cutoff,{'split':split,'local_name':s['local_name'],'source_image_id':s['image_id'],'sha256':d,'source_revision':s['source_revision'],'source_game_patch':s['game_patch'],'source_match_id':s['match_id'],'label_ids':[b['label_id'] for b in refs]}))
        report[split]=summarize(rows);allrows.extend(rows);historical.extend(rows)
        print(split,json.dumps(report[split]),flush=True)
    report['historical_combined']=summarize(historical)
    print('historical_combined',json.dumps(report['historical_combined']),flush=True)
    (P/'benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    (P/'per_frame.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in allrows))
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--synthetic-only',action='store_true');run(parser.parse_args().synthetic_only)
