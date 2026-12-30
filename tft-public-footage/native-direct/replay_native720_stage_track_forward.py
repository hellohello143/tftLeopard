"""Prospective frozen V3.8 vs stage-track candidate; exact source/reviewer pins.
No automatic discovery of source images, no previous scored holdout lookup.
Consensus JSON(s) must explicitly specify stage/level/gold visibility.
"""
from __future__ import annotations
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
from PIL import Image
import numpy as np
import native720_exact_speed as baseline
import native720_stage_track_fallback as candidate
import native_direct_predictor as shared
P=Path(__file__).resolve().parent
PINS={'native720_stage_track_fallback.py':'09779cf1f2018b0ec8c2fd01988f7bfd5c4d941344ead069f1b2501a185ee71c','native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d','lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0','stage_crosscheck_predictor.py':'e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2','compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'}
F=shared.FIELDS

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signature(z):return{k:v for k,v in z.items() if k not in ['elapsed_ms','phase_ms']}
def read_reference(r,k):
    value=r.get(k,r.get('own_'+k));status=r.get(k+'_status')
    if status is not None:
        if status in ('visible','readable','agreed_readable'):return 'readable',value
        if status in ('hidden','agreed_hidden'):return 'hidden',None
        if status.startswith('unreadable') or status in ('unknown','uncertain'):return 'unscored',None
        raise ValueError('Unknown explicit source visibility: '+str(status))
    if k+'_visible' in r:return ('readable',value) if r[k+'_visible'] else ('hidden',None)
    if value is not None:return 'readable',value
    # Null alone is not hidden evidence: require explicit owner-economy
    # hidden context or leave it unscored, never reinterpret uncertain label.
    own=r.get('economy_status',r.get('own_economy_visibility','')).lower()
    return ('hidden',None) if k in ('level','gold') and 'hidden' in own else ('unscored',None)

def main():
    p=argparse.ArgumentParser();p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);p.add_argument('--consensus',action='append',nargs=2,required=True,metavar=('FILE','SHA256'));a=p.parse_args()
    assert all(sha(P/n)==h for n,h in PINS.items());srcs=[(Path(x),h) for x,h in a.consensus];images={};refs={};creator={};group={}
    for j,(path,h) in enumerate(srcs):
        assert sha(path)==h;rows=json.loads(path.read_text())['rows']
        for r in rows:
            src=r['source_sha256'];f=(path.parent.parent/r['file']).resolve() if 'file' in r else (path.parent.parent/r.get('source_dir',path.parent.name)/r['source_file']).resolve();assert sha(f)==src and src not in images
            with Image.open(f) as im:assert im.size==(1280,720);images[src]=im.convert('RGB')
            refs[src]={f:read_reference(r,k) for f,k in zip(F,['stage','level','gold'])};creator[src]=r.get('creator','source_group_'+str(j+1));group[src]='consensus_'+str(j+1)
    assert images;candidate.configure();fns={'v38':baseline.predict,'stage_track':candidate.predict};runs={k:{} for k in fns};times=collections.defaultdict(list);audit=collections.Counter()
    for h,im in images.items():
        for k,fn in fns.items():runs[k][h]=signature(fn(im))
        b=runs['v38'][h];c=runs['stage_track'][h];assert b['panel_geometry_evidence']==c['panel_geometry_evidence'] and b['panel_eligible']==c['panel_eligible']
        for f in F[1:]:assert b['fields'][f]==c['fields'][f];audit['economy_field_exact']+=1
        if b['fields'][F[0]]['value'] is not None:assert b==c;audit['existing_stage_preserved_exact']+=1
        else:audit['base_stage_withheld']+=1;audit['track_candidate_present' if c['fields'][F[0]]['value'] is not None else 'track_still_withheld']+=1
    for cycle in range(10):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (j+cycle)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);times[k].append((time.perf_counter_ns()-t)/1e6);assert signature(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,code_pins=PINS,consensus_sha256=[x[1] for x in srcs]),f,indent=2)
    os.chmod(a.private,0o600);assert all(sha(p)==h for p,h in srcs);anonym={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creator.values())))};out={}
    for k,run in runs.items():
        allc=collections.Counter();bf=collections.defaultdict(collections.Counter);bc=collections.defaultdict(collections.Counter);bg=collections.defaultdict(collections.Counter);attempts=collections.Counter()
        for h,rf in refs.items():
            for f,(vis,gt) in rf.items():
                z=run[h]['fields'][f];v=z['value'];st=('correct' if v==gt else 'abstain' if v is None else 'wrong') if vis=='readable' else ('hidden_withheld' if v is None else 'hidden_false') if vis=='hidden' else ('unscored_withheld' if v is None else 'unscored_candidate');allc[st]+=1;bf[f][st]+=1;bc[anonym[creator[h]]][st]+=1;bg[group[h]][st]+=1;attempts[f+'_attempted_regions']+=sum(bool(q.get('attempted')) for q in z['attempts'])
        tt=times[k];out[k]=dict(counts=dict(allc),by_field={f:dict(v) for f,v in bf.items()},by_creator={f:dict(v) for f,v in bc.items()},by_consensus_group={f:dict(v) for f,v in bg.items()},attempted_regions_first_pass=dict(attempts),warm_full_frame_ms=dict(n=len(tt),p50=round(float(np.median(tt)),3),p95_nearest_rank=round(sorted(tt)[math.ceil(.95*len(tt))-1],3)))
    summary=dict(scope='Prospectively released actual 1280x720 public static previews; source-only dual manual-agent consensus manifests pinned and provided explicitly. No prior scored cohort rerun, no retune. Source capture-native/patch not established. Stage-track only attempts fallback on prior withheld stage, economy output exactly preserved. All readable fields, explicit hidden and separately unscored reference cases counted. Ten alternating warmed decoded full-frame calls per source/policy, no disk decode. Not representative promotion gate.',consensus_sha256=[x[1] for x in srcs],code_pins=PINS,prediction_sha256=sha(a.private),source_count=len(images),creator_count=len(set(creator.values())),creator_sizes={anonym[k]:v for k,v in collections.Counter(creator.values()).items()},reference_visibility=dict(collections.Counter(s for row in refs.values() for s,v in row.values())),audit=dict(audit),models=out,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(summary,f,indent=2)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
