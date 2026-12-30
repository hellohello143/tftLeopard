"""Apply the same pretraining 1% nominal selective-risk target to tiny-heavy synthetic models."""
import json
from tiny_variant import mixset
from train_ocr import TRAIN_FONTS,TEST_FONTS,forward,decode,strings,metrics,choose_threshold
from predictor import load,HERE
report={'policy':'same 1% nominal, unadjusted 95% synthetic calibration error upper bound and minimum 100 accepted; no historical labels used'}
for kind in ('stage','numeric'):
    d=HERE/'tiny-variant';m=json.loads((d/f'{kind}-metrics.json').read_text());p,t,base=load(kind,d)
    x,y=mixset(m['counts']['calibration'],m['seeds']['calibration'],TRAIN_FONTS,kind)
    oc,sc=decode(forward(x,p)[0],kind,t);tc=strings(y,kind);sel=choose_threshold(oc,sc,tc,target=.01);thr=sel['threshold']
    xt,yt=mixset(m['counts']['heldout_test'],m['seeds']['heldout_test'],TEST_FONTS,kind)
    ot,st=decode(forward(xt,p)[0],kind,t);tt=strings(yt,kind)
    assert metrics(ot,st,tt,base)==m['heldout_mixed_noto_font_test']
    report[kind]={'selection':sel,'strict_threshold':thr,'baseline_threshold':base,'calibration':metrics(oc,sc,tc,thr),'heldout_comparison':metrics(ot,st,tt,thr)}
    print(kind,report[kind],flush=True)
(HERE/'strict-tiny-calibration.json').write_text(json.dumps(report,indent=2)+'\n')
