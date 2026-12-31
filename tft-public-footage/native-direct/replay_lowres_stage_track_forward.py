"""Frozen original source640 stage candidate vs exact V3.2 prospective replay.
Explicit consensus hash and listed paths only; never search previous sources.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import lowres_source_v32_exact as old,lowres_stage_track_candidate as new
from replay_lowres_stage_track_forward_manute2 import PINS,F,sha,sig,stat
P=Path(__file__).resolve().parent

def reviewed(r,k):
    d=r.get('hud',r);v=d.get(k,d.get('own_'+k));s=d.get(k+'_status',r.get(k+'_status'))
    if s is not None:
        if s in ('visible','readable','agreed_readable'):return 'readable',v
        if s in ('hidden','agreed_hidden'):return 'hidden',None
        if s.startswith('unreadable') or s in ('unknown','uncertain'):return 'unscored',None
        raise ValueError('unsupported explicit reference visibility: '+str(s))
    if k+'_visible' in d:return ('readable',v) if d[k+'_visible'] else ('hidden',None)
    if v is not None:return 'readable',v
    ctx=str(d.get(k+'_visibility',d.get('economy_visibility',d.get('view','')))).lower();return ('hidden',None) if 'hidden' in ctx or 'absent' in ctx or 'obscur' in ctx or 'blocks own' in ctx else ('unscored',None)

def main():
    p=argparse.ArgumentParser();p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);p.add_argument('--consensus',action='append',nargs=2,required=True,metavar=('FILE','SHA256'));a=p.parse_args();assert all(sha(P/n)==v for n,v in PINS.items());cons=[(Path(x),h) for x,h in a.consensus];images={};refs={};creators={};source_groups={};scenes={}
    for i,(pa,h) in enumerate(cons):
        assert sha(pa)==h;z=json.loads(pa.read_text());rows=z if isinstance(z,list) else z['rows']
        for r in rows:
            h=r['source_sha256'];
            if 'file' in r:f=(pa.parent.parent/r['file']).resolve()
            elif 'source_file' in r:f=(pa.parent.parent/r.get('source_dir',pa.parent.name)/r['source_file']).resolve()
            else:f=pa.parent/(r['source_group']+'.jpg')
            assert sha(f)==h and h not in images
            with Image.open(f) as im:assert im.size==(640,360);images[h]=im.convert('RGB')
            refs[h]={f:reviewed(r,k) for f,k in zip(F,['stage','level','gold'])};source_groups[h]=r.get('source_group',f'group_{i+1}');creators[h]=r.get('creator',source_groups[h].split('-dec')[0]);scenes[h]=r.get('scene') or 'clean_own_visible';
            if 'luna_independent' in r:
                d=r['luna_independent'];q=r.get('hud',r)
                for k in ('stage','level','gold'):
                    if k in d and k in q:assert d[k]==q[k]
    assert images;new.configure();fns={'v32_exact':old.predict,'stage_track_v3':new.predict};runs={k:{} for k in fns};audit=collections.Counter();times=collections.defaultdict(list)
    for h,im in images.items():
        for k,fn in fns.items():runs[k][h]=sig(fn(im))
        x,y=runs['v32_exact'][h],runs['stage_track_v3'][h]
        for f in F[1:]:assert x['fields'][f]==y['fields'][f];audit['economy_field_exact']+=1
        if x['fields'][F[0]]['value'] is not None:assert x==y;audit['existing_stage_preserved_exact']+=1
        else:audit['base_stage_withheld']+=1;audit['fallback_candidate_present' if y['fields'][F[0]]['value'] is not None else 'fallback_still_withheld']+=1
    for cycle in range(12):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (cycle+j)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);times[k].append((time.perf_counter_ns()-t)/1e6);assert sig(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,pins=PINS,consensus_sha256=[h for _,h in cons]),f,indent=2)
    os.chmod(a.private,0o600);assert all(sha(p)==h for p,h in cons);models={};anonymous={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creators.values())))}
    for k,run in runs.items():
        c=collections.Counter();bf=collections.defaultdict(collections.Counter);bc=collections.defaultdict(collections.Counter);bs=collections.defaultdict(collections.Counter);attempts=collections.Counter()
        for h,r in refs.items():
            for f,(s,gt) in r.items():
                z=run[h]['fields'][f];v=z['value'];q=('correct' if v==gt else 'abstain' if v is None else 'wrong') if s=='readable' else ('hidden_withheld' if v is None else 'hidden_false') if s=='hidden' else ('unscored_withheld' if v is None else 'unscored_candidate');c[q]+=1;bf[f][q]+=1;bc[anonymous[creators[h]]][q]+=1;bs[scenes[h]][q]+=1;attempts[f+'_region_attempts']+=len(z['attempts'])
        models[k]=dict(counts=dict(c),by_field={f:dict(v) for f,v in bf.items()},by_creator={f:dict(v) for f,v in bc.items()},by_source_scene={f:dict(v) for f,v in bs.items()},attempted_regions_first_pass=dict(attempts),warm_full_frame_ms=stat(times[k]))
    z=dict(scope='Prospectively supplied exact 640x360 static source previews, original pixels, independent manual-agent consensus pinned before inference. No earlier scored source rerun/tuning. Existing stage fields and economic evidence preserved; only fallback stage candidates may change. Explicit hidden and uncertain/unreadable cases separately scored/unscored. Twelve paired warm decoded-frame calls per source/policy, no file decode; no native capture patch or representative gate.',consensus_sha256=[h for _,h in cons],code_pins=PINS,prediction_sha256=sha(a.private),source_count=len(images),creator_count=len(set(creators.values())),creator_sizes={anonymous[k]:n for k,n in collections.Counter(creators.values()).items()},reference_visibility=dict(collections.Counter(s for d in refs.values() for s,v in d.values())),audit=dict(audit),models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
