"""Score frozen predictions after coarse manual visual annotation; no labels used in fitting."""
import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import json,collections,copy
from PIL import Image,ImageDraw
from validate import *

def score_scenes(rows,truth):
    c=collections.Counter();by=collections.defaultdict(collections.Counter)
    for r in rows:
        y=truth[r['source']];c['n']+=1;c['correct']+=r['scene']==y;c['wrong']+=r['scene']!=y and r['scene']!='unknown';c['withheld']+=r['scene']=='unknown';c['synthetic_probe_correct']+=r['synthetic_probe']==y;c['synthetic_probe_at_0_7_correct']+=r['synthetic_score']>=.7 and r['synthetic_probe']==y;c['synthetic_probe_at_0_7_wrong']+=r['synthetic_score']>=.7 and r['synthetic_probe']!=y;c['synthetic_probe_at_0_7_abstain']+=r['synthetic_score']<.7
        by[y]['n']+=1;by[y]['correct']+=r['scene']==y;by[y]['wrong']+=r['scene']!=y and r['scene']!='unknown';by[y]['withheld']+=r['scene']=='unknown'
    return {'all':dict(c),'by_scene':{k:dict(v) for k,v in by.items()}}

def ocr_effect(scenes,split):
    from pathlib import Path
    h=P.parent/'hud-localizer';pred=json.loads((h/'private'/f'{split}-predictions-label-free.json').read_text());pred=[r for r in pred if r['method']=='train_anchor'];routes={r['source']:r for r in scenes}
    if split=='test':truth=json.loads((RF/'test-labels.json').read_text())
    else:truth=json.loads((W/'tft-vnext-train/root-benchmark/frozen-ground-truth.json').read_text())
    gold={(r['local_name'],r['field']):r['manual_ground_truth'] for r in truth};out={}
    for gate in (False,True):
        c=collections.Counter()
        for p in pred:
            g=gold[p['sample'],p['field']];v=p['ocr']['value'];accept=p['roi'] is not None
            if gate and p['field'] not in routes[p['sample']]['allowed_fields']:v=None;accept=False
            c['n']+=1;c['readable']+=g is not None;c['hidden']+=g is None;c['ocr_correct']+=g is not None and v==g;c['ocr_wrong']+=g is not None and v is not None and v!=g;c['ocr_readable_abstain']+=g is not None and v is None;c['hidden_ocr_accept']+=g is None and v is not None;c['hidden_layout_accept']+=g is None and accept
        out['scene_gate_plus_localizer' if gate else 'localizer_only']=dict(c)
    return out

def overlay_stress(real,synth):
    # Original geometric overlays applied in memory to already-authorized test frames. These
    # are controlled obstruction probes, NOT natural augment/menu samples or training data.
    result=collections.defaultdict(collections.Counter)
    for r in files('test'):
        base=read(r)
        for tag in ('center_choice_cards','full_bottom_cover','top_stage_cover','full_screen_loading'):
            im=base.copy();d=ImageDraw.Draw(im)
            if tag=='center_choice_cards':
                for i in range(3):
                    a=90+i*157;d.rounded_rectangle((a,130,a+145,450),radius=12,fill=(35,41,52),outline=(190,170,120),width=4);d.ellipse((a+26,175,a+120,263),fill=(120,140,160));d.rectangle((a+20,305,a+126,315),fill=(210,180,140))
                affected={'board.units'}
            elif tag=='full_bottom_cover':d.rectangle((20,490,620,639),fill=(34,34,45));affected={'economy.gold','lobby.level','shop.slots'}
            elif tag=='top_stage_cover':d.rectangle((150,0,470,75),fill=(20,25,35));affected={'phase.round_raw'}
            else:
                d.rectangle((0,0,640,640),fill=(25,30,36));d.rectangle((70,570,570,595),fill=(80,85,90));d.rectangle((70,570,300,595),fill=(160,150,110));affected=set(ALL_FIELDS)
            p=route(real,synth,im);c=result[tag];c['n']+=1;c['all_withheld']+=p['scene']=='unknown';c['obscured_field_route_leak']+=bool(affected.intersection(p['allowed_fields']));c['affected_routes_count']+=len(affected.intersection(p['allowed_fields']))
    return {k:dict(v) for k,v in result.items()}

def main():
    m,real,synth=get_model();test=json.loads((PRIV/'test-label-free.json').read_text());external=json.loads((PRIV/'external-label-free.json').read_text());cop=json.loads((PRIV/'copilot-label-free.json').read_text())
    # Coarse scene annotations manually reviewed AFTER corresponding predictions were frozen.
    labels=json.loads((PRIV/'manual-eval-scenes.json').read_text());t=labels['test'];e=labels['external'];ct=labels['modern']
    data=json.loads((P/'synthetic-aggregate.json').read_text());data.update({'historical_heldout':score_scenes(test,t),'external_historical':score_scenes(external,e),'modern_native_resolution_diagnostics':score_scenes(cop,ct),'modern_note':'Three pinned Copilot README example frames, 1920x1080; source use private noncommercial diagnostics only. All unsupported geometry withheld by production-candidate gate. Synthetic probe top-class is diagnostic and not a route authorization. No independent-game claim.','ocr_effect_test':ocr_effect(test,'test'),'ocr_effect_external':ocr_effect(external,'external'),'occlusion_stress':overlay_stress(real,synth),'test_prediction_sha256':sha(PRIV/'test-label-free.json'),'external_prediction_sha256':sha(PRIV/'external-label-free.json'),'modern_prediction_sha256':sha(PRIV/'copilot-label-free.json')})
    dump(P/'aggregate-results.json',data);print(json.dumps({k:data[k] for k in ('historical_heldout','external_historical','modern_native_resolution_diagnostics','ocr_effect_test','ocr_effect_external','occlusion_stress')},indent=2),flush=True)
if __name__=='__main__':main()
