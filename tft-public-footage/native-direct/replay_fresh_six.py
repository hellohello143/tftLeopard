"""Freeze 2 pre-existing predictors on new static image sources before opening reviewer agreement.

Does not read truth. Requires private source-only manifest and explicit output directory.
Outputs image hashes and predictions privately; do not publish its output.
"""
from __future__ import annotations
import argparse,hashlib,json,os,sys,time
from pathlib import Path
from PIL import Image
import numpy as np
import native_direct_predictor as r3
import direct_fast_predictor as r31
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(manifest,out):
    models={'direct_v3':r3,'fast_v31':r31}
    meta=json.loads(manifest.read_text())
    assert len(meta)==6 and len({r['sha256'] for r in meta})==6
    images={}
    for r in meta:
        p=manifest.parent/r['filename']
        assert p.parent.resolve()==manifest.parent.resolve() and sha(p)==r['sha256']
        with Image.open(p) as image:
            assert image.size==(1280,720)
            images[r['sha256']]=image.convert('RGB')
    def signature(r):
        return {f:{'value':z['value'],'roi':z['roi']} for f,z in r['fields'].items()}
    res={}
    for k,mod in models.items():
        res[k]={'source_hash':sha(mod.__file__),'predictions':{h:signature(mod.predict(im)) for h,im in images.items()},'timing':[]}
    for cycle in range(8):
        for i,(h,im) in enumerate(images.items()):
            order=list(models) if (cycle+i)%2==0 else list(reversed(models))
            for k in order:
                st=time.perf_counter_ns();r=models[k].predict(im);ms=(time.perf_counter_ns()-st)/1e6
                assert signature(r)==res[k]['predictions'][h] and r.get('game_state') is None
                res[k]['timing'].append(ms)
    for k in models:
        a=res[k].pop('timing');res[k]['latency_ms']={'n':len(a),'p50':float(np.median(a)),'p95_nearest_rank':float(sorted(a)[int(np.ceil(.95*len(a)))-1]),'max':max(a)}
    result=dict(scope='Private prediction freeze, no reviewer labels opened by predictor; operational full-frame width/height 1280x720; research-only candidates; no source images encoded.',split=sha(manifest),profiles=[sha(Path(r3.P)/'private/direct-profile.json'),sha(Path(r3.P)/'private/panel-policy.json')],runs=res)
    with out.open('x') as f:json.dump(result,f,indent=2)
    os.chmod(out,0o600)
    print('private predictions sealed; SHA256',sha(out))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source_manifest',type=Path);p.add_argument('private_output',type=Path);a=p.parse_args();run(a.source_manifest,a.private_output)
