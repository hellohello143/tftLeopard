"""Same-scene higher-raster diagnostic only, not independent extra score."""
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
from PIL import Image
import numpy as np
import native720_viewport_exact as model
from replay_highraster_viewport_forward1 import PINS,sha,sig,stat
P=Path(__file__).resolve().parent;CONSENSUS='07c7f4a89c2f6e4372fbfb5ef28f9707648d7578cfd038385f5725c6c97a54cd'
# Actual separately provided upgrade hash, pinned explicitly below.
SOURCE='583ab8ef6a4473dd487ea222f41a9f5918502c91311adcc77bcf1d036a28b1c4'
F=model.F

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('consensus',type=Path);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args();assert sha(a.source)==SOURCE and sha(a.consensus)==CONSENSUS and all(sha(P/n)==v for n,v in PINS.items())
    rows=json.loads(a.consensus.read_text());r=next(x for x in rows if x['same_scene_upgrade_review']['source_sha256']==SOURCE);q=r['hud'];s=r['luna_independent'];assert all(q[k]==s[k] for k in ('stage','level','gold')) and q['level'] is None and 'facecam' in q['level_visibility'];refs={F[0]:('readable',q['stage']),F[1]:('hidden',None),F[2]:('readable',q['gold'])}
    with Image.open(a.source) as im:assert im.size==(1280,720);im=im.convert('RGB')
    model.configure();first=sig(model.predict(im));times=[]
    for _ in range(20):
        t=time.perf_counter_ns();z=model.predict(im);times.append((time.perf_counter_ns()-t)/1e6);assert sig(z)==first
    with a.private.open('x') as f:json.dump(dict(output=first,source_sha256=SOURCE,consensus_sha256=CONSENSUS,pins=PINS),f,indent=2)
    os.chmod(a.private,0o600);c=collections.Counter();by={}
    for f,(s,g) in refs.items():
        v=first['fields'][f]['value'];x=('correct' if v==g else 'abstain' if v is None else 'wrong') if s=='readable' else ('hidden_withheld' if v is None else 'hidden_false');c[x]+=1;by[f]={x:1}
    z=dict(scope='Same-scene 1280x720 source preview upgrade of already evaluated 640 static preview. Explicit upgrade hash and same-scene source-only review; no additional independent source/creator score and no previous 640 re-run. Stage/gold same scene visible, own level facecam-hidden, no badge guess. Frozen exact automatic viewport+stage-track. One source repeated twenty decoded full-frame calls, no file decode.',source_size=[1280,720],independent_source_count_added=0,cross_raster_pair_count=1,consensus_sha256=CONSENSUS,source_sha256=SOURCE,code_pins=PINS,prediction_sha256=sha(a.private),counts=dict(c),by_field=by,route_reason=first['source_route']['reason'],full_frame_ms=stat(times),accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
