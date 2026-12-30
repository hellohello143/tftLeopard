"""Pinned exact native V3.7 vs V3.8 two-source prospective parity and timing."""
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import native720_exact_speed as exact
import stage_crosscheck_predictor as old
from geometry import candidate_boxes
from roi_panel_guarded_predictor import panel_candidates_roi
from lowres_exact_geometry import candidate_boxes_fast,panel_candidates_roi_fast
import native_direct_predictor as shared
P=Path(__file__).resolve().parent
PINS={'native720_exact_speed.py':'9b4c708bf49593e17ca3abad2c24fa3d2efdebbb9ff124dfeecbc3b60e53f20d','lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0','stage_crosscheck_predictor.py':'e9ea3e4236ffbb1870a32843a1f5a4aeab123390167c6b232f70926a80065dd2','compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca','roi_panel_guarded_predictor.py':'7c4c4130bfd294b0ff07f244c0dd5409fb04f71df93963cd362dee36313ff046'}
CONSENSUS='ff98c7fb615cc6a049e7d6e9daf6eb7f8264e8e07e46637461381d7c6b523791'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sig(z):return {k:v for k,v in z.items() if k not in ['elapsed_ms','phase_ms']}
def main():
    p=argparse.ArgumentParser();p.add_argument('consensus',type=Path);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args();assert all(sha(P/n)==v for n,v in PINS.items());assert sha(a.consensus)==CONSENSUS
    rows=json.loads(a.consensus.read_text())['rows'];assert len(rows)==2;images={};refs={};creator={}
    for r in rows:
        h=r['source_sha256'];f=(a.consensus.parent.parent/r['file']).resolve();assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(1280,720);images[h]=im.convert('RGB')
        refs[h]={k:r[n] for k,n in zip(shared.FIELDS,('stage','level','gold'))};assert all(r[n+'_visible'] for n in ('stage','level','gold'));creator[h]=r['creator']
    assert len(set(creator.values()))==2;exact.configure();profile,policy=shared.load();audit=collections.Counter();runs={k:{} for k in ('v37','v38_exact')};fns={'v37':old.predict,'v38_exact':exact.predict};tt=collections.defaultdict(list)
    for h,im in images.items():
        pan=panel_candidates_roi(im);audit['panel_candidate_lists_exact' if pan==panel_candidates_roi_fast(im) else 'panel_mismatch']+=1
        for f in shared.FIELDS:
            if f==shared.FIELDS[0]:hh=profile['glyph_hypotheses'][f];s=None
            else:hh=shared.hints_shift(profile,pan[0],f);s=shared.region_shift(pan[0],f)
            same=candidate_boxes(im,f,hh,s)==candidate_boxes_fast(im,f,hh,s);audit['proposal_lists_exact' if same else 'proposal_mismatch']+=1
        for k,fn in fns.items():runs[k][h]=sig(fn(im))
        audit['full_frame_outputs_exact' if runs['v37'][h]==runs['v38_exact'][h] else 'full_output_mismatch']+=1
        for f in shared.FIELDS:audit['field_outputs_exact' if runs['v37'][h]['fields'][f]==runs['v38_exact'][h]['fields'][f] else 'field_output_mismatch']+=1
    for cycle in range(20):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (cycle+j)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);tt[k].append((time.perf_counter_ns()-t)/1e6);assert sig(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(predictions=runs,consensus_sha256=CONSENSUS,code_pins=PINS),f,indent=2)
    os.chmod(a.private,0o600);assert sha(a.consensus)==CONSENSUS;models={};names={n:'creator_'+str(i+1) for i,n in enumerate(sorted(set(creator.values())))}
    for k,run in runs.items():
        c=collections.Counter();by=collections.defaultdict(collections.Counter);cre=collections.defaultdict(collections.Counter)
        for h,fg in refs.items():
            for f,gt in fg.items():
                v=run[h]['fields'][f]['value'];st='correct' if v==gt else 'abstain' if v is None else 'wrong';c[st]+=1;by[f][st]+=1;cre[names[creator[h]]][st]+=1
        v=tt[k];models[k]=dict(counts=dict(c),by_field={f:dict(v) for f,v in by.items()},by_creator={f:dict(v) for f,v in cre.items()},warm_full_frame_ms={'n':len(v),'p50':round(float(np.median(v)),3),'p95_nearest_rank':round(sorted(v)[math.ceil(.95*len(v))-1],3)})
    z=dict(scope='Two distinct creator/VOD actual 1280x720 static source previews, Portuguese/Spanish UI, all six independently reviewed visible HUD fields, no hidden-reference opportunities. All tested code frozen before source release. Exact full field/attempt/panel/geometry dict comparison excluding timings. Paired warm full decoded-frame CPU 20 calls per source/policy, 40 each, no disk decode. No old six or preceding scored sources reused, no tuning, no representative gate.',consensus_sha256=CONSENSUS,code_pins=PINS,prediction_sha256=sha(a.private),source_count=2,creator_count=2,visible_fields=6,hidden_fields=0,parity=dict(audit),models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
