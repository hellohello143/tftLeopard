"""Three new 1280x720 source previews with unverified underlying frame geometry.
Frozen automatic viewport routes only. No declared or guessed inner crop.
"""
import argparse,collections,json,hashlib,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import native720_viewport_router as old,native720_viewport_exact as exact
import native720_stage_track_fallback as track
from replay_highraster_viewport_forward1 import PINS,sha,sig,stat
CONSENSUS='10490335af23b184301268924792f30a6a2afebc0e9a99c03b370e9c28d11170';P=Path(__file__).resolve().parent;F=old.F

def main():
    p=argparse.ArgumentParser();p.add_argument('consensus',type=Path);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args();assert sha(a.consensus)==CONSENSUS and all(sha(P/n)==v for n,v in PINS.items());rows=json.loads(a.consensus.read_text());assert len(rows)==3;images={};refs={};groups={};creators={}
    for r in rows:
        h=r['source_sha256'];f=a.consensus.parent/(r['source_group']+'.jpg');assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(1280,720);images[h]=im.convert('RGB')
        q=r['hud'];s=r['luna_independent'];assert all(q[k]==s[k] and q[k] is not None for k in ('stage','level','gold'));refs[h]={f:q[k] for f,k in zip(F,('stage','level','gold'))};creators[h]=r['source_group'].rsplit('-',1)[0];groups[h]='thin_purple_frame_exact_inner_unverified' if isinstance(r.get('viewport'),str) else 'avatar_inset_overlay'
    assert len(set(creators.values()))==2;exact.configure();fns={'viewport_v2':lambda i:old.predict_with(i,track.predict),'viewport_exact':exact.predict};runs={k:{} for k in fns};audit=collections.Counter();times=collections.defaultdict(list)
    for h,im in images.items():
        a0=old.route(im);a1=exact.route(im);audit['route_exact' if a0==a1 else 'route_mismatch']+=1
        for k,fn in fns.items():runs[k][h]=sig(fn(im))
        a0,a1=runs['viewport_v2'][h],runs['viewport_exact'][h];audit['whole_source_output_exact' if a0==a1 else 'whole_output_mismatch']+=1
        for f in F:audit['field_dict_exact' if a0['fields'][f]==a1['fields'][f] else 'field_dict_mismatch']+=1
    for cycle in range(10):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (cycle+j)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);times[k].append((time.perf_counter_ns()-t)/1e6);assert sig(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,pins=PINS,consensus_sha256=CONSENSUS),f,indent=2)
    os.chmod(a.private,0o600);assert sha(a.consensus)==CONSENSUS;models={}
    for k,run in runs.items():
        c=collections.Counter();bf=collections.defaultdict(collections.Counter);bg=collections.defaultdict(collections.Counter);rr=collections.Counter()
        for h,row in refs.items():
            z=run[h];rr[groups[h]+'/'+z['source_route']['reason']]+=1
            for f,gt in row.items():
                v=z['fields'][f]['value'];q='correct' if v==gt else 'abstain' if v is None else 'wrong';c[q]+=1;bf[f][q]+=1;bg[groups[h]][q]+=1
        models[k]=dict(counts=dict(c),by_field={f:dict(v) for f,v in bf.items()},by_source_context={f:dict(v) for f,v in bg.items()},automatic_route_status=dict(rr),warm_full_frame_ms=stat(times[k]))
    z=dict(scope='Three prospectively released actual 1280x720 published static previews, two creators/three source VOD groups, independently reviewed nine visible own-HUD fields. Two thin purple frame source rasters do not establish exact underlying game viewport; third avatar/inset overlay elsewhere (level digit readable). Automatic route only, no declared/guessed inner crop, even if the route rejects. Identical frozen stage-track backend. Ten warmed paired calls per source/arm, 30 each; no file decode. No hidden opportunities, no prior source rerun or tuning, no representative gate.',consensus_sha256=CONSENSUS,code_pins=PINS,prediction_sha256=sha(a.private),source_count=3,creator_count=2,visible_fields=9,hidden_fields=0,audit=dict(audit),models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
