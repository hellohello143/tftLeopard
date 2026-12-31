import hashlib,json,time,sys,io
from pathlib import Path
import numpy as np
from PIL import Image
from title_gate import run,P
S=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent/'pretrained-ocr'));from probe import Reader
def go():
    f=json.loads((S/'private/freeze.json').read_text());assert all(hashlib.sha256((S/k).read_bytes()).hexdigest()==v for k,v in f['code_sha256'].items());r=Reader();result={}
    for name,p in [('old_positive',P/'damage-viewport/private/old-dev-reference.json'),('old_negative10',P/'damage-row-repeat/private/negative-controls.json'),('additional_old_negative54',P/'damage-pane-gate/private/extra-negative-review.json')]:
        rows=json.loads(p.read_text())['rows'];a=dict(frames=len(rows),exact_title_candidates=0,row_candidates=0,unknown_title_frames=0,ts=[])
        for row in rows:
            path=P.parents[1]/row['file'];data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==row['sha256']
            with Image.open(io.BytesIO(data)) as im:vp=[0,0,*im.size]
            t=time.perf_counter();q=run(data,vp,r,['Damage Dealt']);ms=(time.perf_counter()-t)*1000;a['ts'].append(ms);a['exact_title_candidates']+=q['damage_pane_candidate'];a['row_candidates']+=len(q['row_candidates']);a['unknown_title_frames']+=not q['damage_pane_candidate']
        ts=a.pop('ts');a.update(p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1));result[name]=a
    return dict(scope='Four actual already-used old positive damage scenes, ten old wrong-scene and 54 additional old pre-screened negatives. Independent title gate developed on four positives only; old creator overlap possible, no fresh real validation. Full source hash/decode title proposals/two-view OCR and repeated-row geometry ONLY if unique exact caller-supplied title. No row fallback. No canonical scene/value/identity. No new held 2560 or prospective Pomme/Bastida/Manute rescore.',results=result)
if __name__=='__main__':print(json.dumps(go(),indent=2))
