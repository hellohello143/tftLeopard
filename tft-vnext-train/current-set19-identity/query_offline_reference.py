"""Research-only offline crop query. Accepts local still image, never a live game.
Returns a research shortlist, not a trusted game-state assertion. No online access;
references established by the pinned catalog and locally permitted cache."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
from icon_retrieval import ReferenceMatcher
from full_board_reference_eval import Bank,read_data,SIZE
ROOT=Path(__file__).resolve().parent

def shortlist(crop,domain):
    if domain=='shop':
        cat=json.loads((ROOT/'catalog.json').read_text())
        r=ReferenceMatcher(cat,ROOT/'private'); agg=json.loads((ROOT/'PUBLIC-REFERENCE-AGGREGATE.json').read_text())
        scores=r.rank(crop);t=agg['threshold']; gate=scores[0][1]>=t['score'] and scores[0][1]-scores[1][1]>=t['margin']
    else:
        rows,issues,manifest=read_data();ids={r['canonical_id'] for r,im,p,ok in rows if ok and p=='gallery'}
        r=Bank(rows,ids);agg=json.loads((ROOT/'PUBLIC-FULL-3D-REFERENCE-AGGREGATE.json').read_text());t=agg['experiments'][0]['thresholds']
        scores=r.rank(np.asarray(crop.resize((SIZE,SIZE),Image.Resampling.LANCZOS)));gate=scores[0][1]>=t[0] and scores[0][1]-scores[1][1]>=t[1]
    # Never treat a generated-calibration threshold as verified match-board confidence.
    # Human/post-game review or future independent validation is required for promotion.
    return {'patch_reference':'19.2','domain':domain,'trusted_canonical_id':None,'candidate_shortlist':[{'canonical_id':k,'similarity':s} for k,s in scores],'research_gate_would_admit':bool(gate),'trusted':False,'requires_review':True,'warning':'Reference-only retrieval. Input has to be a visible, manually localized postgame crop; hidden scenes and real-match accuracy have not passed a release gate.'}
def main():
    p=argparse.ArgumentParser();p.add_argument('crop',type=Path);p.add_argument('--domain',choices=['shop','board'],required=True);args=p.parse_args()
    assert args.crop.is_file();im=Image.open(args.crop).convert('RGB');assert max(im.size)<=3000
    print(json.dumps(shortlist(im,args.domain),indent=2))
if __name__=='__main__':main()
