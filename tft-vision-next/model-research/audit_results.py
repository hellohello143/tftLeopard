"""Recompute existing OCR result rows, no external packages/media. Run from any directory."""
from collections import Counter
import json
from pathlib import Path
import sys

def audit(records):
    counts=Counter()
    fields={}
    outcomes={}
    for r in records:
        k=(r['source_sha256'],r['field'])
        if k in outcomes: raise ValueError('duplicate opportunity')
        truth=r['manual_ground_truth']
        if 'normalized_candidate' not in r and r.get('candidate') is not None: raise ValueError('missing normalized candidate')
        output=r.get('normalized_candidate')
        status=('not_visible' if output is None else 'false_visible') if truth is None else ('abstained' if output is None else 'correct' if type(truth) == type(output) and output == truth else 'wrong')
        counts[status]+=1; fields.setdefault(k[1],Counter())[status]+=1
        outcomes[k]=status
    return counts,fields,outcomes

def main(root):
    groups={}
    for n in ['ocr-results','dev-ensemble-results','unused-baseline-results','unused-ensemble-results']:
        f=root/(n+'.json'); raw=json.loads(f.read_text())
        counts,fields,outcomes=audit(raw['records'])
        if 'counts' in raw and counts!=Counter(raw['counts']): raise ValueError(n+' header is not the same as the rows')
        groups[n]=(counts,fields,outcomes)
    pairs={}
    for name,left,right in [('development','ocr-results','dev-ensemble-results'),('unused','unused-baseline-results','unused-ensemble-results')]:
        a=groups[left][2];b=groups[right][2]
        if a.keys()!=b.keys(): raise ValueError(name+' rows are not pair matched')
        transitions=Counter(k[1]+' | '+a[k]+' -> '+b[k] for k in a)
        pairs[name]=dict(transitions)
    return {'scope':'oracle visibility/manual-ROI historical still diagnostics only','counts':{n:dict(q[0]) for n,q in groups.items()},'fields':{n:q[1] for n,q in groups.items()},'paired_outcomes':pairs}
if __name__=='__main__': print(json.dumps(main(Path(sys.argv[1])),indent=2))
