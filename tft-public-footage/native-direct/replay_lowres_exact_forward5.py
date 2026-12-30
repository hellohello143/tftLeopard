"""Prospective five-source exact speed parity, no previous holdout reused."""
import argparse,collections,hashlib,json,math,os,time
from pathlib import Path
import numpy as np
from PIL import Image
import lowres_source_v31 as old,lowres_source_v32_exact as new
import lowres_exact_geometry as g
from geometry import candidate_boxes
from roi_panel_guarded_predictor import panel_candidates_roi
import native_direct_predictor as shared
P=Path(__file__).resolve().parent
PINS={'lowres_source_v31.py':'7a12bff724deded1c3662b5a3d5c828ae77839d55af3187d9c4aea789c6c5234','lowres_source_v32_exact.py':'703dc49347a68af371b7ceb1235b9189fd6bd549e4324d519725337fdd58d645','lowres_exact_geometry.py':'96c17daaa82a3aa885097449ac2e2c33e7fe36c3a5a4be79c476ad7048e0f4f0','lowres_source_predictor.py':'84ee38e415e4c6bf6309a8086f0e40eb587c13d7098f776ff57b84c9e6f1813e','lowres_source_v3.py':'45ec51262287ef4c0649637983837b9ea981d8e8955ab472e96d9ad772c8b0c5','compact_pp_worker.py':'dd91fab803a930b80e2e0dff696b3be32731c5c12efa2b28923b9f09f917beca'}
MANIFEST='10baa43ba1979d2f7ad72e55348a07c20a016cd42611190709170fc9ef314975'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def signature(r):return{k:v for k,v in r.items() if k not in ['elapsed_ms','source_profile']}
def main():
    p=argparse.ArgumentParser();p.add_argument('consensus',type=Path);p.add_argument('private',type=Path);p.add_argument('aggregate',type=Path);a=p.parse_args()
    assert all(sha(P/n)==v for n,v in PINS.items());assert sha(a.consensus)==MANIFEST;rows=json.loads(a.consensus.read_text())['rows'];assert len(rows)==5;images={};by={};truth={}
    for r in rows:
        h=r['source_sha256'];f=(a.consensus.parent.parent/r['file']).resolve();assert sha(f)==h and h not in images
        with Image.open(f) as im:assert im.size==(640,360);images[h]=im.convert('RGB')
        by[h]=r['creator'];truth[h]={f:(r[k+'_status'],r[k]) for f,k in zip(shared.FIELDS,('stage','level','gold'))}
    statuses=collections.Counter(s for d in truth.values() for s,v in d.values());assert statuses=={'visible':14,'unreadable_overlay':1};new.configure();p,policy=shared.load();audit=collections.Counter();attempts={};fns={'v31':old.predict,'v32_exact':new.predict};runs={k:{} for k in fns};time_ms=collections.defaultdict(list)
    for h,im in images.items():
        norm=im.resize((1280,720),Image.Resampling.BILINEAR)
        for x in (im,norm):audit['panel_candidate_lists_exact' if panel_candidates_roi(x)==g.panel_candidates_roi_fast(x) else 'panel_mismatch']+=1
        for f in shared.FIELDS:
            if f==shared.FIELDS[0]:hints=p['glyph_hypotheses'][f];search=None
            else:pan=panel_candidates_roi(im)[0];hints=shared.hints_shift(p,pan,f);search=shared.region_shift(pan,f)
            same=candidate_boxes(norm,f,hints,search)==g.candidate_boxes_fast(norm,f,hints,search);audit['proposal_lists_exact' if same else 'proposal_mismatch']+=1
        for k,fn in fns.items():runs[k][h]=signature(fn(im))
        audit['full_frame_outputs_exact' if runs['v31'][h]==runs['v32_exact'][h] else 'full_output_mismatch']+=1
        for f in shared.FIELDS:
            same=runs['v31'][h]['fields'][f]==runs['v32_exact'][h]['fields'][f];audit['field_outputs_exact' if same else 'field_output_mismatch']+=1
    for cycle in range(10):
        for j,(h,im) in enumerate(images.items()):
            for k in list(fns)[::-1] if (cycle+j)%2 else fns:
                t=time.perf_counter_ns();z=fns[k](im);time_ms[k].append((time.perf_counter_ns()-t)/1e6);assert signature(z)==runs[k][h]
    with a.private.open('x') as f:json.dump(dict(runs=runs,pins=PINS,consensus_sha256=MANIFEST),f,indent=2)
    os.chmod(a.private,0o600);assert sha(a.consensus)==MANIFEST;anon={n:'creator_'+str(j+1) for j,n in enumerate(sorted(set(by.values())))};models={}
    for k,run in runs.items():
        allc=collections.Counter();per=collections.defaultdict(collections.Counter);creator=collections.defaultdict(collections.Counter);scene=collections.defaultdict(collections.Counter)
        for j,(h,r) in enumerate(run.items()):
            for f,(s,gold) in truth[h].items():
                v=r['fields'][f]['value'];out=('abstain' if v is None else 'correct' if v==gold else 'wrong') if s=='visible' else ('unreadable_withheld_unscored' if v is None else 'unreadable_candidate_unscored');allc[out]+=1;per[f][out]+=1;creator[anon[by[h]]][out]+=1;scene['drag_sell_panel' if j==0 else 'other_four'][out]+=1
        v=time_ms[k];models[k]=dict(counts=dict(allc),by_field={q:dict(c) for q,c in per.items()},by_creator={q:dict(c) for q,c in creator.items()},by_scene={q:dict(c) for q,c in scene.items()},warm_full_frame_ms=dict(n=len(v),p50=round(float(np.median(v)),3),p95_nearest_rank=round(sorted(v)[math.ceil(.95*len(v))-1],3)))
    z=dict(scope='Five prospectively frozen actual 640x360 static previews, five VOD source groups and two creators (possible overlap), consensus from two independent manual agent source reviews prior to inference. 14 readable scored fields; one chat-obscured level is unreadable and explicitly unscored, not hidden. First drag/sell panel separately identified; numeric HUD still manually visible. No previous 13/8 sources reopened, no retuning. Repeated paired decoded full-frame timing, 10 calls/source/arm, no disk decode. Exact compare covers panel lists, geometry candidate dicts and full output/attempts excluding time and profile ID.',consensus_sha256=MANIFEST,code_pins=PINS,prediction_sha256=sha(a.private),source_count=5,creator_count=2,creator_sizes={anon[k]:v for k,v in collections.Counter(by.values()).items()},reference_status_counts=dict(statuses),parity=dict(audit),models=models,accuracy_gate=False)
    with a.aggregate.open('x') as f:json.dump(z,f,indent=2)
    print(json.dumps(z,indent=2))
if __name__=='__main__':main()
