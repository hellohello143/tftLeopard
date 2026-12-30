"""Export unreviewed candidate proposals only. Does not consume benchmark GT fields.
Use alongside source frames that the reviewer is authorized to access.
"""
import argparse,json,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
def run():
    ap=argparse.ArgumentParser();ap.add_argument('--model',choices=('v1','v2'),required=True);a=ap.parse_args()
    d=P if a.model=='v1' else P/'v2'
    weights_hash=hashlib.sha256((d/'weights.npz').read_bytes()).hexdigest()
    source=[json.loads(l) for l in (d/'per_frame.jsonl').read_text().splitlines()]
    lines=[]
    for row in source:
        if not row['split'].startswith('historical_'):continue
        for method in ('baseline','learned','hybrid_learned_gate_heuristic_box','hybrid_heuristic_gate_learned_box') if a.model=='v2' else ('baseline','learned'):
            for i,c in enumerate(row[method]):
                cid=hashlib.sha256(f"{row['source_image_id']}:{a.model}:{method}:{i}".encode()).hexdigest()[:24]
                lines.append(dict(candidate_id=cid,source_id=row['source_image_id'],source_sha256=row['sha256'],source_dimensions=row['dimensions'],source_patch=None,source_match_id=None,model_version=a.model,weights_sha256=weights_hash if method!='baseline' else None,method=method,marker_xyxy=c['marker_xyxy'],estimated_body_xyxy=c['estimated_body_xyxy'],score=c['marker_score'],score_meaning='synthetic marker-likeness' if method in ('learned','hybrid_learned_gate_heuristic_box') else 'passed heuristic stripe thresholds',review_status='unreviewed_candidate',field_hint=['unit.screen_bbox','unit.screen_center'],unit_identity=None,occupancy='unknown',zone='unknown',candidate_list_complete=False,approved_ontology_observation=False))
    (d/'historical_review_queue.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in lines))
    print(len(lines),'candidate-only review records')
if __name__=='__main__':run()
