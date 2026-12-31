"""Execute all comparison stages on existing original generated fixture generator only."""
import argparse,importlib.util,json,sys
from pathlib import Path
from compare import freeze,train_calibrate,locked,sha,dump,read_json
from prepare import prepare
P=Path(__file__).resolve().parent;E=P.parent
def create(root):
    q=E/'supervised-body-anchor-ablation';sys.path.insert(0,str(q))
    spec=importlib.util.spec_from_file_location('generated_fixture_catalog',q/'smoke.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m.create(root)
def go(base):
    base.mkdir(parents=True,exist_ok=False);src=base/'sources';manifest=base/'manifest.json';dump(manifest,create(src));splits=base/'splits';prepare(manifest,src,splits)
    plan=base/'plan.json';run=base/'comparison';p=freeze(splits,src,sha(splits/'receipt.json'),run,plan,threads=2)
    b=train_calibrate(plan,sha(plan));bar=run/'calibration-barrier.json'
    d=locked(plan,sha(plan),bar,sha(bar))
    return dict(scope='All actual training, calibration and locked stages used six original generated tiny fixtures only. Same sealed splits, one optimizer update per arm, one fixed seed. No measured gameplay accuracy or model selection.',generated_frames=6,arm_count=len(b['arms']),locked_completed=len(d['results']),updates_per_arm=p['setup']['updates'],receipt_pinned=True,calibration_barrier_verified=True,all_architecture_receipts_pinned=True,no_model_selection=True,actual_gameplay_sources=0)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('private_base',type=Path);q=a.parse_args();print(json.dumps(go(q.private_base),indent=2))
