"""Post-experiment attribution of missed generated Japanese geometry; no retuning."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'level-lexical-oracle-audit'))
import evaluate as e
from rows import proposals
c=Counter()
for h,fp,jpeg,v in product((6,8,10),e.FONTS,(False,True),(5,9,10)):
    im,b,d=e.render('レベル '+str(v),fp,h,jpeg,True)
    old=e.level_rows(im,{'panel_origin_xy':[2*v for v in e.PAN]})+e.source_rows(im,e.PAN)
    new=proposals(im,e.PAN);rr=old+new
    if any(e.contains(a,b) and e.contains(q,d) for q,a in rr):continue
    c['miss']+=1;c[f'height_{h}']+=1
    if b[2]>e.PAN[0]+54:c['label_extent_outside_right_roi']+=1
    if d[0]>e.PAN[0]+42:c['digit_start_outside_slot_limit']+=1
    if not new:c['no_expanded_candidate']+=1
print(json.dumps({'scope':'Post-study diagnosis of ten missed generated Japanese rows. Overlapping counts, not additional tuning or actual footage.','counts':dict(c)},indent=2))
