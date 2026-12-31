"""Previous dev-only real path smoke: no truth score, no exported candidate payload."""
import json,hashlib,time,sys
from pathlib import Path
import numpy as np
from adapter import run,E
sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader
def go():
 d=json.loads((E/'damage-viewport/private/old-dev-reference.json').read_text())['rows'];st=time.perf_counter();reader=Reader();startup=(time.perf_counter()-st)*1000
 n=0;lit=0;times=[];zero_known=True;stable=True
 for row in d:
   p=E.parents[1]/row['file'];first=None
   for j in range(4):
     st=time.perf_counter();raw=p.read_bytes();doc,info=run(raw,source_sha256=row['sha256'],locator=str(p),group_key=row['sha256'],scene='damage_panel_visible',viewport=[0,0,*row['size']],reader=reader)
     enc=json.dumps(doc,sort_keys=True,allow_nan=False);elapsed=(time.perf_counter()-st)*1000
     assert all(c['status']=='unknown' and c['value'] is None and c['origin']=='machine_prediction' for c in doc['claims'])
     assert info['row_count_candidate'] is None and not doc['catalog_entries']
     if j:
       assert enc==first;times.append(elapsed)
     else:first=enc;n+=info['unknown_rows'];lit+=info['nonempty_literals']
 # Explicit same source unknown scene suppresses all candidate claims, not zero damage.
 row=d[0];p=E.parents[1]/row['file'];z,info=run(p.read_bytes(),source_sha256=row['sha256'],locator=str(p),group_key=row['sha256'])
 assert not z['claims'] and info['row_count_candidate'] is None
 return dict(scope='Four old already-used damage panes, explicit independently caller-confirmed scene argument. Real cached geometry + two-view literal OCR + source hashes + Atlas validation + JSON; 3 warm calls per source, deterministic. Unknown scene check uses old positive source as a missing context input; no truth/correctness assessment. All observed state/identity remains unknown. Candidate literal exact agreement only, no normalized semantic number.',frames=len(d),unknown_machine_claims=n,nonempty_literal_candidates=lit,known_facts=0,unknown_scene_claims=0,deterministic=True,startup_ms=round(startup,1),full_p50_p95_ms=[round(float(v),1) for v in np.percentile(times,[50,95])],warmed_calls=len(times))
if __name__=='__main__':print(json.dumps(go(),indent=2))
