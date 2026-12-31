"""Frozen exact640 V3.2 vs source stage-track V3 on two new Manute clips."""
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
from PIL import Image
import numpy as np
import lowres_source_v32_exact as old,lowres_stage_track_candidate as new
P=Path(__file__).resolve().parent;F=old.FIELDS
PINS={'lowres_stage_track_candidate.py':'d69593ddb8fcb8abb64112a5148c703cbef02e3060e978a8ecec0000ca30b448','lowres_source_v32_exact.py':'703dc49347a68af371b7ceb1235b9189fd6bd549e4324d519725337fdd58d645','lowres_source_v31.py':'7a12bff724deded1c3662b5a3d5c828ae77839d55af3187d9c4aea789c6c5234','lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0','compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'}
CONSENSUS='ece41e154f280277390feb51df50f30f020e44a1dde4c5478ab158376dddd1e0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sig(z):return{k:v for k,v in z.items() if k!='elapsed_ms'}
def stat(v):return dict(n=len(v),p50=round(float(np.median(v)),3),p95_nearest_rank=round(sorted(v)[math.ceil(.95*len(v))-1],3))
def main():
    p=argparse.ArgumentParser();p.add_argument('consensus',type=Path);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args();assert sha(a.consensus)==CONSENSUS and all(sha(P/n)==v for n,v in PINS.items());rows=json.loads(a.consensus.read_text());assert len(rows)==2;images={};refs={}
    for r in rows:
        h=r['source_sha256'];f=a.consensus.parent/(r['source_group']+'.jpg');assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(640,360);images[h]=im.convert('RGB')
        q=r['hud'];s=r['luna_independent'];assert all(q[k]==s[k] and q[k] is not None for k in ('stage','level','gold'));refs[h]={f:q[k] for f,k in zip(F,['stage','level','gold'])}
    new.configure();fns={'v32_exact':old.predict,'stage_track_v3':new.predict};runs={k:{} for k in fns};audit=collections.Counter();times=collections.defaultdict(list)
    for h,im in images.items():
        for k,fn in fns.items():runs[k][h]=sig(fn(im))
        x,y=runs['v32_exact'][h],runs['stage_track_v3'][h]
        for f in F[1:]:assert x['fields'][f]==y['fields'][f];audit['economy_field_exact']+=1
        if x['fields'][F[0]]['value'] is not None:assert x==y;audit['existing_stage_preserved_exact']+=1
        else:audit['base_stage_withheld']+=1;audit['fallback_candidate_present' if y['fields'][F[0]]['value'] is not None else 'fallback_still_withheld']+=1
    for cycle in range(15):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (cycle+j)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);times[k].append((time.perf_counter_ns()-t)/1e6);assert sig(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,pins=PINS,consensus_sha256=CONSENSUS),f,indent=2)
    os.chmod(a.private,0o600);assert sha(a.consensus)==CONSENSUS;models={}
    for k,run in runs.items():
        c=collections.Counter();bf=collections.defaultdict(collections.Counter);attempts=collections.Counter()
        for h,r in refs.items():
            for f,gt in r.items():
                z=run[h]['fields'][f];v=z['value'];q='correct' if v==gt else 'abstain' if v is None else 'wrong';c[q]+=1;bf[f][q]+=1;attempts[f+'_region_attempts']+=len(z['attempts'])
        models[k]=dict(counts=dict(c),by_field={f:dict(v) for f,v in bf.items()},attempted_regions_first_pass=dict(attempts),warm_full_frame_ms=stat(times[k]))
    z=dict(scope='Two new actual 640x360 static clip preview rasters, two distinct clips same creator. Dual independent source-only manual-agent agreement six visible own numeric fields, no hidden-reference opportunities; true damage pane not avatar HP. All code frozen before source review released. Same economic evidence and previous admitted stages conserved. Fifteen paired warm decoded-frame calls per source/arm, thirty each; no file decode. No earlier scored sources rerun or tuning, not creator-independent or representative gate.',consensus_sha256=CONSENSUS,code_pins=PINS,prediction_sha256=sha(a.private),source_count=2,creator_count=1,visible_fields=6,hidden_fields=0,audit=dict(audit),models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
