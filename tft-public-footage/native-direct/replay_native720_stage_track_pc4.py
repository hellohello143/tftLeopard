"""Sealed four-PC-source 1280 native V3.8 vs stage-track prospective comparison."""
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
from PIL import Image
import numpy as np
import native720_exact_speed as baseline,native720_stage_track_fallback as track
from replay_native720_stage_track_forward import PINS,F,sha,signature
P=Path(__file__).resolve().parent
CONSENSUS=['6fba483d8f3c9e189fcfe266be402bcb2e43ebe6e9090e2242d8708583f183a2','3a2fb2a13336369a45d337b775ea4ffa640826139f1e55d8619e84af4affb6ea']
def stat(x):return dict(n=len(x),p50=round(float(np.median(x)),3),p95_nearest_rank=round(sorted(x)[math.ceil(.95*len(x))-1],3))
def main():
    p=argparse.ArgumentParser();p.add_argument('consensus',type=Path,nargs=2);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args();assert all(sha(P/n)==h for n,h in PINS.items()) and [sha(x) for x in a.consensus]==CONSENSUS;rows=[(r,pa.parent) for pa in a.consensus for r in json.loads(pa.read_text()) if r.get('platform','').lower().find('mobile')<0 and 'hud' in r];assert len(rows)==4;images={};refs={};scenes={};creators={}
    for r,folder in rows:
        h=r['source_sha256'];f=folder/(r['source_group']+'.jpg');assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(1280,720);images[h]=im.convert('RGB')
        q=r['hud'];s=r['luna_independent'];assert all(q[k]==s[k] for k in ['stage','level','gold']);creators[h]=r['source_group'].rsplit('-',1)[0]
        scene='own_numeric_visible' if q['level'] is not None else 'carousel_hidden_own_economy';scenes[h]=scene;refs[h]={f:('readable',q[k]) if q[k] is not None else ('hidden',None) for f,k in zip(F,['stage','level','gold'])}
    assert collections.Counter(s for q in refs.values() for s,v in q.values())=={'readable':10,'hidden':2};assert len(set(creators.values()))==2;track.configure();fns={'v38':baseline.predict,'stage_track':track.predict};runs={k:{} for k in fns};times=collections.defaultdict(list);audit=collections.Counter()
    for h,im in images.items():
        for k,fn in fns.items():runs[k][h]=signature(fn(im))
        x,y=runs['v38'][h],runs['stage_track'][h];assert x['panel_geometry_evidence']==y['panel_geometry_evidence']
        for f in F[1:]:assert x['fields'][f]==y['fields'][f];audit['economy_field_exact']+=1
        if x['fields'][F[0]]['value'] is not None:assert x==y;audit['existing_stage_preserved_exact']+=1
        else:audit['base_stage_withheld']+=1;audit['track_candidate_present' if y['fields'][F[0]]['value'] is not None else 'track_still_withheld']+=1
    for cycle in range(10):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (cycle+j)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);times[k].append((time.perf_counter_ns()-t)/1e6);assert signature(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,pins=PINS,consensus_sha256=CONSENSUS),f,indent=2)
    os.chmod(a.private,0o600);assert [sha(x) for x in a.consensus]==CONSENSUS;anon={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creators.values())))};models={}
    for k,run in runs.items():
        total=collections.Counter();bf=collections.defaultdict(collections.Counter);bc=collections.defaultdict(collections.Counter);bs=collections.defaultdict(collections.Counter);gate=collections.Counter()
        for h,rr in refs.items():
            z=run[h];gate[scenes[h]+('/eligible' if z['panel_eligible'] else '/ineligible')]+=1
            for f,(s,gt) in rr.items():
                v=z['fields'][f]['value'];q=('correct' if v==gt else 'abstain' if v is None else 'wrong') if s=='readable' else ('hidden_withheld' if v is None else 'hidden_false');total[q]+=1;bf[f][q]+=1;bc[anon[creators[h]]][q]+=1;bs[scenes[h]][q]+=1
        models[k]=dict(counts=dict(total),by_field={f:dict(v) for f,v in bf.items()},by_creator={f:dict(v) for f,v in bc.items()},by_visibility_scene={f:dict(v) for f,v in bs.items()},panel_eligibility=dict(gate),warm_full_frame_ms=stat(times[k]))
    out=dict(scope='Four newly released genuine PC 1280x720 static previews from four distinct VOD pages, two creator groups (two each). Independent source-only manual-agent agreement on 10 readable +2 hidden own-HUD fields; carousel own economy absent, no avatar badge substitution. Separate Android/mobile source explicitly excluded before model inference and scoring. Frozen exact V3.8 vs stage-track, economy outputs unchanged and established stage values never overwritten. Ten warm full decoded-frame calls per source/policy, forty each; no file decode. No earlier scored sources re-read or tuning; no native capture/patch/time claims, no representative gate.',consensus_sha256=CONSENSUS,code_pins=PINS,prediction_sha256=sha(a.private),source_count=4,creator_count=2,creator_sizes={anon[k]:v for k,v in collections.Counter(creators.values()).items()},reference_visibility={'visible':10,'hidden':2},audit=dict(audit),models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(out,f,indent=2)
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
