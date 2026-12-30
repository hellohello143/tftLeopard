"""Owner-only, source-ordered prediction freeze on an independent incoming image list.

No reference labels are read here. The source JSON has rows containing path
and sha256 only. Files must remain inside the declared source directory.
"""
from pathlib import Path
import argparse,hashlib,json,os,math,time
import numpy as np
from PIL import Image
import direct_fast_predictor as v31
import coin_anchor_predictor as v33
import coin_guarded_predictor as v34
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(d,desc,out):
    mods=[('v31',v31,'ecd41499be7166c5e816a984c13e1d8978d38d706c9fd5caa757717e86151571'),('v33',v33,'a771f85fe365e31cd63b72ebe591be108f1f120fcf7dfef86ba31e598d840a1d'),('v34',v34,'765cb0e348c0c75d83bbda2f8532ff5bb10d1e34b11cd30d16b2e43b6e15f59b')]
    for _,m,h in mods:assert sha(m.__file__)==h
    desc_rows=json.loads(desc.read_text())['rows'];ims={}
    for r in desc_rows:
        p=(d/r['path']).resolve();assert d.resolve() in p.parents and sha(p)==r['sha256']
        with Image.open(p) as im:
            assert im.size==(1280,720)
            ims[r['sha256']]=im.convert('RGB')
    assert len(ims)==len(desc_rows)
    def sig(z):return {f:{'value':v['value'],'roi':v['roi'],'reason':v['reason'],'attempts':sum(bool(a.get('attempted')) for a in v.get('attempts',[]))} for f,v in z['fields'].items()}
    results={k:{'model_sha256':h,'predictions':{i:sig(m.predict(im)) for i,im in ims.items()},'samples':[]} for k,m,h in mods}
    for cycle in range(12):
        for ix,(key,im) in enumerate(ims.items()):
            offset=(ix+cycle)%len(mods)
            for k,m,_ in mods[offset:]+mods[:offset]:
                t=time.perf_counter_ns();z=sig(m.predict(im));results[k]['samples'].append((time.perf_counter_ns()-t)/1e6)
                assert z==results[k]['predictions'][key]
    for t in results.values():
        a=t.pop('samples');t['latency_ms']=dict(n=len(a),p50=round(float(np.median(a)),3),p95_nearest_rank=round(sorted(a)[math.ceil(.95*len(a))-1],3))
    with out.open('x') as f:json.dump(dict(lookup_sha256=sha(desc),runs=results),f,indent=2)
    os.chmod(out,0o600);print('Sealed predictions:',sha(out))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('source_only_manifest',type=Path);p.add_argument('new_private_output',type=Path);a=p.parse_args();run(a.root,a.source_only_manifest,a.new_private_output)
