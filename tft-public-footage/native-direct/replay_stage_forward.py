"""Original private one-frame replay for a fresh source, two blind references already frozen."""
from pathlib import Path
import argparse,hashlib,json,math,os,time
import numpy as np
from PIL import Image
import roi_panel_guarded_predictor as v35,stage_crosscheck_predictor as v36
from score_frozen_gold_probe import score
P=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument('image',type=Path);a.add_argument('expected_source_sha256');a.add_argument('ref1',type=Path);a.add_argument('ref2',type=Path);a.add_argument('private_out',type=Path);a.add_argument('aggregate_out',type=Path);args=a.parse_args()
    h=sha(args.image);assert h==args.expected_source_sha256
    assert args.ref1.is_file() and args.ref2.is_file() and args.ref1!=args.ref2
    hashes=[sha(args.ref1),sha(args.ref2)]
    mods={'v35':v35,'v36':v36};pin={'v35':'7c4c4130bfd294b0ff07f244c0dd5409fb04f71df93963cd362dee36313ff046','v36':'e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2'}
    assert all(sha(Path(m.__file__))==pin[k] for k,m in mods.items())
    im=Image.open(args.image).convert('RGB');assert im.size==(1280,720)
    def signature(r):return {f:dict(value=z['value'],roi=z['roi'],reason=z['reason'],attempts=sum(bool(a.get('attempted')) for a in z.get('attempts',[]))) for f,z in r['fields'].items()}
    runs={k:dict(model_sha256=pin[k],predictions={h:signature(m.predict(im))}) for k,m in mods.items()};times={k:[] for k in mods}
    for cycle in range(20):
        for k in list(mods)[::-1] if cycle%2 else mods:
            t=time.perf_counter_ns();v=signature(mods[k].predict(im));times[k].append((time.perf_counter_ns()-t)/1e6);assert v==runs[k]['predictions'][h]
    for k,z in times.items():runs[k]['latency_ms']={'n':len(z),'p50':round(float(np.median(z)),3),'p95_nearest_rank':round(sorted(z)[math.ceil(.95*len(z))-1],3)}
    with args.private_out.open('x') as f:json.dump(dict(runs=runs),f,indent=2)
    os.chmod(args.private_out,0o600)
    assert hashes==[sha(args.ref1),sha(args.ref2)]
    result=score(args.private_out,args.ref1,args.ref2);result.update(scope='One fresh public static 1280x720 preview after candidate freeze, two manual agent readers independently agreed on 3 readable HUD fields. Creator present in earlier corpus, distinct new video. Creator-reported patch, not verified native capture. Full frame timings are repeated decoded-frame CPU observations, not representative p95. No hidden reference opportunities, no tuning, not a promotion gate.',previously_seen_creator=True,unique_video_groups=1,source_count=1,accuracy_gate=False)
    with args.aggregate_out.open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
