"""Secondary stringent 1% synthetic selective-risk gate (target prespecified in OCR research plan).
No historic labels or screenshots enter threshold choice. Preserve original weights/thresholds.
"""
import json,pathlib,numpy as np
from train_ocr import dataset,TRAIN_FONTS,TEST_FONTS,forward,decode,strings,metrics,choose_threshold
from predictor import load
HERE=pathlib.Path(__file__).resolve().parent
report={'policy':'1% nominal unadjusted 95% calibration upper error bound, minimum 100 accepted; target from pretraining research plan. Synthetic task only; not guarantee on TFT.'}
for kind in ('stage','numeric'):
    m=json.loads((HERE/f'{kind}-metrics.json').read_text());p,t,oldthr=load(kind)
    x,y=dataset(m['counts']['calibration'],m['seeds']['calibration'],TRAIN_FONTS,kind)
    oc,sc=decode(forward(x,p)[0],kind,t);tc=strings(y,kind);sel=choose_threshold(oc,sc,tc,target=.01)
    thr=sel['threshold']
    xt,yt=dataset(m['counts']['test_heldout_font'],m['seeds']['test_heldout_font'],TEST_FONTS,kind)
    ot,st=decode(forward(xt,p)[0],kind,t);tt=strings(yt,kind)
    report[kind]={'selection':sel,'strict_threshold':thr,'baseline_threshold':oldthr,'calibration':metrics(oc,sc,tc,thr),'heldout_font_comparison':metrics(ot,st,tt,thr)}
    print(kind,report[kind],flush=True)
(HERE/'strict-calibration.json').write_text(json.dumps(report,indent=2)+'\n')
