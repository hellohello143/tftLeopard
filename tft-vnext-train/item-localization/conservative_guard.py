"""Secondary candidate-state abstention guard; calibrated on NEW synthetic seeds, not real rows.
Does not change forest weights or make verified occupancy assertions.
"""
import json
from pathlib import Path
from collections import Counter
from item_synthetic import draw_scene
from item_localize import predict_many,STATES
from weights import load
P=Path(__file__).resolve().parent
def guarded(row,empty_min,occupied_min,unknown_max):
    s=row['proposed_state'];p=row['scores_synthetic_only']
    if not p or s=='unknown':return 'unknown'
    th=empty_min if s=='empty' else occupied_min
    return s if p[s]>=th and p['unknown']<=unknown_max else 'unknown'
def summarize(pairs):
 cm={a:{b:0 for b in STATES} for a in STATES}
 for a,b in pairs:cm[a][b]+=1
 fs=[]
 for s in STATES:
    tp=cm[s][s];fp=sum(cm[a][s] for a in STATES if a!=s);fn=sum(cm[s][a] for a in STATES if a!=s)
    fs.append(2*tp/max(1,2*tp+fp+fn))
 unk=sum(cm['unknown'].values());visible=sum(sum(cm[s].values()) for s in ('empty','occupied'))
 return dict(confusion=cm,slots=sum(sum(x.values()) for x in cm.values()),macro_f1=sum(fs)/3,
    accuracy=sum(cm[s][s] for s in STATES)/max(1,sum(sum(x.values()) for x in cm.values())),
    unknown_to_empty_rate=cm['unknown']['empty']/max(1,unk),unknown_to_occupied_rate=cm['unknown']['occupied']/max(1,unk),
    visible_correct=(cm['empty']['empty']+cm['occupied']['occupied'])/max(1,visible))
def get_pairs(model,cut,start,frames,profile):
 for i in range(frames):
    style=profile if profile!='mixed' else ('challenge' if i%2 else 'train')
    rgb,hints=draw_scene(start+i,style)
    for h,r in zip(hints,predict_many(rgb,hints,model,cut)):
        yield h['truth_state'],r
def main():
 model,cut=load(P/'items_weights.npz')
 cal=list(get_pairs(model,cut,1500000,80,'mixed'))
 options=[]
 for e in (.55,.65,.75,.85,.9,.95,1.01):
  for o in (.55,.65,.75,.85,.9,.95,1.01):
   for u in (.10,.16,.22,.32):
    m=summarize((y,guarded(r,e,o,u)) for y,r in cal)
    if m['unknown_to_empty_rate']<=.02 and m['unknown_to_occupied_rate']<=.05:
        options.append((m['macro_f1'],e,o,u,m))
 assert options
 _,e,o,u,cal_result=max(options,key=lambda x:(x[0],x[1],x[2],-x[3]))
 report={'scope':'New synthetic calibration seeds only; review priority policy, NOT validated production occupancy; original weights unchanged.',
         'calibration_seed_start':1500000,'calibration_frames':80,'criteria':'unknown mistaken empty<=2%, unknown mistaken occupied<=5% in synthetic calibration; maximize three-state macro F1 among feasible guard settings','guard':dict(empty_min=e,occupied_min=o,unknown_max=u),'calibration_result':cal_result,'test':{}}
 for name,start,profile in [('fresh_iid',1600000,'train'),('fresh_shift',1700000,'challenge')]:
    test=list(get_pairs(model,cut,start,60,profile))
    report['test'][name]={'seed_start':start,'frames':60,'original':summarize((y,r['proposed_state']) for y,r in test),'guarded':summarize((y,guarded(r,e,o,u)) for y,r in test)}
 (P/'conservative_guard.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
