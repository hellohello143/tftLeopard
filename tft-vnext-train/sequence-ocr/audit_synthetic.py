"""Frozen synthetic test slice audit. Never changes weights or thresholds."""
import json,pathlib,numpy as np
from train_ocr import dataset,TEST_FONTS,forward,decode,strings,metrics
from predictor import load
HERE=pathlib.Path(__file__).resolve().parent
for kind in ('stage','numeric'):
    m=json.loads((HERE/f'{kind}-metrics.json').read_text())
    n=m['counts']['test_heldout_font'];seed=m['seeds']['test_heldout_font']
    x,y=dataset(n,seed,TEST_FONTS,kind)
    p,t,threshold=load(kind)
    out,score=decode(forward(x,p)[0],kind,t);truth=strings(y,kind)
    assert metrics(out,score,truth,threshold)==m['heldout_font_test']
    def slice_metrics(mask):
        indices=np.nonzero(mask)[0]; return metrics([out[i] for i in indices],score[indices],[truth[i] for i in indices],threshold)
    native_height=np.round(x[:,-5]*20).astype(int)
    report={'note':'same untouched Noto-font test, sliced after model frozen. Ink crop height includes padding; not true glyph height.','kind':kind,'threshold':threshold,
        'native_ink_crop_height':{f'{mn}-{mx}px':slice_metrics((native_height>=mn)&(native_height<=mx)) for mn,mx in [(0,9),(10,15),(16,20),(21,30)]},
        'sequence_length':{str(i):slice_metrics(np.array([v is not None and len(v)==i for v in truth])) for i in ([3] if kind=='stage' else [1,2,3])},
        'negative_only':slice_metrics(np.array([v is None for v in truth]))}
    (HERE/f'{kind}-synthetic-slices.json').write_text(json.dumps(report,indent=2)+'\n')
    print(kind,'same held-out test metrics reproduced, slices saved',flush=True)
