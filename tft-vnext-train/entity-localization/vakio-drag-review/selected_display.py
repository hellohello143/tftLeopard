"""Secondary geometry-only comparison to independently reviewed drag-display boxes."""
from pathlib import Path
import json,hashlib
from evaluate_vakio import score
P=Path(__file__).resolve().parent;E=P.parent
def go():
    d=json.loads((P/'private/frozen-reference.json').read_text());p=E.parents[1]/d['file'];ref=p.parent/'PRIVATE-consensus-vakio-review.json';assert hashlib.sha256(ref.read_bytes()).hexdigest()=='26f954fe1fed60ad2833ebb3772ea978e099ddc84c871f2f7ba2cf41d7e5a630';q=json.loads(ref.read_text());assert q['source_sha256']==d['sha256']
    # Only source-local display geometry, never printed identity/selected name/pips/item labels.
    boxes=[q['panel']['body_selection']['bbox'],q['luna_independent']['selected_body_bbox'],q['consensus']['selected_body_consensus_box']];pred=json.loads((P/'private/predicted-boxes.json').read_text());out={}
    for cap,b in pred.items():
        vals=[max((score(x,gt) for x in b),default=0) for gt in boxes];out[cap]={'max_iou_by_independent_reviewers_and_consensus':[round(v,3) for v in vals],'matched_by_both_reviewers':all(v>=.5 for v in vals[:2]),'matched_consensus_display':vals[2]>=.5,'deployed_cell':None,'unit_id':None}
    return dict(scope='Secondary geometry check on same previously scored source, using only two independently reviewed dragged-display regions and consensus display box. Primary body refs already frozen. No selected identity, item link, possession or cell assignment. Same predictions, no tuning.',results=out)
if __name__=='__main__':print(json.dumps(go(),indent=2))
