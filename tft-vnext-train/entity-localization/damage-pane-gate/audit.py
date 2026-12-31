import json,hashlib,time,sys
from pathlib import Path
import numpy as np
from PIL import Image
from gate import run
P=Path(__file__).resolve().parent;E=P.parent
sys.path.insert(0,str(E.parent/'pretrained-ocr'));from probe import Reader
def go():
    q=json.loads((P/'private/freeze.json').read_text());assert all(hashlib.sha256((P/k).read_bytes()).hexdigest()==v for k,v in q['code_sha256'].items())
    reader=Reader();out={}
    for key,fp in [('old_development_positive',E/'damage-viewport/private/old-dev-reference.json'),('old_development_negative',E/'damage-row-repeat/private/negative-controls.json'),('additional_old_negative',P/'private/extra-negative-review.json')]:
        rows=json.loads(fp.read_text())['rows'];a=dict(frames=len(rows),visual_candidate_frames=0,title_corroborated_frames=0,allowed_rows=0,withheld_rows=0,wall=[])
        for row in rows:
            p=E.parents[1]/row['file'];data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==row['sha256']
            with Image.open(p) as im:vp=[0,0,*im.size]
            t=time.perf_counter();v=run(data,vp);ms=(time.perf_counter()-t)*1000;a['wall'].append(ms)
            a['visual_candidate_frames']+=v['pane_visual_candidate'];a['allowed_rows']+=len(v['rows']);a['withheld_rows']+=v['withheld_row_count']
            if v['pane_visual_candidate']:
                w=run(data,vp,reader,['Damage Dealt']);a['title_corroborated_frames']+=w['title_literal_corroborated']
        ts=a.pop('wall');a.update(p50_ms=round(float(np.median(ts)),1),p95_ms=round(float(np.percentile(ts,95)),1));out[key]=a
    return dict(scope='Gate development four old real damage positives and ten previously seen non-damage control images; 54 additional images from old pre-reviewed sidebar sheet excluded development controls and known positives (creator/source groups may overlap), all retained. Text optional exact caller-supplied English title used only as corroboration; never authorizes state. Unknown viewport abstains; structural visual gate still only suggests review. Complete bytes/SHA/decode/repeat+pane geometry no OCR timing. No new 2560 heldout/source touched.',results=out)
if __name__=='__main__':print(json.dumps(go(),indent=2))
