"""Prespecified fresh procedural domain test, added before V2 training completes.
No historical data. Separate from the original fixed suites.
"""
import argparse,sys,json
from pathlib import Path
P=Path(__file__).resolve().parent
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model',choices=('v1','v2'),required=True);a=parser.parse_args()
    # Run each model in a separate invocation so module references cannot mix.
    chosen=P if a.model=='v1' else P/'v2'
    sys.path.insert(0,str(chosen))
    from benchmark import records_for_frame,summarize
    from weights import load
    sys.path.append(str(P/'v2'))
    from domain import draw_domain
    model,threshold=load(chosen/'weights.npz')
    rows=[]
    for seed in range(700000,700080):
        rgb,units=draw_domain(seed)
        rows.append(records_for_frame(rgb,[list(u['body_xyxy']) for u in units],[list(u['marker_xyxy']) for u in units if not u.get('marker_occluded')],model,threshold,{'split':'fresh_randomized_domain','seed':seed,'generated_profile':'domain'}))
    report=summarize(rows)
    (chosen/'fresh_domain_benchmark.json').write_text(json.dumps(report,indent=2)+'\n')
    (chosen/'fresh_domain_per_frame.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
