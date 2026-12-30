"""Evaluate frozen V1, legacy guard and V2 on predeclared shifted synthetic set.
No thresholds fitted to test, no real data, no canonical occupancy assertion.
"""
from pathlib import Path
import time,json,collections,hashlib,numpy as np
from stress_scene import stress
from rejector import candidate_set,base_batch,reject_features,target_for
from weights import load,FrozenForest
from conservative_guard import guarded
from item_localize import iou
P=Path(__file__).resolve().parent
METHODS=['v1','legacy_guard','v2_learned']
def evaluate():
 t=time.perf_counter();model,cut=load(P.parent/'items_weights.npz')
 guard=json.loads((P.parent/'conservative_guard.json').read_text())['guard']
 with np.load(P/'rejector_weights.npz',allow_pickle=False) as w:
    forest=FrozenForest(w,'rejector');threshold=float(w['cutoff'])
 # Frozen seed sequence, changed corruption family and no calibration edits.
 start=2200000;n=80
 counts={m:collections.Counter() for m in METHODS}; cms={m:{a:collections.Counter() for a in ['empty','occupied','unknown']} for m in METHODS};broad={m:{a:collections.Counter() for a in ['edge','fixed']} for m in METHODS}
 elapsed=[]
 for i in range(n):
    rgb,hints,fakes=stress(start+i,'test')
    tick=time.perf_counter()
    cs=candidate_set(rgb,hints,fakes)
    raw,preds=base_batch(rgb,[r[0] for r in cs],model,cut)
    fs=[reject_features(rgb,row[0],f,pr,row[1]) for row,f,pr in zip(cs,raw,preds)]
    ix=[j for j,f in enumerate(fs) if f is not None];scores=dict(zip(ix,forest.predict_proba(np.stack([fs[j] for j in ix]))[:,1]))
    elapsed.append(1000*(time.perf_counter()-tick))
    for j,(r,pr) in enumerate(zip(cs,preds)):
        h,mode,truth=r
        good,y,target=target_for(r,pr)
        base=pr['proposed_state']
        states=[base,guarded(pr,**guard),base if scores.get(j,0.)>=threshold else 'unknown']
        for m,s in zip(METHODS,states):
            c=counts[m];accept=s!='unknown';ok=bool(good and accept)
            c['all_proposals']+=1;c['accepted']+=int(accept);c['accepted_good']+=int(ok)
            if mode=='hint':
                cm=cms[m];cm[y][s]+=1
                c['hint_count']+=1;c['hint_visible_count']+=int(y in ('empty','occupied'));c['hint_visible_correct_iou']+=int(ok)
                c['hint_accepted']+=int(accept);c['hint_accepted_good']+=int(ok)
                if y=='unknown':
                    c['hint_unknown']+=1;c['hint_unk_to_empty']+=int(s=='empty');c['hint_unk_to_occupied']+=int(s=='occupied')
            elif mode=='fake':c['fake_count']+=1;c['fake_accepted']+=int(accept)
            else:
                b=broad[m][mode];b['candidate_count']+=1;b['acceptable_v1']+=int(good);b['accepted']+=int(accept);b['good']+=int(ok)
                b['occupied_accepted']+=int(s=='occupied');b['occupied_good']+=int(ok and s=='occupied')
    if (i+1)%20==0:print('test frames',i+1,flush=True)
 def ratio(a,b):return a/b if b else None
 result={}
 for m,c in counts.items():
    result[m]={'counts':dict(c),'all_candidate_precision':ratio(c['accepted_good'],c['accepted']),'hint_visible_correct_iou_coverage':ratio(c['hint_visible_correct_iou'],c['hint_visible_count']),
      'hint_accepted_precision':ratio(c['hint_accepted_good'],c['hint_accepted']),'hint_unknown_to_empty':ratio(c['hint_unk_to_empty'],c['hint_unknown']),'hint_unknown_to_occupied':ratio(c['hint_unk_to_occupied'],c['hint_unknown']),
      'fake_accept_rate':ratio(c['fake_accepted'],c['fake_count']),'hint_state_confusion':{k:dict(v) for k,v in cms[m].items()},
      'broad':{k:{'counts':dict(b),'accepted_precision':ratio(b['good'],b['accepted']),'good_v1_candidate_retention':ratio(b['good'],b['acceptable_v1']),'occupied_proposal_precision':ratio(b['occupied_good'],b['occupied_accepted'])} for k,b in broad[m].items()}}
 report={'scope':'synthetic changed-corruption evaluation only, candidates not canonical, V1 and V2 weights frozen','frames':n,'seed_start':start,'heldout_corruption_family':'directional blur, translucent scrims/elliptical occlusion, independent RGB cast, lower quality JPEG and unseen seeds','v2_cutoff':threshold,'v1_guard':guard,'model_hash':hashlib.sha256((P/'rejector_weights.npz').read_bytes()).hexdigest(),'results':result,'runtime_full_candidate_pipeline_p50_ms':float(np.median(elapsed)),'runtime_full_candidate_pipeline_p95_ms':float(np.quantile(elapsed,.95)),'runtime_note':'nonproduction Python prototype CPU includes geometric discovery; no HUD latency claim','elapsed_s':time.perf_counter()-t}
 (P/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':evaluate()
