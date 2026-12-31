"""Cross-profile checkpoint/receipt incompatibility on generated smoke artifacts only."""
import argparse,json,os,tempfile
from pathlib import Path
from detector import load_model,calibration
from prepare import read_json,sha,dump
def go(base):
    a=base/'generated-original';b=base/'generated-compact'
    for d in (a,b):
        meta,_=read_json(d/'model/metadata.json')
        if meta['scope']!='generated_smoke_only':raise ValueError('generated software smoke only')
    old,_=read_json(a/'model/metadata.json');compact,md=read_json(b/'model/metadata.json')
    try:calibration(b/'model',a/'calibration.json',compact,md,sha(a/'calibration.json'))
    except ValueError as e:assert 'calibration/model mismatch' in str(e)
    else:raise AssertionError('cross-profile calibration accepted')
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        p=Path(tmp);os.link(a/'model/detector-state.pt',p/'detector-state.pt')
        # Simulate a correctly hashed foreign checkpoint erroneously associated with the compact model.
        swap={**compact,'checkpoint_sha256':old['checkpoint_sha256']};dump(p/'metadata.json',swap)
        try:load_model(p,'cpu',1,sha(p/'metadata.json'))
        except ValueError as e:assert 'head shape mismatch' in str(e)
        else:raise AssertionError('cross-profile checkpoint accepted')
    return dict(scope='Both generated-only software smoke artifacts. No gameplay.',cross_profile_calibration_rejected=True,foreign_checkpoint_correctly_hashed_but_wrong_head_rejected=True,original_profile_sha256=old['anchor_profile_sha256'],compact_profile_sha256=compact['anchor_profile_sha256'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('private_fixture_root',type=Path);a=p.parse_args();print(json.dumps(go(a.private_fixture_root),indent=2))
