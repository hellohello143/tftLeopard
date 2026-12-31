"""Off-scope non-game false-candidate controls. No gameplay accuracy or qualification."""
import collections
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from PIL import Image
D=Path(__file__).resolve().parent
ACQ=D.parents[1]/'modern-global-acquisition'
FREEZE='539f08050ab80b25697425e1344f89a561b011283a1ba001156f83f7065d090b'
FIELDS=('phase.round_raw','lobby.level','economy.gold')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def import_pinned(name,path,digest):
    if sha(path)!=digest:raise ValueError('dependency pin mismatch')
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def write(p,obj):
    with os.fdopen(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def freeze():
    p=D/'PRIVATE-frozen-negatives.json'
    if sha(p)!=FREEZE:raise ValueError('freeze changed')
    z=json.loads(p.read_bytes());rows=z['frames']
    if len(rows)!=8 or len({r['sha256'] for r in rows})!=8:raise ValueError('not fixed 8 controls')
    return rows
def prepare():
    rows=[{k:r[k] for k in ['filename','sha256','manifest','manifest_sha256','source_raster']} for r in freeze()]
    write(D/'PRIVATE-inputs.json',{'freeze':FREEZE,'rows':rows})
def predict():
    p=D/'PRIVATE-inputs.json'
    if (D/'PRIVATE-predictions.json').exists():raise ValueError('prediction file exists')
    old=import_pinned('decprior',D.parent/'december-phase-hud-diagnostic/replay.py','26d5249ef0866a83acf964855ca31ea0e523dc2d494cd615691ca363af4f2079')
    src=old.prior();inputs=json.loads(p.read_bytes())
    if inputs['freeze']!=FREEZE:raise ValueError('freeze mismatch')
    sys.path.insert(0,str(src.DIRECT))
    import native720_viewport_exact as model
    model.configure();out={}
    for r in inputs['rows']:
        if sha(ACQ/r['manifest'])!=r['manifest_sha256']:raise ValueError('source manifest mismatch')
        path=src.safe_source(ACQ/'private',r['filename'])
        if sha(path)!=r['sha256']:raise ValueError('not frozen image')
        with Image.open(path) as im:
            if list(im.size)!=r['source_raster'] or im.size!=(1280,720):raise ValueError('size mismatch')
            # Never attest a game viewport on these non-game sources. Automatic
            # source raster aspect route only, once, with the unchanged model.
            out[r['sha256']]=model.predict(im.convert('RGB'))
    write(D/'PRIVATE-predictions.json',{'freeze':FREEZE,'inputs_sha':sha(p),'results':out})
def earlier_stage(z,selector):
    r=z['source_route']
    if z['status']!='research_candidate_only' or not r.get('eligible') or not r.get('exact_1280_pixels') or r.get('source_viewport_xyxy')!=[0,0,1280,720]:raise ValueError('not exact admitted trace')
    s=z['fields'][FIELDS[0]]
    aa=[x['normalized_evidence'] for x in s['attempts']]
    b=[x for x in aa if x.get('source')=='generated_component_or_reviewed_geometry_hypothesis']
    c=[x for x in aa if x.get('source')=='independent_complete_stage_ocr']
    t=[x for x in aa if 'track_roi' in x and x['readback'].get('method')=='strict_complete_stage_track_context']
    if len(aa)!=len(b)+len(c)+len(t) or len(c)>1:raise ValueError('unclassified stored attempt')
    pre=selector(b)
    guarded=c[0]['readback']['value'] if c else pre
    final=guarded if guarded is not None else selector(t)
    if final!=s['value']:raise ValueError('unmatched trace reconstruction')
    return pre
def score():
    prior=import_pinned('miss',D.parent/'december-phase-miss-trace/trace.py','0fb236bdc13293a7d48af3c6cf6907d1e2c06060af97b4ae87cd8b16426b9e76')
    for n,h in prior.CODE.items():prior.pinned(prior.ROOT/'tft-public-footage/native-direct'/n,h)
    p=D/'PRIVATE-predictions.json';z=json.loads(p.read_bytes());rows=freeze()
    if z['freeze']!=FREEZE or z['inputs_sha']!=sha(D/'PRIVATE-inputs.json') or set(z['results'])!={r['sha256'] for r in rows}:raise ValueError('source/label mismatch')
    by=collections.defaultdict(collections.Counter);by_field=collections.defaultdict(lambda:collections.defaultdict(collections.Counter));routes=collections.Counter();route_reasons=collections.Counter();paired=collections.Counter();paired_stage=collections.Counter()
    for r in rows:
        v=z['results'][r['sha256']];st=r['stratum'];routes[v['status']]+=1;route_reasons[v['source_route']['reason']]+=1;by[st]['reviewed']+=1
        for f in FIELDS:
            if r['fields'][f]!={'status':'absent_non_game','value':None,'reason':'No actual own gameplay HUD field rendered; any nearby digits or graphic labels are distractors.'}:raise ValueError('unexpected frozen field')
        if v['status']!='research_candidate_only' or not v['source_route'].get('eligible'):
            by[st]['unsupported_or_refused']+=1;continue
        by[st]['admitted']+=1
        for f in FIELDS:by_field[st][f].update(['withheld' if v['fields'][f]['value'] is None else 'false_candidate'])
        route=v['source_route']
        if not(route.get('exact_1280_pixels') and route.get('source_viewport_xyxy')==[0,0,1280,720]):
            by[st]['not_exact_for_prior_comparison']+=1;continue
        old=earlier_stage(v,prior.selector);by[st]['paired_exact']+=1
        default=v['fields'][FIELDS[0]]['value'];pair=('withheld' if default is None else 'false_candidate')+' -> '+('withheld' if old is None else 'false_candidate')
        paired_stage[pair]+=1
        for f in FIELDS:
            nv=v['fields'][f]['value'];ov=old if f==FIELDS[0] else nv
            paired[f+':default_'+('withheld' if nv is None else 'false_candidate')]+=1
            paired[f+':earlier_'+('withheld' if ov is None else 'false_candidate')]+=1
    return {'scope':'Eight December-publication-claimed non-game/edited preview controls, six uploader groups; all primary gameplay HUD fields absent, not occluded in-game fields. No current gameplay score, no viewport truth or generalization. Source and label freeze before one automatic as-delivered inference each; older stage selector reconstructed only from eligible exact trace; no new policy execution.','reviewed':8,'absent_field_opportunities':24,'route_status':routes,'route_reasons':route_reasons,'strata':by,'admitted_default_field_counts':by_field,'eligible_exact_paired_field_counts':paired,'default_to_earlier_stage_transition':paired_stage,'freeze_sha256':FREEZE,'private_prediction_sha256':sha(p),'model_changed':False}
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='prepare':prepare()
    elif cmd=='predict':predict()
    elif cmd=='score':print(json.dumps(score(),indent=2))
    else:raise ValueError('unknown command')
