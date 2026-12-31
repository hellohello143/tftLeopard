"""Frozen prospective exact640 / stage V3 / dim-V2 comparison.
Only explicitly pinned consent/source rows; no older heldout discovery.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import lowres_source_v32_exact as exact
import lowres_stage_track_candidate as stage
import lowres_dim_exposure_v2 as dim
from replay_lowres_stage_track_forward_manute2 import PINS as BASEPINS,sha,sig,stat
from replay_lowres_stage_track_forward import reviewed as base_reviewed

def reviewed(r,k):
    d=r.get('hud',r);ctx=' '.join(str(d.get(n,'')) for n in (k+'_visibility','visibility','economy_visibility','view')).lower();v=d.get(k,d.get('own_'+k))
    if v is None and any(x in ctx for x in ('covers own','blocks own','absent','hidden')):return 'hidden',None
    return base_reviewed(r,k)
P=Path(__file__).resolve().parent;F=exact.FIELDS
PINS=dict(BASEPINS,**{'lowres_dim_exposure_candidate.py':'e64731f06c26ee153c1052cab25e41e19ba49371be380e2f412b8c83b597c66e','lowres_dim_exposure_v2.py':'8a16ad731fda09b5bc1a8e4d5958a263d1f0c34cbbd8d02e71051c8091870fc0'})

def main():
    p=argparse.ArgumentParser();p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);p.add_argument('--consensus',action='append',nargs=2,required=True,metavar=('FILE','SHA256'));a=p.parse_args();assert all(sha(P/n)==v for n,v in PINS.items());cons=[(Path(x),h) for x,h in a.consensus];images={};refs={};creators={};scenes={}
    for j,(pa,h) in enumerate(cons):
        assert sha(pa)==h;z=json.loads(pa.read_text());rows=z if isinstance(z,list) else z['rows']
        for r in rows:
            h=r['source_sha256'];
            if 'file' in r:f=(pa.parent.parent/r['file']).resolve()
            elif 'source_file' in r:f=(pa.parent.parent/r.get('source_dir',pa.parent.name)/r['source_file']).resolve()
            else:f=pa.parent/(r['source_group']+'.jpg')
            assert sha(f)==h and h not in images
            with Image.open(f) as im:assert im.size==(640,360);images[h]=im.convert('RGB')
            refs[h]={f:reviewed(r,k) for f,k in zip(F,['stage','level','gold'])};creators[h]=r.get('creator',r.get('source_group','consensus_'+str(j)).split('-dec')[0]);scenes[h]=r.get('scene') or ('facecam_hidden_own_level' if refs[h][F[1]][0]=='hidden' else 'own_numeric_visible')
            if 'luna_independent' in r:
                q=r.get('hud',r);d=r['luna_independent']
                for k in ('stage','level','gold'):
                    if k in d and k in q:assert d[k]==q[k]
    assert images;dim.configure();fns={'v32_exact':exact.predict,'stage_track_v3':stage.predict,'dim_v2':dim.predict};runs={k:{} for k in fns};audit=collections.Counter();times=collections.defaultdict(list)
    for h,im in images.items():
        for k,fn in fns.items():runs[k][h]=sig(fn(im))
        x,y,z=[runs[k][h] for k in fns]
        for f in F[1:]:assert x['fields'][f]==y['fields'][f];audit['base_stage_economy_field_exact']+=1
        if x['fields'][F[0]]['value'] is not None:assert x==y;audit['base_admitted_stage_exact']+=1
        for f in F:
            v=y['fields'][f]['value'];w=z['fields'][f]['value']
            if v is not None:
                if v==w:audit['dim_preserved_existing']+=1
                else:assert f==F[0] and w is None and z['fields'][f]['reason']=='dim_source_edge_stage_geometry_uncertain';audit['dim_source_edge_veto']+=1
            elif w is not None:audit['dim_new_candidate']+=1
        a0=z.get('dim_exposure_audit',{});audit['dim_frames_exposure_invoked']+=int(a0.get('attempted',False));audit['dim_normalization_model_calls']+=a0.get('normalization_model_calls',0)
    for cycle in range(10):
        for j,(h,im) in enumerate(images.items()):
            order=list(fns);off=(cycle+j)%len(order);order=order[off:]+order[:off]
            for k in order:
                t=time.perf_counter_ns();z=fns[k](im);times[k].append((time.perf_counter_ns()-t)/1e6);assert sig(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,pins=PINS,consensus_sha256=[h for _,h in cons]),f,indent=2)
    os.chmod(a.private,0o600);assert all(sha(p)==h for p,h in cons);out={};anon={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creators.values())))}
    for k,run in runs.items():
        c=collections.Counter();bf=collections.defaultdict(collections.Counter);bc=collections.defaultdict(collections.Counter);bs=collections.defaultdict(collections.Counter)
        for h,r in refs.items():
            for f,(s,gt) in r.items():
                v=run[h]['fields'][f]['value'];q=('correct' if v==gt else 'abstain' if v is None else 'wrong') if s=='readable' else ('hidden_withheld' if v is None else 'hidden_false') if s=='hidden' else ('unscored_withheld' if v is None else 'unscored_candidate');c[q]+=1;bf[f][q]+=1;bc[anon[creators[h]]][q]+=1;bs[str(scenes[h])][q]+=1
        out[k]=dict(counts=dict(c),by_field={f:dict(v) for f,v in bf.items()},by_creator={f:dict(v) for f,v in bc.items()},by_source_scene={f:dict(v) for f,v in bs.items()},warm_full_frame_ms=stat(times[k]))
    z=dict(scope='Prospectively authorized original source640 static previews, dual independent source-only consensus hashes pinned, no earlier scored cohort rerun or retuning. Three frozen arms exact base/stage-track/dim exposure. Dim exposure typically invoked only when original logic withholds and original source provides photometric/geometry support; dim source-edge safety can withhold, never overwrite. Explicit hidden vs unscored references preserved. Ten paired warm decoded full-frame calls per source/policy, no disk decode. No reliable capture patch/time or representative promotion gate.',consensus_sha256=[h for _,h in cons],code_pins=PINS,prediction_sha256=sha(a.private),source_count=len(images),creator_count=len(set(creators.values())),creator_sizes={anon[k]:n for k,n in collections.Counter(creators.values()).items()},reference_visibility=dict(collections.Counter(s for row in refs.values() for s,v in row.values())),audit=dict(audit),models=out,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
